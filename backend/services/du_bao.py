"""Dự báo điểm các môn còn lại + CPA dự kiến khi ra trường (chặng 6 bước 6b). Python thuần, không SQL.

Dùng mô hình hồi quy đã train (ml/du_doan_diem.py, hệ số lưu trong bảng mo_hinh_ml):
    - đặc trưng của từng môn tính bằng ĐÚNG hàm lúc train (dac_trung_mot) → không lệch train / dự đoán;
    - dự đoán bằng nhân hệ số (du_doan_tu_tham_so), không cần scikit-learn.
Khoảng ± là MAE trên tập test (sinh viên mới). Mô hình học từ dữ liệu GIẢ LẬP → chỉ để tham khảo.

Môn được dự báo = môn tính CPA, CHƯA QUA, và thuộc một trong: bắt buộc, mô đun đã chọn, đang học, từng học (bị F).
Môn tự chọn chưa chọn không đoán được (chưa biết học môn nào) → báo số TC còn thiếu.
"""
from ml.du_doan_diem import dac_trung_mot, du_doan_tu_tham_so
from backend.services import what_if
from backend.services.do_kho_ky import TEN_MUC
from backend.services.gpa_engine import diem_tot_nhat, quy_doi

GHI_CHU = ("Điểm dự báo từ mô hình hồi quy tuyến tính học trên DỮ LIỆU GIẢ LẬP (600 sinh viên, hiệu chỉnh theo "
           "khảo sát 37 sinh viên ET1). Chỉ để tham khảo, không phải cam kết.")


def _mon_truoc(tien_quyet):
    """{ma_hp: [môn học trước / tiên quyết]}; bỏ song hành (giống lúc train)."""
    kq = {}
    for t in tien_quyet:
        if t["loai"] != "song_hanh":
            kq.setdefault(t["ma_hp"], []).append(t["ma_hp_truoc"])
    return kq


def _can_du_bao(mon_ctdt, ket_qua, thang_diem, mon_mo_dun, dang_hoc):
    """[(môn, trạng thái)] cần dự báo. trạng thái: dang_hoc | hoc_lai | chua_hoc."""
    tot = {kq["ma_hp"]: kq["diem"] for kq in diem_tot_nhat(ket_qua)}
    kq = []
    for m in mon_ctdt:
        if not m["tinh_cpa"] or m["so_tc"] <= 0:
            continue
        ma = m["ma_hp"]
        if ma in tot and quy_doi(tot[ma], thang_diem)["qua_mon"]:
            continue                                    # đã qua
        if ma in dang_hoc:
            kq.append((m, "dang_hoc"))
        elif ma in tot:
            kq.append((m, "hoc_lai"))
        elif m["bat_buoc"] or ma in mon_mo_dun:
            kq.append((m, "chua_hoc"))
    return kq


def du_bao(ket_qua, thang_diem, mon_ctdt, khoi, tien_quyet, do_kho, mon_mo_dun, dang_hoc,
           mo_hinh, quy_che):
    """ket_qua: lần học đã có điểm (repo); khoi: {ma_hp: khối}; do_kho: {ma_hp: {"muc", "do_tin_cay"}};
    mon_mo_dun: tập môn của mô đun đã chọn (rỗng nếu chưa chọn); mo_hinh: {"tham_so", ...} hoặc None;
    quy_che: {"tong_tc", "nguong_pct", "bang_xep_loai"}."""
    if mo_hinh is None:
        return {"co_mo_hinh": False}
    ts = mo_hinh["tham_so"]
    mae = float(ts.get("chi_so", {}).get("mae", 0.0))
    thong_tin = {"thuat_toan": mo_hinh.get("thuat_toan", "Linear Regression"),
                 "ngay_huan_luyen": mo_hinh.get("ngay_huan_luyen"), "mae": round(mae, 2), "ghi_chu": GHI_CHU}

    tinh = {m["ma_hp"]: m for m in mon_ctdt if m["tinh_cpa"]}
    mon = {ma: {"khoi": khoi.get(ma, "KHAC"), "so_tc": m["so_tc"]} for ma, m in tinh.items()}
    da_hoc = {kq["ma_hp"]: kq["diem"] for kq in diem_tot_nhat(ket_qua) if kq["ma_hp"] in mon}
    if not da_hoc:
        return {"co_mo_hinh": True, "du_du_lieu": False, "mo_hinh": thong_tin}

    muc_do = {ma: v["muc"] for ma, v in do_kho.items()}
    mon_truoc = _mon_truoc(tien_quyet)
    can = _can_du_bao(mon_ctdt, ket_qua, thang_diem, mon_mo_dun, dang_hoc)
    # môn học lại: không dùng chính điểm F của nó làm đặc trưng (lúc train mẫu là lần học đầu)
    dac_trung = [dac_trung_mot({k: v for k, v in da_hoc.items() if k != m["ma_hp"]} or da_hoc,
                               m["ma_hp"], mon, mon_truoc, muc_do) for m, _ in can]
    diem = du_doan_tu_tham_so(ts, dac_trung)
    nguong_qua = min(t["tu"] for t in thang_diem if t["qua_mon"])

    cac_mon = []
    for (m, trang_thai), d in zip(can, diem):
        thap = round(max(0.0, d - mae), 1)
        cac_mon.append({
            "ma_hp": m["ma_hp"], "ten_hp": m["ten_hp"], "so_tc": m["so_tc"], "ky": m["ky"],
            "trang_thai": trang_thai, "diem": d, "diem_chu": quy_doi(d, thang_diem)["chu"],
            "thap": thap, "cao": round(min(10.0, d + mae), 1),
            "nguy_co": thap < nguong_qua,               # cận dưới đã dưới ngưỡng qua môn
            "do_kho": ({**do_kho[m["ma_hp"]], "ten": TEN_MUC[do_kho[m["ma_hp"]]["muc"]]}
                       if m["ma_hp"] in do_kho else None),
        })
    cac_mon.sort(key=lambda x: (x["ky"] is None, x["ky"] or 0, x["ma_hp"]))

    def cpa_voi(lech):
        gia_dinh = [{"ma_hp": x["ma_hp"], "diem": round(min(10.0, max(0.0, x["diem"] + lech)), 1), "so_tc": x["so_tc"],
                     "tinh_cpa": True} for x in cac_mon]
        return what_if.du_kien(ket_qua, gia_dinh, thang_diem, quy_che["tong_tc"], quy_che["nguong_pct"],
                               quy_che["bang_xep_loai"])

    giua, xau, tot = cpa_voi(0.0), cpa_voi(-mae), cpa_voi(mae)
    tc_thieu = max(quy_che["tong_tc"] - giua["tc_tich_luy_du_kien"], 0)
    return {
        "co_mo_hinh": True, "du_du_lieu": True, "mo_hinh": thong_tin,
        "cpa_hien_tai": giua["cpa_hien_tai"], "tc_tich_luy_hien_tai": giua["tc_tich_luy_hien_tai"],
        "cpa_du_kien": giua["cpa_du_kien"], "cpa_thap": xau["cpa_du_kien"], "cpa_cao": tot["cpa_du_kien"],
        "xep_loai_du_kien": giua["xep_loai"], "bi_ha": giua["bi_ha"],
        "tc_tich_luy_du_kien": giua["tc_tich_luy_du_kien"], "tc_con_thieu": tc_thieu,
        "chua_chon_mo_dun": not mon_mo_dun, "so_mon_nguy_co": sum(x["nguy_co"] for x in cac_mon),
        "cac_mon": cac_mon,
    }

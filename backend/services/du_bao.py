"""Dự báo điểm các môn còn lại + CPA dự kiến khi ra trường (chặng 6 bước 6b). Python thuần, không SQL.

Dùng mô hình hồi quy đã train (ml/du_doan_diem.py, hệ số lưu trong bảng mo_hinh_ml):
    - đặc trưng của từng môn tính bằng ĐÚNG hàm lúc train (dac_trung_mot) → không lệch train / dự đoán;
    - dự đoán bằng nhân hệ số (du_doan_tu_tham_so), không cần scikit-learn.
Khoảng ± là MAE trên tập test (sinh viên mới). Mô hình học từ dữ liệu GIẢ LẬP → chỉ để tham khảo.
CPA dự kiến kèm khoảng 80% và xác suất đạt một mức CPA: mô phỏng Monte Carlo (bước 6c, hàm mo_phong_cpa).

Môn được dự báo = môn tính CPA, CHƯA QUA, và thuộc một trong: bắt buộc, mô đun đã chọn, đang học, từng học (bị F).
Môn tự chọn chưa chọn không đoán được (chưa biết học môn nào) → báo số TC còn thiếu.
"""
import numpy as np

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
           mo_hinh, quy_che, cpa_muc_tieu=None):
    """ket_qua: lần học đã có điểm (repo); khoi: {ma_hp: khối}; do_kho: {ma_hp: {"muc", "do_tin_cay"}};
    mon_mo_dun: tập môn của mô đun đã chọn (rỗng nếu chưa chọn); mo_hinh: {"tham_so", ...} hoặc None;
    quy_che: {"tong_tc", "nguong_pct", "bang_xep_loai"}; cpa_muc_tieu: có thì trả thêm xác suất đạt (bước 6c)."""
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

    giua = what_if.du_kien(ket_qua, [{"ma_hp": x["ma_hp"], "diem": x["diem"], "so_tc": x["so_tc"], "tinh_cpa": True}
                                     for x in cac_mon], thang_diem, quy_che["tong_tc"], quy_che["nguong_pct"],
                           quy_che["bang_xep_loai"])
    mp = mo_phong_cpa(ket_qua, cac_mon, thang_diem, ts.get("chi_so", {}))
    thong_tin["sai_so_do_that"] = mp["co_so_do"]
    tc_thieu = max(quy_che["tong_tc"] - giua["tc_tich_luy_du_kien"], 0)
    return {
        "co_mo_hinh": True, "du_du_lieu": True, "mo_hinh": thong_tin,
        "cpa_hien_tai": giua["cpa_hien_tai"], "tc_tich_luy_hien_tai": giua["tc_tich_luy_hien_tai"],
        # CPA dự kiến = trung vị mô phỏng (nhất quán với khoảng 80% p10–p90); xếp loại theo số này
        "cpa_du_kien": mp["p50"], "cpa_thap": mp["p10"], "cpa_cao": mp["p90"],
        **{k + ("_du_kien" if k == "xep_loai" else ""): v for k, v in what_if.xep_loai(
            mp["p50"], giua["tc_bi_f"], quy_che["tong_tc"], quy_che["nguong_pct"], quy_che["bang_xep_loai"]).items()},
        "tc_tich_luy_du_kien": giua["tc_tich_luy_du_kien"], "tc_con_thieu": tc_thieu,
        "chua_chon_mo_dun": not mon_mo_dun, "so_mon_nguy_co": sum(x["nguy_co"] for x in cac_mon),
        "cac_mon": cac_mon,
        **({"cpa_muc_tieu": cpa_muc_tieu, "xac_suat_dat": xac_suat_dat(mp, cpa_muc_tieu)}
           if cpa_muc_tieu is not None else {}),
    }


SO_LAN_MO_PHONG = 2000
HAT_GIONG_MO_PHONG = 0          # cố định → cùng dữ liệu thì cùng kết quả (không "nhảy số" mỗi lần tải trang)


def do_lech(chi_so):
    """(lệch chung mỗi sinh viên, lệch riêng mỗi môn, có số đo thật không). Mô hình train trước bước 6c chưa có
    2 số này → tạm coi mọi sai số là riêng từng môn với độ lệch = RMSE (báo "ước lượng tạm", train lại để có)."""
    if "do_lech_sv" in chi_so and "do_lech_mon" in chi_so:
        return float(chi_so["do_lech_sv"]), float(chi_so["do_lech_mon"]), True
    return 0.0, float(chi_so.get("rmse", 1.0)), False


def mo_phong_cpa(ket_qua, cac_mon, thang_diem, chi_so, so_lan=SO_LAN_MO_PHONG):
    """Monte Carlo: mỗi lần mô phỏng, điểm từng môn còn lại = dự báo + lệch_sv (chung) + lệch_môn (riêng),
    cắt 0–10, làm tròn 1 chữ số, quy đổi hệ 4; môn học lại lấy điểm cao nhất. Trả mảng CPA cuối + bách phân vị."""
    sv, mon, co_so_do = do_lech(chi_so)
    tot = {kq["ma_hp"]: kq for kq in diem_tot_nhat(ket_qua) if kq["tinh_cpa"]}
    thang = sorted(thang_diem, key=lambda t: t["tu"])
    moc = np.array([t["tu"] for t in thang])
    he4 = np.array([t["he4"] for t in thang])

    def doi(d):
        return he4[np.searchsorted(moc, d, side="right") - 1]

    du_bao = {x["ma_hp"] for x in cac_mon}
    co_dinh = [(quy_doi(k["diem"], thang_diem)["he4"], k["so_tc"]) for m, k in tot.items() if m not in du_bao]
    tu = sum(h * t for h, t in co_dinh)
    mau = sum(t for _, t in co_dinh)
    if cac_mon:
        rng = np.random.default_rng(HAT_GIONG_MO_PHONG)
        du = np.array([x["diem"] for x in cac_mon])
        tc = np.array([x["so_tc"] for x in cac_mon], dtype=float)
        cu = np.array([tot[x["ma_hp"]]["diem"] if x["ma_hp"] in tot else 0.0 for x in cac_mon])
        diem = du + rng.normal(0, sv, (so_lan, 1)) + rng.normal(0, mon, (so_lan, len(cac_mon)))
        diem = np.maximum(np.round(np.clip(diem, 0, 10), 1), cu)          # học lại: giữ lần cao nhất
        cpa = (tu + (doi(diem) * tc).sum(axis=1)) / (mau + tc.sum())
    else:
        cpa = np.full(so_lan, tu / mau if mau else 0.0)
    cpa = np.round(cpa, 2)
    p10, p50, p90 = (round(float(x), 2) for x in np.percentile(cpa, [10, 50, 90]))
    return {"cac_cpa": cpa, "p10": p10, "p50": p50, "p90": p90, "co_so_do": co_so_do}


def xac_suat_dat(mo_phong, cpa_muc_tieu):
    """Tỷ lệ lần mô phỏng có CPA cuối ≥ mục tiêu (0–100, số nguyên %)."""
    return int(round(100 * float(np.mean(mo_phong["cac_cpa"] >= cpa_muc_tieu - 1e-9))))

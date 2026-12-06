"""Tầng service: What-if, ước tính CPA và xếp loại tốt nghiệp.
Python thuần, không SQL, không lưu gì. Dùng lại các hàm của gpa_engine."""
import math
from fractions import Fraction

from backend.services.gpa_engine import quy_doi, diem_tot_nhat, tinh_cpa

KY_GIA_DINH = "gia_dinh"   # mã học kỳ giả cho các lần học giả định


def tc_bi_f(ket_qua, thang_diem):
    """Tổng TC các môn TỪNG bị F (tính CPA). Một môn F nhiều lần chỉ tính 1 lần,
    môn F rồi học lại qua vẫn bị tính (đã chốt ở chặng 5)."""
    mon_f = {}
    for kq in ket_qua:
        if kq["tinh_cpa"] and not quy_doi(kq["diem"], thang_diem)["qua_mon"]:
            mon_f[kq["ma_hp"]] = kq["so_tc"]
    return sum(mon_f.values())


def bi_ha_bang(tc_f, tong_tc, nguong_pct):
    """True nếu TC bị F vượt nguong_pct % tổng TC chương trình (126 × 5% = 6.3)."""
    return tc_f > tong_tc * nguong_pct / 100


def xep_loai(cpa, tc_f, tong_tc, nguong_pct, bang_xep_loai):
    """Xếp loại theo CPA, rồi hạ một bậc nếu F quá ngưỡng.
    bang_xep_loai: [{"ten", "thu_bac" (1 = cao nhất), "cpa_toi_thieu"}].
    Trả {"xep_loai": tên hoặc None (chưa đủ tốt nghiệp), "bi_ha": bool}."""
    cac_bac = sorted(bang_xep_loai, key=lambda x: x["thu_bac"])
    ha = bi_ha_bang(tc_f, tong_tc, nguong_pct)
    if cpa is None:
        return {"xep_loai": None, "bi_ha": ha}
    for i, bac in enumerate(cac_bac):
        if cpa >= bac["cpa_toi_thieu"]:
            if ha:
                i = min(i + 1, len(cac_bac) - 1)   # bậc thấp nhất thì không hạ thêm
            return {"xep_loai": cac_bac[i]["ten"], "bi_ha": ha}
    return {"xep_loai": None, "bi_ha": ha}


def du_kien(ket_qua, gia_dinh, thang_diem, tong_tc, nguong_pct, bang_xep_loai):
    """CPA nếu có thêm các điểm giả định.
    gia_dinh: [{"ma_hp", "diem", "so_tc", "tinh_cpa"}] — coi như thêm một lần học."""
    them = [{**g, "ma_hoc_ky": KY_GIA_DINH} for g in gia_dinh]
    sau = ket_qua + them
    hien_tai = tinh_cpa(ket_qua, thang_diem)
    moi = tinh_cpa(sau, thang_diem)
    tc_f = tc_bi_f(sau, thang_diem)
    return {
        "cpa_hien_tai": hien_tai["cpa"],
        "tc_tich_luy_hien_tai": hien_tai["tc_tich_luy"],
        "cpa_du_kien": moi["cpa"],
        "tc_tich_luy_du_kien": moi["tc_tich_luy"],
        "tc_bi_f": tc_f,
        **xep_loai(moi["cpa"], tc_f, tong_tc, nguong_pct, bang_xep_loai),
    }


def _diem_chu_toi_thieu(he4_can, thang_diem):
    """Điểm chữ thấp nhất có hệ 4 >= he4_can (để dễ hình dung). None nếu > 4."""
    dat = [m for m in thang_diem if m["qua_mon"] and m["he4"] >= he4_can]
    return min(dat, key=lambda m: (m["he4"], m["tu"]))["chu"] if dat else None  # A+ và A cùng 4.0 → lấy A


def _tong_da_qua(ket_qua, thang_diem):
    """Tổng điểm (hệ 4 × TC) và tổng TC của các môn ĐÃ QUA (lần cao nhất, chỉ môn tính CPA)."""
    tong_diem = tc_dat = 0
    for kq in diem_tot_nhat(ket_qua):
        if not kq["tinh_cpa"]:
            continue
        muc = quy_doi(kq["diem"], thang_diem)
        if muc["qua_mon"]:
            tong_diem += muc["he4"] * kq["so_tc"]
            tc_dat += kq["so_tc"]
    return tong_diem, tc_dat


def can_dat(ket_qua, thang_diem, tong_tc, cpa_muc_tieu):
    """Hướng 1 — học tiếp: TB hệ 4 cần cho các TC còn lại để tốt nghiệp với CPA mục tiêu.
    Khi tốt nghiệp mọi môn tính CPA đều qua, tổng = tong_tc, nên:
        can = (cpa_muc_tieu × tong_tc − tổng điểm các môn đã qua) / tc_con_lai"""
    tong_diem, tc_dat = _tong_da_qua(ket_qua, thang_diem)
    tc_con_lai = max(tong_tc - tc_dat, 0)
    if tc_con_lai == 0:
        can = None
        kha_thi = tc_dat > 0 and tong_diem / tc_dat >= cpa_muc_tieu
    else:
        can = round((cpa_muc_tieu * tong_tc - tong_diem) / tc_con_lai, 2)
        kha_thi = can <= 4.0
    return {
        "cpa_muc_tieu": cpa_muc_tieu,
        "tc_da_qua": tc_dat,
        "tc_con_lai": tc_con_lai,
        "tb_can_dat": can,
        "kha_thi": kha_thi,
        "diem_chu_tuong_ung": (_diem_chu_toi_thieu(max(can, 0), thang_diem)
                               if can is not None and kha_thi else None),
    }


def muc_tieu(ket_qua, thang_diem, tong_tc, nguong_pct, bang_xep_loai):
    """Bảng 4 xếp loại, mỗi dòng là can_dat(...) với CPA của xếp loại đó.
    Nếu đã bị hạ bằng (F quá ngưỡng) thì muốn được bậc k phải đạt CPA của bậc k−1.
    Giả định: từ nay không bị F thêm."""
    tc_f = tc_bi_f(ket_qua, thang_diem)
    ha = bi_ha_bang(tc_f, tong_tc, nguong_pct)
    tong_diem, tc_dat = _tong_da_qua(ket_qua, thang_diem)

    cac_bac = sorted(bang_xep_loai, key=lambda x: x["thu_bac"])
    cac_muc = []
    for i, bac in enumerate(cac_bac):
        if ha and i == 0:
            cpa_can = None                       # bậc cao nhất: không thể khi đã bị hạ
        elif ha:
            cpa_can = cac_bac[i - 1]["cpa_toi_thieu"]
        else:
            cpa_can = bac["cpa_toi_thieu"]
        if cpa_can is None:
            dong = {"cpa_muc_tieu": None, "tb_can_dat": None, "kha_thi": False, "diem_chu_tuong_ung": None}
        else:
            dong = can_dat(ket_qua, thang_diem, tong_tc, cpa_can)
        cac_muc.append({"xep_loai": bac["ten"], "cpa_can_dat": cpa_can,
                        "tb_can_dat": dong["tb_can_dat"], "kha_thi": dong["kha_thi"],
                        "diem_chu_tuong_ung": dong["diem_chu_tuong_ung"]})
    return {"tc_da_qua": tc_dat, "tc_con_lai": max(tong_tc - tc_dat, 0),
            "tc_bi_f": tc_f, "bi_ha": ha, "cac_muc": cac_muc}


def cai_thien(ket_qua, thang_diem, cpa_muc_tieu, he4_toi_da):
    """Hướng 2 — học cải thiện: chọn môn ĐÃ HỌC nên học lại để CPA HIỆN TẠI đạt mục tiêu.

    Học lại không đổi số TC trong CPA (mẫu số), chỉ đổi điểm (tử số):
        CPA = tổng (hệ 4 × TC) / tổng TC đã học (kể cả môn đang F)
    Môn có điểm hiện tại h, TC t, học lại đạt tối đa he4_toi_da → tử số tăng tối đa (he4_toi_da − h) × t.

    Mục tiêu: HỌC LẠI ÍT TÍN CHỈ NHẤT mà vẫn đủ điểm (bài toán cái túi 0/1, giải đúng bằng
    quy hoạch động theo tổng TC). Sau đó hạ điểm cần đạt của từng môn xuống mức vừa đủ.
    Trả thêm bảng xếp hạng: mỗi môn học lại lên tối đa thì CPA tăng bao nhiêu."""
    mon = []                                   # môn đã học, tính CPA, lần cao nhất
    for kq in diem_tot_nhat(ket_qua):
        if kq["tinh_cpa"] and kq["so_tc"] > 0:
            muc = quy_doi(kq["diem"], thang_diem)
            mon.append({"ma_hp": kq["ma_hp"], "so_tc": kq["so_tc"], "he4": muc["he4"], "chu": muc["chu"]})
    tong_tc = sum(m["so_tc"] for m in mon)
    tong_diem = sum(m["he4"] * m["so_tc"] for m in mon)
    if tong_tc == 0:
        return {"co_du_lieu": False, "cpa_hien_tai": None, "da_dat": False, "kha_thi": False,
                "cpa_sau": None, "tc_hoc_lai": 0, "cac_mon": [], "xep_hang": []}
    cpa = tong_diem / tong_tc

    ung_vien = [m for m in mon if m["he4"] < he4_toi_da]
    # Đơn vị 0.5 điểm·TC (mọi mức hệ 4 là bội của 0.5) để quy hoạch động làm việc với số nguyên
    def don_vi(x):
        return round(x * 2)

    xep_hang = sorted(
        ({"ma_hp": m["ma_hp"], "so_tc": m["so_tc"], "chu_hien_tai": m["chu"],
          "cpa_neu_hoc_lai": round((tong_diem + (he4_toi_da - m["he4"]) * m["so_tc"]) / tong_tc, 2),
          "tang": round((he4_toi_da - m["he4"]) * m["so_tc"] / tong_tc, 2)} for m in ung_vien),
        key=lambda x: (-x["tang"], x["so_tc"], x["ma_hp"]))

    ket = {"co_du_lieu": True, "cpa_hien_tai": round(cpa, 2), "cpa_muc_tieu": cpa_muc_tieu,
           "xep_hang": xep_hang}
    # Điểm·TC còn thiếu (đơn vị 0.5), LÀM TRÒN LÊN: mục tiêu 3.21 với 10 TC cần 32.1 → 64.2 → 65 đơn vị
    can = math.ceil(cpa_muc_tieu * tong_tc * 2 - 1e-9) - don_vi(tong_diem)
    if can <= 0:
        return {**ket, "da_dat": True, "kha_thi": True, "cpa_sau": round(cpa, 2),
                "tc_hoc_lai": 0, "cac_mon": []}

    # Quy hoạch động: tot[t] = (điểm tăng lớn nhất khi học lại đúng t TC, các môn đã chọn)
    tot = {0: (0, ())}
    for i, m in enumerate(ung_vien):
        tang = don_vi((he4_toi_da - m["he4"]) * m["so_tc"])
        for t, (g, chon) in list(tot.items()):
            moi = (g + tang, chon + (i,))
            if t + m["so_tc"] not in tot or tot[t + m["so_tc"]][0] < moi[0]:
                tot[t + m["so_tc"]] = moi
    du = sorted(t for t, (g, _) in tot.items() if g >= can)
    kha_thi = bool(du)
    _, chon = tot[du[0]] if kha_thi else (0, tuple(range(len(ung_vien))))   # không đủ: học lại hết

    # Mỗi môn đã chọn bắt đầu ở mức tối đa; hạ dần xuống mức thấp nhất mà tổng vẫn đủ
    cac_muc = sorted({m["he4"] for m in thang_diem if m["qua_mon"] and m["he4"] <= he4_toi_da})
    da_chon = [dict(ung_vien[i], dich=he4_toi_da) for i in chon]
    tong_tang = sum(don_vi((m["dich"] - m["he4"]) * m["so_tc"]) for m in da_chon)
    if kha_thi:
        for m in sorted(da_chon, key=lambda x: -x["he4"]):      # môn ít "dư địa" nhất hạ trước
            for muc in cac_muc:
                if muc <= m["he4"]:
                    continue
                bot = don_vi((m["dich"] - muc) * m["so_tc"])
                if tong_tang - bot >= can:
                    tong_tang -= bot
                    m["dich"] = muc
                    break

    da_chon.sort(key=lambda x: (-(x["dich"] - x["he4"]) * x["so_tc"], x["ma_hp"]))
    cac_mon, diem_chay = [], tong_diem
    for m in da_chon:
        diem_chay += (m["dich"] - m["he4"]) * m["so_tc"]
        chu = _diem_chu_toi_thieu(m["dich"], thang_diem)
        cac_mon.append({"ma_hp": m["ma_hp"], "so_tc": m["so_tc"], "chu_hien_tai": m["chu"],
                        "chu_can_dat": chu,
                        "diem_he_10_toi_thieu": next(x["tu"] for x in thang_diem if x["chu"] == chu),
                        "cpa_sau": round(diem_chay / tong_tc, 2)})
    return {**ket, "da_dat": False, "kha_thi": kha_thi, "cpa_sau": round(diem_chay / tong_tc, 2),
            "tc_hoc_lai": sum(m["so_tc"] for m in da_chon), "cac_mon": cac_mon}


# ---------- Kế hoạch kỳ tới: kết hợp học tiếp + học cải thiện ----------
THU_TU_HA = {"Khó": 0, "Vừa": 1, "Dễ": 2}     # khi hạ điểm cần đạt: môn khó được hạ trước


def _he4_phan_so(x):
    """3.5 → Fraction(7, 2). Dùng phân số để so sánh chính xác, không sai số số thực."""
    return Fraction(str(x))


def ke_hoach_ky_toi(ket_qua, thang_diem, mon_ctdt, tien_quyet, cpa_muc_tieu, he4_toi_da,
                    tc_toi_da, do_kho=None, so_mon_hoc_lai_toi_da=3, dang_hoc=()):
    """Lập kế hoạch MỘT kỳ tới để CPA sau kỳ đạt mục tiêu, gồm:
      - môn mới: môn bắt buộc (tính CPA) chưa học, theo kỳ khuyến nghị từ thấp lên,
        đủ điều kiện tiên quyết, không vượt tc_toi_da;
      - môn đang F: bắt buộc học lại;
      - học cải thiện: hệ thống tự thử thêm 0..3 môn điểm thấp nhất, giữ phương án cần điểm thấp nhất.
    Mỗi môn có "điểm cần đạt": bắt đầu cùng một mức thấp nhất đủ mục tiêu, rồi hạ dần từng môn
    xuống mức vừa đủ (môn Khó hạ trước). do_kho: {ma_hp: "Dễ"/"Vừa"/"Khó"} — chặng 6 (ML) điền;
    hiện chưa có thì mọi môn là "Vừa".
    tien_quyet: [{"ma_hp", "ma_hp_truoc", "loai"}]: tien_quyet = môn trước phải QUA;
    hoc_truoc = phải đã HỌC (kể cả F); song_hanh = đã học hoặc học cùng kỳ.
    dang_hoc: môn đang học kỳ hiện tại (chưa có điểm) → coi như sẽ qua, không xếp vào kỳ tới."""
    do_kho = do_kho or {}
    cpa_dich = _he4_phan_so(cpa_muc_tieu)
    toi_da = _he4_phan_so(he4_toi_da)
    cac_muc = sorted({_he4_phan_so(m["he4"]) for m in thang_diem if m["qua_mon"] and m["he4"] <= he4_toi_da})
    ten_mon = {m["ma_hp"]: m for m in mon_ctdt}

    # Hiện trạng: lần cao nhất mỗi môn
    tot = {kq["ma_hp"]: kq for kq in diem_tot_nhat(ket_qua)}
    tong_tc, tong_diem = 0, Fraction(0)
    da_qua, dang_f, co_the_cai_thien = set(), [], []
    for ma, kq in tot.items():
        muc = quy_doi(kq["diem"], thang_diem)
        if muc["qua_mon"]:
            da_qua.add(ma)
        if not kq["tinh_cpa"] or kq["so_tc"] == 0:
            continue
        h = _he4_phan_so(muc["he4"])
        tong_tc += kq["so_tc"]
        tong_diem += h * kq["so_tc"]
        mon = {"ma_hp": ma, "so_tc": kq["so_tc"], "h": h, "chu_hien_tai": muc["chu"]}
        if ma in dang_hoc:
            continue                                   # đang học lại / cải thiện ngay kỳ này
        if not muc["qua_mon"]:
            dang_f.append({**mon, "loai": "hoc_lai_f"})
        elif h < toi_da:
            co_the_cai_thien.append({**mon, "loai": "cai_thien"})
    co_the_cai_thien.sort(key=lambda m: (m["h"], -m["so_tc"], m["ma_hp"]))
    da_qua |= set(dang_hoc)
    da_hoc_ca_dang_hoc = set(tot) | set(dang_hoc)

    dieu_kien = {}
    for tq in tien_quyet:
        dieu_kien.setdefault(tq["ma_hp"], []).append((tq["ma_hp_truoc"], tq["loai"]))

    def du_dieu_kien(ma, trong_ky):
        for truoc, loai in dieu_kien.get(ma, []):
            if loai == "tien_quyet" and truoc not in da_qua:
                return False
            if loai == "hoc_truoc" and truoc not in da_hoc_ca_dang_hoc:
                return False
            if loai == "song_hanh" and truoc not in da_hoc_ca_dang_hoc and truoc not in trong_ky:
                return False
        return True

    ung_vien_moi = sorted(
        (m for m in mon_ctdt
         if m["tinh_cpa"] and m["bat_buoc"] and m["so_tc"] > 0 and m["ky"] is not None
         and m["ma_hp"] not in tot and m["ma_hp"] not in dang_hoc),
        key=lambda m: (m["ky"], m["ma_hp"]))

    def chon_mon_moi(con_cho):
        chon, trong_ky = [], set()
        for m in ung_vien_moi:
            if m["so_tc"] <= con_cho and du_dieu_kien(m["ma_hp"], trong_ky):
                chon.append({"ma_hp": m["ma_hp"], "so_tc": m["so_tc"], "h": None,
                             "chu_hien_tai": None, "loai": "moi", "ky": m["ky"]})
                trong_ky.add(m["ma_hp"])
                con_cho -= m["so_tc"]
        return chon

    def dat(ke_hoach, muc_cua):
        """CPA sau kỳ ≥ mục tiêu? muc_cua: ma_hp → mức hệ 4 đạt được."""
        tu, mau = tong_diem, tong_tc
        for m in ke_hoach:
            lv = muc_cua[m["ma_hp"]]
            if m["loai"] == "moi":
                tu += lv * m["so_tc"]
                mau += m["so_tc"]
            else:
                tu += (lv - m["h"]) * m["so_tc"]          # học lại: mẫu số không đổi
        return mau > 0 and tu >= cpa_dich * mau, (tu / mau if mau else None)

    def muc_hop_le(m):
        """Các mức có thể đặt cho môn: môn học lại phải cao hơn điểm hiện tại."""
        return [lv for lv in cac_muc if m["h"] is None or lv > m["h"]]

    # Thử 0..3 môn cải thiện, chọn phương án có "mức chung" thấp nhất
    phuong_an = []
    tc_f = sum(m["so_tc"] for m in dang_f)
    for k in range(0, min(so_mon_hoc_lai_toi_da, len(co_the_cai_thien)) + 1):
        con_cho = tc_toi_da - tc_f - sum(m["so_tc"] for m in co_the_cai_thien[:k])
        if con_cho < 0:
            break
        ke_hoach = dang_f + co_the_cai_thien[:k] + chon_mon_moi(con_cho)
        if not ke_hoach:
            continue
        # Mức chung thấp nhất đủ mục tiêu. Môn cải thiện chỉ có nghĩa khi điểm hiện tại < mức chung
        # (đang B mà mức chung là C thì học lại môn đó là thừa) → phương án như vậy bị bỏ.
        muc_chung = next((lv for lv in cac_muc
                          if all(m["h"] < lv for m in ke_hoach if m["loai"] == "cai_thien")
                          and dat(ke_hoach, {m["ma_hp"]: max(lv, min(muc_hop_le(m))) for m in ke_hoach})[0]),
                         None)
        _, cpa_max = dat(ke_hoach, {m["ma_hp"]: toi_da for m in ke_hoach})
        phuong_an.append((muc_chung, k, ke_hoach, cpa_max))

    cpa_hien_tai = round(float(tong_diem / tong_tc), 2) if tong_tc else None
    ket = {"cpa_hien_tai": cpa_hien_tai, "cpa_muc_tieu": cpa_muc_tieu, "tc_toi_da": tc_toi_da,
           "da_dat": bool(tong_tc) and tong_diem >= cpa_dich * tong_tc}
    if not phuong_an:
        return {**ket, "co_ke_hoach": False, "kha_thi": False, "cac_mon": [], "tc_ke_hoach": 0,
                "cpa_sau": cpa_hien_tai, "so_ky_them": None, "so_sanh": []}

    kha_thi_pa = [p for p in phuong_an if p[0] is not None]
    if kha_thi_pa:
        muc_chung, _, ke_hoach, _ = min(kha_thi_pa, key=lambda p: (p[0], p[1]))
        muc_cua = {m["ma_hp"]: max(muc_chung, min(muc_hop_le(m))) for m in ke_hoach}
        # Hạ dần theo VÒNG: mỗi vòng, lần lượt thử hạ mỗi môn MỘT bậc (môn Khó trước) nếu vẫn đạt.
        # Hạ theo vòng để các môn chênh nhau ít (tránh 1 môn bị hạ hẳn xuống D, môn khác vẫn B+).
        thu_tu = sorted(ke_hoach, key=lambda m: (THU_TU_HA[do_kho.get(m["ma_hp"], "Vừa")], -m["so_tc"], m["ma_hp"]))
        con_ha = True
        while con_ha:
            con_ha = False
            for m in thu_tu:
                thap_hon = [lv for lv in muc_hop_le(m) if lv < muc_cua[m["ma_hp"]]]
                if thap_hon:
                    thu = {**muc_cua, m["ma_hp"]: thap_hon[-1]}
                    if dat(ke_hoach, thu)[0]:
                        muc_cua, con_ha = thu, True
        so_ky_them = 0
    else:
        _, _, ke_hoach, _ = max(phuong_an, key=lambda p: (p[3], -p[1]))
        muc_cua = {m["ma_hp"]: toi_da for m in ke_hoach}
        muc_chung = None
        so_ky_them = None

    _, cpa_sau = dat(ke_hoach, muc_cua)
    if muc_chung is None and toi_da > cpa_dich:
        # Ước lượng: các kỳ sau học tc_toi_da TC môn mới, đều đạt mức tối đa
        tu = cpa_sau * (tong_tc + sum(m["so_tc"] for m in ke_hoach if m["loai"] == "moi"))
        mau = tong_tc + sum(m["so_tc"] for m in ke_hoach if m["loai"] == "moi")
        n = math.ceil((cpa_dich * mau - tu) / (tc_toi_da * (toi_da - cpa_dich)))
        so_ky_them = n if 0 < n <= 10 else None

    cac_mon = []
    for m in sorted(ke_hoach, key=lambda m: (m["loai"] == "moi", m.get("ky") or 0, m["ma_hp"])):
        lv = muc_cua[m["ma_hp"]]
        chu = _diem_chu_toi_thieu(float(lv), thang_diem)
        cac_mon.append({
            "ma_hp": m["ma_hp"],
            "ten_hp": ten_mon.get(m["ma_hp"], {}).get("ten_hp", ""),
            "so_tc": m["so_tc"],
            "loai": m["loai"],
            "ky_khuyen_nghi": ten_mon.get(m["ma_hp"], {}).get("ky"),
            "chu_hien_tai": m["chu_hien_tai"],
            "chu_can_dat": chu,
            "diem_he_10_toi_thieu": next(x["tu"] for x in thang_diem if x["chu"] == chu),
            "do_kho": do_kho.get(m["ma_hp"], "Vừa"),
        })
    # Bảng so sánh: học lại 0, 1, 2, 3 môn thì mức chung cần là gì (để sinh viên tự cân nhắc)
    so_sanh = [{"so_mon_cai_thien": k,
                "mon_cai_thien": [m["ma_hp"] for m in kh if m["loai"] == "cai_thien"],
                "muc_chung": _diem_chu_toi_thieu(float(mc), thang_diem) if mc is not None else None,
                "cpa_cao_nhat": round(float(cm), 2)}
               for mc, k, kh, cm in phuong_an]
    return {**ket, "co_ke_hoach": True, "kha_thi": muc_chung is not None, "so_sanh": so_sanh,
            "muc_chung": _diem_chu_toi_thieu(float(muc_chung), thang_diem) if muc_chung is not None else None,
            "tc_ke_hoach": sum(m["so_tc"] for m in ke_hoach),
            "so_mon_cai_thien": sum(m["loai"] == "cai_thien" for m in ke_hoach),
            "cpa_sau": round(float(cpa_sau), 2), "so_ky_them": so_ky_them, "cac_mon": cac_mon}

"""Học phần điều kiện (không tính CPA): Giáo dục quốc phòng, ngoại ngữ, Giáo dục thể chất. Python thuần, không SQL.

Người dùng chốt 19/12/2026:
- Sinh viên chỉ TICK "Đã qua" (không nhập điểm). Môn đã có điểm đạt trong bảng điểm cũng tính là đã qua.
- Tiếng Anh: ô "Đã có chứng chỉ / được miễn" → coi như xong cả nhóm ngoại ngữ; kèm dòng chú ý điều kiện chứng chỉ.
- GDTC: Lý luận TDTT (bắt buộc) + đủ số học phần tự chọn (so_hp_yeu_cau của nhóm − số môn bắt buộc, ET1: 5 − 1 = 4).
- Chưa tick thì các môn vẫn được đưa vào kế hoạch (planner): GDQP → kỳ hè gần nhất; GDTC tự chọn → chỉ ghi chú ý.
"""
from backend.services.gpa_engine import quy_doi

NHOM_GDQP, NHOM_NGOAI_NGU, NHOM_GDTC = "GDQP", "NGOAI_NGU", "GDTC"
NHOM_DIEU_KIEN = (NHOM_GDQP, NHOM_NGOAI_NGU, NHOM_GDTC)
SO_HP_GDTC_MAC_DINH = 5            # nhom_hoc_phan.so_hp_yeu_cau của GDTC (ET1, ET1-K70)

# Câu chữ người dùng chốt 19/12 (không ghi mức điểm cụ thể)
CHU_Y_CHUNG_CHI = ("Để xét tốt nghiệp cần nộp chứng chỉ ngoại ngữ đạt chuẩn đầu ra theo quy định của trường "
                   "(còn hạn khi xét).")


def qua_bang_diem(lan_hoc, thang_diem):
    """Môn có ít nhất một lần học có điểm đạt."""
    return {lh["ma_hp"] for lh in lan_hoc if lh["diem"] is not None and quy_doi(lh["diem"], thang_diem)["qua_mon"]}


def mon_dieu_kien(mon_ctdt):
    return {m["ma_hp"]: m for m in mon_ctdt if m["ma_nhom"] in NHOM_DIEU_KIEN}


def da_xong_them(mon_ctdt, da_tick, co_chung_chi):
    """Môn coi như đã qua nhờ tick (chỉ môn điều kiện của CTĐT) hoặc nhờ chứng chỉ ngoại ngữ (cả nhóm)."""
    dk = mon_dieu_kien(mon_ctdt)
    xong = {ma for ma in da_tick if ma in dk}
    if co_chung_chi:
        xong |= {ma for ma, m in dk.items() if m["ma_nhom"] == NHOM_NGOAI_NGU}
    return xong


def so_tu_chon_can(mon_ctdt, so_hp_gdtc):
    bat_buoc = [m for m in mon_ctdt if m["ma_nhom"] == NHOM_GDTC and m["bat_buoc"]]
    return max((so_hp_gdtc or SO_HP_GDTC_MAC_DINH) - len(bat_buoc), 0)


def chu_y_gdtc(mon_ctdt, da_qua, so_hp_gdtc=None):
    """Câu chú ý khi chưa đủ GDTC (None nếu đủ). da_qua: tập môn đã qua (điểm + tick + đang học)."""
    bat_buoc = [m for m in mon_ctdt if m["ma_nhom"] == NHOM_GDTC and m["bat_buoc"]]
    tu_chon = [m for m in mon_ctdt if m["ma_nhom"] == NHOM_GDTC and not m["bat_buoc"]]
    can = so_tu_chon_can(mon_ctdt, so_hp_gdtc)
    thieu_bb = [m["ten_hp"] for m in bat_buoc if m["ma_hp"] not in da_qua]
    con = max(can - sum(m["ma_hp"] in da_qua for m in tu_chon), 0)
    if not thieu_bb and not con:
        return None
    ten_bb = " + ".join(m["ten_hp"] for m in bat_buoc) or "học phần bắt buộc"
    thieu = thieu_bb + ([f"{con} học phần tự chọn"] if con else [])
    return {"chu": f"Chưa đủ Giáo dục thể chất: cần {ten_bb} + {can} học phần tự chọn (còn thiếu: {', '.join(thieu)}). "
                   "Là điều kiện xét tốt nghiệp.",
            "thieu_bat_buoc": thieu_bb, "con_thieu_tu_chon": con, "can_tu_chon": can}


def trang_thai(mon_ctdt, lan_hoc, thang_diem, da_tick, co_chung_chi, so_hp_gdtc=None):
    """Dữ liệu cho khung tick ở trang Kết quả học tập."""
    diem = qua_bang_diem(lan_hoc, thang_diem)
    dk = mon_dieu_kien(mon_ctdt)

    def dong(m):
        ma = m["ma_hp"]
        if ma in diem:
            nguon = "diem"
        elif ma in da_tick:
            nguon = "tick"
        elif co_chung_chi and m["ma_nhom"] == NHOM_NGOAI_NGU:
            nguon = "chung_chi"
        else:
            nguon = None
        return {"ma_hp": ma, "ten_hp": m["ten_hp"], "ky": m["ky"], "bat_buoc": m["bat_buoc"],
                "da_qua": nguon is not None, "nguon": nguon}

    nhom = {n: [dong(m) for m in dk.values() if m["ma_nhom"] == n] for n in NHOM_DIEU_KIEN}
    da_qua = {d["ma_hp"] for ds in nhom.values() for d in ds if d["da_qua"]}
    gdtc_bb = [d for d in nhom[NHOM_GDTC] if d["bat_buoc"]]
    gdtc_tc = [d for d in nhom[NHOM_GDTC] if not d["bat_buoc"]]
    can = so_tu_chon_can(mon_ctdt, so_hp_gdtc)
    cy = chu_y_gdtc(mon_ctdt, da_qua, so_hp_gdtc)
    nn = nhom[NHOM_NGOAI_NGU]
    return {
        "gdqp": {"mon": nhom[NHOM_GDQP], "xong": all(d["da_qua"] for d in nhom[NHOM_GDQP])},
        "ngoai_ngu": {"co_chung_chi": co_chung_chi, "mon": nn, "xong": co_chung_chi or all(d["da_qua"] for d in nn),
                      "chu_y_chung_chi": CHU_Y_CHUNG_CHI if co_chung_chi else None},
        "gdtc": {"bat_buoc": gdtc_bb, "tu_chon": gdtc_tc, "can_tu_chon": can,
                 "so_tu_chon_qua": sum(d["da_qua"] for d in gdtc_tc), "xong": cy is None, "chu_y": cy},
    }

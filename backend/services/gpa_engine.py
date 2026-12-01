"""Tầng service: tính GPA/CPA theo quy chế bằng Python thuần.
Không viết SQL ở đây. Dữ liệu vào là list/dict do repository trả về."""


def quy_doi(diem, thang_diem):
    """Điểm hệ 10 → một mức trong thang điểm (chữ, hệ 4, qua môn hay không)."""
    for muc in thang_diem:
        if muc["tu"] <= diem <= muc["den"]:
            return muc
    raise ValueError(f"Điểm {diem} không nằm trong thang điểm nào")


def diem_tot_nhat(ket_qua):
    """Học lại/cải thiện: mỗi môn chỉ giữ lần có điểm cao nhất."""
    tot_nhat = {}
    for kq in ket_qua:
        cu = tot_nhat.get(kq["ma_hp"])
        if cu is None or kq["diem"] > cu["diem"]:
            tot_nhat[kq["ma_hp"]] = kq
    return list(tot_nhat.values())


def _trung_binh_he4(danh_sach, thang_diem):
    """Trung bình hệ 4 có trọng số tín chỉ. Bỏ môn không tính CPA (GDTC...)."""
    tong_diem = tong_tc = tc_dat = 0
    for kq in danh_sach:
        if not kq["tinh_cpa"]:
            continue
        muc = quy_doi(kq["diem"], thang_diem)
        tong_diem += muc["he4"] * kq["so_tc"]
        tong_tc += kq["so_tc"]
        if muc["qua_mon"]:
            tc_dat += kq["so_tc"]
    tb = round(tong_diem / tong_tc, 2) if tong_tc else None
    return tb, tc_dat


def tinh_cpa(ket_qua, thang_diem):
    """CPA: điểm cao nhất của mỗi môn, tính trên toàn khóa."""
    cpa, tc_tich_luy = _trung_binh_he4(diem_tot_nhat(ket_qua), thang_diem)
    return {"cpa": cpa, "tc_tich_luy": tc_tich_luy}


def tinh_gpa(ket_qua, thang_diem, ma_hoc_ky):
    """GPA một kỳ: mọi môn học trong kỳ đó, kể cả môn bị F."""
    trong_ky = [kq for kq in ket_qua if kq["ma_hoc_ky"] == ma_hoc_ky]
    gpa, tc_dat = _trung_binh_he4(trong_ky, thang_diem)
    return {"ma_hoc_ky": ma_hoc_ky, "gpa": gpa, "tc_dat": tc_dat}


# Chạy thử: python -m backend.services.gpa_engine TEST01
if __name__ == "__main__":
    import sys
    from backend.core.database import get_connection
    from backend.repositories.ket_qua_repo import lay_ket_qua, lay_thang_diem

    mssv = sys.argv[1] if len(sys.argv) > 1 else "TEST01"
    with get_connection() as conn:
        ket_qua = lay_ket_qua(conn, mssv)
        thang_diem = lay_thang_diem(conn, mssv)

    print("CPA:", tinh_cpa(ket_qua, thang_diem))
    for ky in sorted({kq["ma_hoc_ky"] for kq in ket_qua}):
        print("GPA:", tinh_gpa(ket_qua, thang_diem, ky))

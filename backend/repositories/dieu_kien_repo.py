"""Repository học phần điều kiện (migration 010): môn tick "Đã qua" + cờ có chứng chỉ ngoại ngữ."""


def lay_danh_dau(conn, mssv):
    """Tập mã học phần sinh viên đã tick."""
    return {r[0] for r in conn.execute("SELECT ma_hp FROM danh_dau_hoc_phan WHERE mssv = %s", (mssv,)).fetchall()}


def lay_chung_chi(conn, mssv):
    r = conn.execute("SELECT co_chung_chi_nn FROM sinh_vien WHERE mssv = %s", (mssv,)).fetchone()
    return bool(r and r[0])


def thay_the(conn, mssv, cac_ma_hp, co_chung_chi):
    """Ghi đè toàn bộ: xóa tick cũ rồi thêm danh sách mới; cập nhật cờ chứng chỉ. Chạy trong transaction của service."""
    conn.execute("DELETE FROM danh_dau_hoc_phan WHERE mssv = %s", (mssv,))
    with conn.cursor() as cur:
        cur.executemany("INSERT INTO danh_dau_hoc_phan (mssv, ma_hp) VALUES (%s, %s)", [(mssv, m) for m in sorted(cac_ma_hp)])
    conn.execute("UPDATE sinh_vien SET co_chung_chi_nn = %s WHERE mssv = %s", (co_chung_chi, mssv))


def lay_so_hp_yeu_cau(conn, mssv, ma_nhom):
    """Số học phần nhóm phải hoàn thành (nhom_hoc_phan.so_hp_yeu_cau), vd GDTC = 5 (1 bắt buộc + 4 tự chọn)."""
    r = conn.execute(
        """SELECT n.so_hp_yeu_cau FROM sinh_vien sv JOIN nhom_hoc_phan n ON n.ma_ctdt = sv.ma_ctdt
           WHERE sv.mssv = %s AND n.ma_nhom = %s""", (mssv, ma_nhom)).fetchone()
    return r[0] if r else None

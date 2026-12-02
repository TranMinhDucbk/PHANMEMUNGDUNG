"""Repository bảng nhan_xet. Tên người viết lấy bằng JOIN sang tai_khoan (không lưu lặp, 3NF)."""

COT = """n.ma_nhan_xet, t.ten_dang_nhap, n.so_sao, n.noi_dung, n.ngay_tao, n.ngay_sua,
         n.dang_hien, n.phan_hoi_admin, n.ngay_phan_hoi"""


def _thanh_dict(r):
    if r is None:
        return None
    return {"ma_nhan_xet": r[0], "ten_dang_nhap": r[1], "so_sao": r[2], "noi_dung": r[3],
            "ngay_tao": r[4], "ngay_sua": r[5], "dang_hien": r[6],
            "phan_hoi_admin": r[7], "ngay_phan_hoi": r[8]}


def lay_danh_sach(conn, ca_bi_an):
    """Mới nhất trước. ca_bi_an=False: chỉ bình luận đang hiện (người dùng); True: tất cả (admin)."""
    dieu_kien = "" if ca_bi_an else "WHERE n.dang_hien"
    rows = conn.execute(
        f"""
        SELECT {COT}
        FROM nhan_xet n JOIN tai_khoan t ON t.ma_tai_khoan = n.ma_tai_khoan
        {dieu_kien}
        ORDER BY n.ngay_tao DESC
        LIMIT 200
        """
    ).fetchall()
    return [_thanh_dict(r) for r in rows]


def tong_hop(conn):
    """Số đánh giá đang hiện, điểm sao trung bình, số lượng từng mức 1–5 sao."""
    r = conn.execute(
        """
        SELECT count(*), round(avg(so_sao), 2),
               count(*) FILTER (WHERE so_sao = 1), count(*) FILTER (WHERE so_sao = 2),
               count(*) FILTER (WHERE so_sao = 3), count(*) FILTER (WHERE so_sao = 4),
               count(*) FILTER (WHERE so_sao = 5)
        FROM nhan_xet WHERE dang_hien
        """
    ).fetchone()
    return {"so_luong": r[0], "sao_tb": None if r[1] is None else float(r[1]),
            "theo_sao": {str(i): r[1 + i] for i in range(1, 6)}}


def lay_cua_tai_khoan(conn, ma_tai_khoan):
    r = conn.execute(
        f"""SELECT {COT} FROM nhan_xet n JOIN tai_khoan t ON t.ma_tai_khoan = n.ma_tai_khoan
            WHERE n.ma_tai_khoan = %s""",
        (ma_tai_khoan,),
    ).fetchone()
    return _thanh_dict(r)


def luu_cua_tai_khoan(conn, ma_tai_khoan, so_sao, noi_dung):
    """Chưa có thì thêm; có rồi thì sửa (mỗi tài khoản 1 đánh giá, khóa UNIQUE ma_tai_khoan).
    Sửa thì ghi ngay_sua. KHÔNG đổi dang_hien: bình luận đã bị ẩn thì sửa xong vẫn ẩn."""
    conn.execute(
        """
        INSERT INTO nhan_xet (ma_tai_khoan, so_sao, noi_dung)
        VALUES (%s, %s, %s)
        ON CONFLICT (ma_tai_khoan)
        DO UPDATE SET so_sao = EXCLUDED.so_sao, noi_dung = EXCLUDED.noi_dung, ngay_sua = now()
        """,
        (ma_tai_khoan, so_sao, noi_dung),
    )


def xoa_cua_tai_khoan(conn, ma_tai_khoan):
    return conn.execute("DELETE FROM nhan_xet WHERE ma_tai_khoan = %s", (ma_tai_khoan,)).rowcount


def dat_phan_hoi(conn, ma_nhan_xet, noi_dung, ma_admin):
    """noi_dung = None: gỡ phản hồi (cả 3 cột về NULL, khớp ràng buộc CHECK của bảng)."""
    if noi_dung is None:
        cur = conn.execute(
            """UPDATE nhan_xet SET phan_hoi_admin = NULL, ma_admin_phan_hoi = NULL, ngay_phan_hoi = NULL
               WHERE ma_nhan_xet = %s""", (ma_nhan_xet,))
    else:
        cur = conn.execute(
            """UPDATE nhan_xet SET phan_hoi_admin = %s, ma_admin_phan_hoi = %s, ngay_phan_hoi = now()
               WHERE ma_nhan_xet = %s""", (noi_dung, ma_admin, ma_nhan_xet))
    return cur.rowcount


def dat_hien(conn, ma_nhan_xet, dang_hien):
    return conn.execute("UPDATE nhan_xet SET dang_hien = %s WHERE ma_nhan_xet = %s",
                        (dang_hien, ma_nhan_xet)).rowcount


def lay_theo_ma(conn, ma_nhan_xet):
    r = conn.execute(
        f"""SELECT {COT} FROM nhan_xet n JOIN tai_khoan t ON t.ma_tai_khoan = n.ma_tai_khoan
            WHERE n.ma_nhan_xet = %s""",
        (ma_nhan_xet,),
    ).fetchone()
    return _thanh_dict(r)

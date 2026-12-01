"""Repository bảng ma_xac_thuc. Mọi phép so thời gian dùng đồng hồ của DATABASE (now()),
để không lệch giữa máy chạy Python và máy chạy PostgreSQL."""


def co_ma_gui_gan_day(conn, email, muc_dich, so_giay):
    """Trong so_giay giây vừa qua đã gửi mã cho email + mục đích này chưa?"""
    r = conn.execute(
        """
        SELECT 1 FROM ma_xac_thuc
        WHERE email = %s AND muc_dich = %s
          AND ngay_tao > now() - make_interval(secs => %s)
        LIMIT 1
        """,
        (email, muc_dich, so_giay),
    ).fetchone()
    return r is not None


def tao_ma(conn, email, muc_dich, ma_hash, so_phut_hieu_luc):
    """Lưu mã (đã băm), hết hạn sau so_phut_hieu_luc phút. Trả về ma_id."""
    r = conn.execute(
        """
        INSERT INTO ma_xac_thuc (email, muc_dich, ma_hash, het_han)
        VALUES (%s, %s, %s, now() + make_interval(mins => %s))
        RETURNING ma_id
        """,
        (email, muc_dich, ma_hash, so_phut_hieu_luc),
    ).fetchone()
    return r[0]


def lay_ma_moi_nhat(conn, email, muc_dich):
    """Mã gửi gần nhất cho email + mục đích. Mã cũ hơn coi như vô hiệu."""
    r = conn.execute(
        """
        SELECT ma_id, ma_hash, het_han > now() AS con_han, so_lan_sai, da_dung
        FROM ma_xac_thuc
        WHERE email = %s AND muc_dich = %s
        ORDER BY ngay_tao DESC
        LIMIT 1
        """,
        (email, muc_dich),
    ).fetchone()
    if r is None:
        return None
    return {"ma_id": r[0], "ma_hash": r[1], "con_han": r[2], "so_lan_sai": r[3], "da_dung": r[4]}


def tang_so_lan_sai(conn, ma_id):
    """Trả về số lần sai sau khi tăng."""
    r = conn.execute(
        "UPDATE ma_xac_thuc SET so_lan_sai = so_lan_sai + 1 WHERE ma_id = %s RETURNING so_lan_sai",
        (ma_id,),
    ).fetchone()
    return r[0]


def danh_dau_da_dung(conn, ma_id):
    conn.execute("UPDATE ma_xac_thuc SET da_dung = TRUE WHERE ma_id = %s", (ma_id,))

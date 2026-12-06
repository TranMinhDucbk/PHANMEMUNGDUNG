"""Repository lịch bận (giờ bận) của sinh viên — bảng lich_ban (migration 005, tính theo giờ)."""


def lay(conn, mssv):
    """Mọi giờ bận của sinh viên, sắp theo thứ rồi giờ bắt đầu."""
    rows = conn.execute(
        """
        SELECT thu, gio_bat_dau, gio_ket_thuc, ghi_chu
        FROM lich_ban
        WHERE mssv = %s
        ORDER BY thu, gio_bat_dau
        """,
        (mssv,),
    ).fetchall()
    # psycopg trả cột TIME thành datetime.time → đổi ra chuỗi "HH:MM" cho dễ dùng
    return [{"thu": r[0], "gio_bat_dau": r[1].strftime("%H:%M"), "gio_ket_thuc": r[2].strftime("%H:%M"),
             "ghi_chu": r[3]} for r in rows]


def thay_the(conn, mssv, gio_ban):
    """Thay TOÀN BỘ giờ bận của sinh viên bằng danh sách mới (xóa cũ, thêm mới).
    Chạy trong transaction của service: lỗi giữa chừng thì không mất lịch cũ."""
    conn.execute("DELETE FROM lich_ban WHERE mssv = %s", (mssv,))
    for g in gio_ban:
        conn.execute(
            "INSERT INTO lich_ban (mssv, thu, gio_bat_dau, gio_ket_thuc, ghi_chu) VALUES (%s, %s, %s, %s, %s)",
            (mssv, g["thu"], g["gio_bat_dau"], g["gio_ket_thuc"], g["ghi_chu"]),
        )

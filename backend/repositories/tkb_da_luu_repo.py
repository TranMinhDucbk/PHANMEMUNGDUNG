"""Repository thời khóa biểu đã lưu (migration 006): bảng tkb_lop (lớp đã chọn) + tkb_buoi (các buổi của lớp).
Giờ trong database là TIME; trả ra SỐ PHÚT từ 0h để cùng dạng với lớp đọc từ file TKB (frontend vẽ chung một kiểu)."""


def _phut(t):
    return t.hour * 60 + t.minute


def lay(conn, mssv):
    """Mọi TKB đã lưu của sinh viên: [{ma_hoc_ky, ngay_luu, lop: [{ma_hp, ten_hp, ma_lop, loai, buoi: [...]}]}],
    kỳ mới nhất trước."""
    rows = conn.execute(
        """
        SELECT l.ma_tkb_lop, l.ma_hoc_ky, l.ma_hp, h.ten_hp, l.ma_lop, l.loai, l.ngay_luu,
               b.thu, b.gio_bat_dau, b.gio_ket_thuc, b.tuan, b.phong
        FROM tkb_lop l
        JOIN hoc_phan h       ON h.ma_hp = l.ma_hp
        LEFT JOIN tkb_buoi b  ON b.ma_tkb_lop = l.ma_tkb_lop      -- LEFT: lớp không có lịch (đồ án) vẫn hiện
        WHERE l.mssv = %s
        ORDER BY l.ma_hoc_ky DESC, l.ma_hp, l.ma_lop, b.thu, b.gio_bat_dau
        """,
        (mssv,),
    ).fetchall()
    theo_ky, lop = {}, {}
    for r in rows:
        ky = theo_ky.setdefault(r[1], {"ma_hoc_ky": r[1], "ngay_luu": r[6], "lop": []})
        if r[0] not in lop:
            lop[r[0]] = {"ma_hp": r[2], "ten_hp": r[3], "ma_lop": r[4], "loai": r[5], "buoi": []}
            ky["lop"].append(lop[r[0]])
        if r[7] is not None:
            lop[r[0]]["buoi"].append({"thu": r[7], "bat_dau": _phut(r[8]), "ket_thuc": _phut(r[9]),
                                      "tuan": r[10], "phong": r[11]})
    return list(theo_ky.values())


def thay_the(conn, mssv, ma_hoc_ky, cac_lop):
    """Lưu đè TKB của một kỳ: xóa lớp cũ (buổi tự xóa theo ON DELETE CASCADE) rồi thêm lớp mới.
    Chạy trong transaction của service: lỗi giữa chừng thì TKB cũ còn nguyên."""
    conn.execute("DELETE FROM tkb_lop WHERE mssv = %s AND ma_hoc_ky = %s", (mssv, ma_hoc_ky))
    for l in cac_lop:
        ma = conn.execute(
            "INSERT INTO tkb_lop (mssv, ma_hoc_ky, ma_hp, ma_lop, loai) VALUES (%s, %s, %s, %s, %s) RETURNING ma_tkb_lop",
            (mssv, ma_hoc_ky, l["ma_hp"], l["ma_lop"], l["loai"]),
        ).fetchone()[0]
        for b in l["buoi"]:
            conn.execute(
                """INSERT INTO tkb_buoi (ma_tkb_lop, thu, gio_bat_dau, gio_ket_thuc, tuan, phong)
                   VALUES (%s, %s, make_time(%s, %s, 0), make_time(%s, %s, 0), %s, %s)""",
                (ma, b["thu"], b["bat_dau"] // 60, b["bat_dau"] % 60, b["ket_thuc"] // 60, b["ket_thuc"] % 60,
                 b["tuan"], b["phong"]),
            )


def xoa(conn, mssv, ma_hoc_ky):
    """Xóa TKB đã lưu của một kỳ. Trả số lớp đã xóa (0 = không có)."""
    return conn.execute("DELETE FROM tkb_lop WHERE mssv = %s AND ma_hoc_ky = %s", (mssv, ma_hoc_ky)).rowcount

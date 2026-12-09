"""Repository chương trình đào tạo: môn học của CTĐT, danh sách học kỳ."""


def lay_mon_theo_ctdt(conn, mssv):
    """Mọi môn trong CTĐT của sinh viên, kèm kỳ khuyến nghị và nhóm.
    Sắp xếp: theo kỳ (môn chưa có kỳ để cuối), môn bắt buộc trước, rồi theo mã."""
    rows = conn.execute(
        """
        SELECT c.ky_tu, h.ma_hp, h.ten_hp, h.so_tc, c.bat_buoc,
               n.ma_nhom, n.ten_nhom, n.tinh_cpa
        FROM sinh_vien sv
        JOIN ctdt_hoc_phan c  ON c.ma_ctdt = sv.ma_ctdt
        JOIN hoc_phan h       ON h.ma_hp = c.ma_hp
        JOIN nhom_hoc_phan n  ON n.ma_ctdt = c.ma_ctdt AND n.ma_nhom = c.ma_nhom
        WHERE sv.mssv = %s
        ORDER BY c.ky_tu NULLS LAST, c.bat_buoc DESC, h.ma_hp
        """,
        (mssv,),
    ).fetchall()
    return [
        {"ky": r[0], "ma_hp": r[1], "ten_hp": r[2], "so_tc": r[3], "bat_buoc": r[4],
         "ma_nhom": r[5], "ten_nhom": r[6], "tinh_cpa": r[7]}
        for r in rows
    ]


def lay_cac_hoc_ky(conn):
    """Danh sách mã học kỳ (20241, 20242, 20243 = hè...) để chọn trong form."""
    rows = conn.execute("SELECT ma_hoc_ky FROM hoc_ky ORDER BY ma_hoc_ky").fetchall()
    return [r[0] for r in rows]


def lay_ma_hp_trong_ctdt(conn, mssv):
    """Tập mã học phần thuộc CTĐT của sinh viên (để kiểm tra khi nhập điểm)."""
    rows = conn.execute(
        """
        SELECT c.ma_hp
        FROM sinh_vien sv JOIN ctdt_hoc_phan c ON c.ma_ctdt = sv.ma_ctdt
        WHERE sv.mssv = %s
        """,
        (mssv,),
    ).fetchall()
    return {r[0] for r in rows}


def lay_quy_che(conn, mssv):
    """Tổng TC, ngưỡng % TC bị F và bảng xếp loại theo CTĐT / quy chế của sinh viên."""
    ct = conn.execute(
        """
        SELECT ct.tong_tc, q.nguong_tc_f_pct, q.ma_quy_che
        FROM sinh_vien sv
        JOIN chuong_trinh ct ON ct.ma_ctdt = sv.ma_ctdt
        JOIN quy_che q       ON q.ma_quy_che = ct.ma_quy_che
        WHERE sv.mssv = %s
        """,
        (mssv,),
    ).fetchone()
    rows = conn.execute(
        """
        SELECT ten_xep_loai, thu_bac, cpa_toi_thieu
        FROM xep_loai_tot_nghiep WHERE ma_quy_che = %s ORDER BY thu_bac
        """,
        (ct[2],),
    ).fetchall()
    return {
        "tong_tc": ct[0],
        "nguong_pct": float(ct[1]),
        "bang_xep_loai": [{"ten": r[0], "thu_bac": r[1], "cpa_toi_thieu": float(r[2])}
                          for r in rows],
    }


def lay_tien_quyet(conn, mssv):
    """Quan hệ tiên quyết / học trước / song hành của CTĐT sinh viên (migration 008: riêng từng CTĐT,
    điều kiện của K70 không áp cho K69)."""
    rows = conn.execute(
        """
        SELECT t.ma_hp, t.ma_hp_truoc, t.loai
        FROM tien_quyet t JOIN sinh_vien sv ON sv.ma_ctdt = t.ma_ctdt
        WHERE sv.mssv = %s
        """,
        (mssv,),
    ).fetchall()
    return [{"ma_hp": r[0], "ma_hp_truoc": r[1], "loai": r[2]} for r in rows]

"""Repository bảng sinh_vien (dùng khi đăng ký) và chuong_trinh."""


def lay_sinh_vien(conn, mssv):
    r = conn.execute(
        "SELECT mssv, ho_dem, ten, ma_ctdt, khoa FROM sinh_vien WHERE mssv = %s",
        (mssv,),
    ).fetchone()
    if r is None:
        return None
    return {"mssv": r[0], "ho_dem": r[1], "ten": r[2], "ma_ctdt": r[3], "khoa": r[4]}


def tao_sinh_vien(conn, mssv, ho_dem, ten, ma_ctdt, khoa):
    conn.execute(
        """
        INSERT INTO sinh_vien (mssv, ho_dem, ten, ma_ctdt, khoa)
        VALUES (%s, %s, %s, %s, %s)
        """,
        (mssv, ho_dem, ten, ma_ctdt, khoa),
    )


def ctdt_ton_tai(conn, ma_ctdt):
    r = conn.execute("SELECT 1 FROM chuong_trinh WHERE ma_ctdt = %s", (ma_ctdt,)).fetchone()
    return r is not None


def chon_ctdt_theo_khoa(conn, ma_ctdt, khoa):
    """CTĐT cùng ngành với ma_ctdt, áp dụng cho khóa này (ET1 → K69 trở về trước dùng 'ET1', K70 trở đi
    'ET1-K70'). Không có CTĐT nào → None."""
    r = conn.execute(
        """
        SELECT c.ma_ctdt FROM chuong_trinh c
        JOIN chuong_trinh goc ON goc.ma_nganh = c.ma_nganh
        WHERE goc.ma_ctdt = %s
          AND (c.khoa_tu IS NULL OR %s >= c.khoa_tu)
          AND (c.khoa_den IS NULL OR %s <= c.khoa_den)
        ORDER BY c.khoa_tu DESC NULLS LAST
        LIMIT 1
        """,
        (ma_ctdt, khoa, khoa),
    ).fetchone()
    return r[0] if r else None

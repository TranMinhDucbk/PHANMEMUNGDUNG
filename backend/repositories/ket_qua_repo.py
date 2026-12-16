"""Tầng repository: CHỈ chạy SQL và trả dữ liệu thô dạng list/dict.
Không tính toán, không biết quy chế. Phần tính nằm ở tầng service."""


def lay_ket_qua(conn, mssv):
    """Mọi lần học đã có điểm của một sinh viên (kể cả học lại)."""
    rows = conn.execute(
        """
        SELECT k.ma_hp, k.ma_hoc_ky, k.diem_he_10, h.so_tc, n.tinh_cpa
        FROM ket_qua k
        JOIN sinh_vien sv     ON sv.mssv = k.mssv
        JOIN hoc_phan h       ON h.ma_hp = k.ma_hp
        JOIN ctdt_hoc_phan c  ON c.ma_ctdt = sv.ma_ctdt AND c.ma_hp = k.ma_hp
        JOIN nhom_hoc_phan n  ON n.ma_ctdt = c.ma_ctdt AND n.ma_nhom = c.ma_nhom
        WHERE k.mssv = %s AND k.diem_he_10 IS NOT NULL
        ORDER BY k.ma_hoc_ky, k.ma_hp
        """,
        (mssv,),   # %s + tham số riêng: chống SQL injection
    ).fetchall()
    return [
        {"ma_hp": r[0], "ma_hoc_ky": r[1], "diem": float(r[2]),
         "so_tc": r[3], "tinh_cpa": r[4]}
        for r in rows
    ]


def lay_thang_diem(conn, mssv):
    """Thang điểm theo quy chế của CTĐT mà sinh viên đang học."""
    rows = conn.execute(
        """
        SELECT t.diem_chu, t.tu_diem, t.den_diem, t.diem_he_4, t.la_qua_mon
        FROM sinh_vien sv
        JOIN chuong_trinh ct ON ct.ma_ctdt = sv.ma_ctdt
        JOIN thang_diem t    ON t.ma_quy_che = ct.ma_quy_che
        WHERE sv.mssv = %s
        ORDER BY t.tu_diem DESC
        """,
        (mssv,),
    ).fetchall()
    return [
        {"chu": r[0], "tu": float(r[1]), "den": float(r[2]),
         "he4": float(r[3]), "qua_mon": r[4]}
        for r in rows
    ]



def lay_cac_lan_hoc(conn, mssv):
    """Mọi lần học của sinh viên, KỂ CẢ lần chưa có điểm (đang học).
    Khác lay_ket_qua: hàm kia chỉ lấy lần đã có điểm, dùng để tính CPA."""
    rows = conn.execute(
        """
        SELECT ma_hp, ma_hoc_ky, diem_he_10
        FROM ket_qua
        WHERE mssv = %s
        ORDER BY ma_hp, ma_hoc_ky
        """,
        (mssv,),
    ).fetchall()
    return [
        {"ma_hp": r[0], "ma_hoc_ky": r[1], "diem": None if r[2] is None else float(r[2])}
        for r in rows
    ]



def luu_diem(conn, mssv, ma_hp, ma_hoc_ky, diem):
    """Thêm một lần học; nếu (mssv, ma_hp, ma_hoc_ky) đã có thì sửa điểm (upsert)."""
    conn.execute(
        """
        INSERT INTO ket_qua (mssv, ma_hp, ma_hoc_ky, diem_he_10)
        VALUES (%s, %s, %s, %s)
        ON CONFLICT (mssv, ma_hp, ma_hoc_ky)
        DO UPDATE SET diem_he_10 = EXCLUDED.diem_he_10
        """,
        (mssv, ma_hp, ma_hoc_ky, diem),
    )


def xoa_lan_hoc(conn, mssv, ma_hp, ma_hoc_ky):
    """Xóa một lần học. Trả về số dòng đã xóa (0 = không có để xóa)."""
    cur = conn.execute(
        "DELETE FROM ket_qua WHERE mssv = %s AND ma_hp = %s AND ma_hoc_ky = %s",
        (mssv, ma_hp, ma_hoc_ky),
    )
    return cur.rowcount

# Chạy thử: python -m backend.repositories.ket_qua_repo TEST01
if __name__ == "__main__":
    import sys
    from backend.core.database import get_connection

    mssv = sys.argv[1] if len(sys.argv) > 1 else "TEST01"
    with get_connection() as conn:
        print(f"--- Kết quả học tập của {mssv} ---")
        for kq in lay_ket_qua(conn, mssv):
            print(kq)
        print("--- Thang điểm ---")
        for td in lay_thang_diem(conn, mssv):
            print(td)


def them_dang_hoc(conn, mssv, ma_hp, ma_hoc_ky):
    """Bước B: đánh dấu đang học (lần học chưa có điểm). Đã có lần học kỳ đó (kể cả đã có điểm) → giữ nguyên."""
    conn.execute(
        """INSERT INTO ket_qua (mssv, ma_hp, ma_hoc_ky, diem_he_10) VALUES (%s, %s, %s, NULL)
           ON CONFLICT (mssv, ma_hp, ma_hoc_ky) DO NOTHING""",
        (mssv, ma_hp, ma_hoc_ky),
    )


def bo_dang_hoc(conn, mssv, ma_hp, ma_hoc_ky):
    """Bước B: bỏ đánh dấu đang học — CHỈ xóa lần học chưa có điểm, không bao giờ xóa điểm đã nhập."""
    return conn.execute(
        "DELETE FROM ket_qua WHERE mssv = %s AND ma_hp = %s AND ma_hoc_ky = %s AND diem_he_10 IS NULL",
        (mssv, ma_hp, ma_hoc_ky),
    ).rowcount

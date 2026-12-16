"""Repository kết quả mô hình ML (chặng 6): mức độ khó môn (K-Means), tham số mô hình (bảng mo_hinh_ml)."""

MA_DO_KHO = "do_kho_kmeans_v1"          # trùng ml/do_kho.py (backend không import gói ml)


def lay_do_kho(conn):
    """{ma_hp: {"muc": 1..5, "do_tin_cay": cao | trung_binh | thap}}; chưa train → {}."""
    rows = conn.execute(
        "SELECT ma_hp, muc_do, do_tin_cay FROM do_kho_hoc_phan WHERE ma_mo_hinh = %s", (MA_DO_KHO,)
    ).fetchall()
    return {r[0]: {"muc": r[1], "do_tin_cay": r[2]} for r in rows}


MA_DU_DOAN = "du_doan_diem_v1"          # trùng ml/du_doan_diem.py


def lay_mo_hinh(conn, ma_mo_hinh=MA_DU_DOAN):
    """{"thuat_toan", "ngay_huan_luyen", "tham_so"} của mô hình đã lưu; chưa train (hoặc chưa có hệ số) → None."""
    r = conn.execute(
        "SELECT thuat_toan, ngay_huan_luyen, tham_so FROM mo_hinh_ml WHERE ma_mo_hinh = %s", (ma_mo_hinh,)
    ).fetchone()
    if r is None or not r[2]:
        return None
    return {"thuat_toan": r[0], "ngay_huan_luyen": r[1], "tham_so": r[2]}


def lay_khoi_mon(conn, mssv):
    """{ma_hp: mã khối kiến thức} các môn trong CTĐT của sinh viên (đặc trưng "điểm TB cùng khối")."""
    rows = conn.execute(
        """SELECT h.ma_hp, h.ma_khoi FROM sinh_vien sv
           JOIN ctdt_hoc_phan c ON c.ma_ctdt = sv.ma_ctdt JOIN hoc_phan h ON h.ma_hp = c.ma_hp
           WHERE sv.mssv = %s""", (mssv,)
    ).fetchall()
    return {r[0]: r[1] or "KHAC" for r in rows}


def lay_cac_mo_hinh(conn):
    """Mọi mô hình đã lưu (trang quản trị, bước 6d)."""
    rows = conn.execute(
        "SELECT ma_mo_hinh, loai, thuat_toan, ngay_huan_luyen, chi_so_danh_gia, tham_so FROM mo_hinh_ml ORDER BY ma_mo_hinh"
    ).fetchall()
    return [{"ma_mo_hinh": r[0], "loai": r[1], "thuat_toan": r[2], "ngay_huan_luyen": r[3],
             "chi_so_danh_gia": r[4], "tham_so": r[5] or {}} for r in rows]


def dem_du_lieu(conn):
    """Dữ liệu huấn luyện đang có: số sinh viên / lần học có điểm, tách giả lập và thật."""
    r = conn.execute(
        """SELECT count(DISTINCT k.mssv) FILTER (WHERE sv.la_du_lieu_gia AND sv.mssv LIKE 'GL%%'),
                  count(DISTINCT k.mssv) FILTER (WHERE NOT (sv.la_du_lieu_gia AND sv.mssv LIKE 'GL%%')),
                  count(*) FILTER (WHERE sv.la_du_lieu_gia AND sv.mssv LIKE 'GL%%'),
                  count(*) FILTER (WHERE NOT (sv.la_du_lieu_gia AND sv.mssv LIKE 'GL%%'))
           FROM ket_qua k JOIN sinh_vien sv ON sv.mssv = k.mssv WHERE k.diem_he_10 IS NOT NULL"""
    ).fetchone()
    return {"sv_gia_lap": r[0], "sv_that": r[1], "lan_hoc_gia_lap": r[2], "lan_hoc_that": r[3]}

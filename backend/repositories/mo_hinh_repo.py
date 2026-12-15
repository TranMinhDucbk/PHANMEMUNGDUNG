"""Repository kết quả mô hình ML (chặng 6): mức độ khó môn (K-Means), tham số mô hình (bảng mo_hinh_ml)."""

MA_DO_KHO = "do_kho_kmeans_v1"          # trùng ml/do_kho.py (backend không import gói ml)


def lay_do_kho(conn):
    """{ma_hp: {"muc": 1..5, "do_tin_cay": cao | trung_binh | thap}}; chưa train → {}."""
    rows = conn.execute(
        "SELECT ma_hp, muc_do, do_tin_cay FROM do_kho_hoc_phan WHERE ma_mo_hinh = %s", (MA_DO_KHO,)
    ).fetchall()
    return {r[0]: {"muc": r[1], "do_tin_cay": r[2]} for r in rows}

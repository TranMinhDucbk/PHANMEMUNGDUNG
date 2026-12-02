"""Repository cho trang quản trị: danh sách tài khoản, khóa/mở, số liệu TỔNG HỢP.
Không có hàm nào trả điểm của một sinh viên cụ thể."""


COT_TK = "ma_tai_khoan, ten_dang_nhap, vai_tro, mssv, email, ngay_tao, dang_hoat_dong"


def _tk_thanh_dict(r):
    return {"ma_tai_khoan": r[0], "ten_dang_nhap": r[1], "vai_tro": r[2], "mssv": r[3],
            "email": r[4], "ngay_tao": r[5], "dang_hoat_dong": r[6]}


def lay_tai_khoan(conn, ma_tai_khoan):
    r = conn.execute(f"SELECT {COT_TK} FROM tai_khoan WHERE ma_tai_khoan = %s", (ma_tai_khoan,)).fetchone()
    return None if r is None else _tk_thanh_dict(r)


def lay_danh_sach_tai_khoan(conn, tim=None):
    """Tài khoản, mới nhất trước. KHÔNG lấy mat_khau_hash. tim: lọc theo tên đăng nhập / mssv / email."""
    dieu_kien, tham_so = "", []
    if tim:
        dieu_kien = "WHERE ten_dang_nhap ILIKE %s OR mssv ILIKE %s OR email ILIKE %s"
        mau = f"%{tim}%"                       # ILIKE: tìm không phân biệt hoa thường; % = chuỗi bất kỳ
        tham_so = [mau, mau, mau]
    rows = conn.execute(
        f"SELECT {COT_TK} FROM tai_khoan {dieu_kien} ORDER BY ngay_tao DESC",
        tham_so,
    ).fetchall()
    return [_tk_thanh_dict(r) for r in rows]


def dat_trang_thai(conn, ma_tai_khoan, dang_hoat_dong):
    cur = conn.execute("UPDATE tai_khoan SET dang_hoat_dong = %s WHERE ma_tai_khoan = %s",
                       (dang_hoat_dong, ma_tai_khoan))
    return cur.rowcount


def dem_tai_khoan(conn):
    """Số tài khoản theo vai trò và trạng thái."""
    r = conn.execute(
        """
        SELECT count(*) FILTER (WHERE vai_tro = 'user'),
               count(*) FILTER (WHERE vai_tro = 'user' AND dang_hoat_dong),
               count(*) FILTER (WHERE vai_tro = 'user' AND NOT dang_hoat_dong),
               count(*) FILTER (WHERE vai_tro = 'admin'),
               count(*) FILTER (WHERE vai_tro = 'user' AND ngay_tao > now() - interval '7 days')
        FROM tai_khoan
        """
    ).fetchone()
    return {"sinh_vien": r[0], "dang_hoat_dong": r[1], "bi_khoa": r[2], "admin": r[3],
            "dang_ky_7_ngay": r[4]}


def dem_nhap_diem(conn):
    """Bao nhiêu sinh viên (có tài khoản) đã nhập điểm, tổng số lượt điểm."""
    r = conn.execute(
        """
        SELECT count(DISTINCT k.mssv), count(*)
        FROM ket_qua k JOIN tai_khoan tk ON tk.mssv = k.mssv
        """
    ).fetchone()
    return {"so_sinh_vien": r[0], "so_luot_diem": r[1]}


def thong_ke_mon(conn, toi_thieu):
    """Theo từng môn: số sinh viên, điểm TB, tỷ lệ trượt. CHỈ môn có >= toi_thieu sinh viên,
    để không ai suy ra được điểm của một người cụ thể từ nhóm quá nhỏ."""
    rows = conn.execute(
        """
        SELECT k.ma_hp, h.ten_hp,
               count(DISTINCT k.mssv)                                   AS so_sv,
               round(avg(k.diem_he_10), 2)                              AS diem_tb,
               round(100.0 * avg(CASE WHEN t.la_qua_mon THEN 0 ELSE 1 END), 1) AS ti_le_truot
        FROM ket_qua k
        JOIN tai_khoan tk    ON tk.mssv = k.mssv
        JOIN sinh_vien sv    ON sv.mssv = k.mssv
        JOIN chuong_trinh ct ON ct.ma_ctdt = sv.ma_ctdt
        JOIN thang_diem t    ON t.ma_quy_che = ct.ma_quy_che
                            AND k.diem_he_10 BETWEEN t.tu_diem AND t.den_diem
        JOIN hoc_phan h      ON h.ma_hp = k.ma_hp
        WHERE k.diem_he_10 IS NOT NULL
        GROUP BY k.ma_hp, h.ten_hp
        HAVING count(DISTINCT k.mssv) >= %s
        ORDER BY so_sv DESC, k.ma_hp
        """,
        (toi_thieu,),
    ).fetchall()
    return [{"ma_hp": r[0], "ten_hp": r[1], "so_sinh_vien": r[2],
             "diem_tb": float(r[3]), "ti_le_truot": float(r[4])} for r in rows]


def phan_bo_cpa(conn):
    """Số sinh viên (có tài khoản) theo mức xếp loại của CPA hiện tại.
    Mức lấy từ bảng xep_loai_tot_nghiep (không viết cứng ngưỡng 3.6 / 3.2 / ... trong code)."""
    muc = conn.execute(
        "SELECT ten_xep_loai, cpa_toi_thieu FROM xep_loai_tot_nghiep WHERE ma_quy_che = 'HUST' ORDER BY thu_bac"
    ).fetchall()
    dem = dict(conn.execute(
        """
        SELECT coalesce(x.ten_xep_loai, 'Dưới mức tốt nghiệp'), count(*)
        FROM v_cpa c
        JOIN tai_khoan tk    ON tk.mssv = c.mssv
        JOIN sinh_vien sv    ON sv.mssv = c.mssv
        JOIN chuong_trinh ct ON ct.ma_ctdt = sv.ma_ctdt
        LEFT JOIN LATERAL (
            SELECT ten_xep_loai FROM xep_loai_tot_nghiep
            WHERE ma_quy_che = ct.ma_quy_che AND cpa_toi_thieu <= c.cpa
            ORDER BY thu_bac LIMIT 1
        ) x ON TRUE
        WHERE c.cpa IS NOT NULL
        GROUP BY 1
        """
    ).fetchall())
    ket_qua = [{"muc": ten, "tu_cpa": float(nguong), "so_sinh_vien": dem.get(ten, 0)} for ten, nguong in muc]
    ket_qua.append({"muc": "Dưới mức tốt nghiệp", "tu_cpa": 0.0, "so_sinh_vien": dem.get("Dưới mức tốt nghiệp", 0)})
    return ket_qua

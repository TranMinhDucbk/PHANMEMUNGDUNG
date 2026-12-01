"""Repository bảng tai_khoan: chỉ chạy SQL, không băm mật khẩu, không kiểm tra quyền.
Không gọi commit ở đây: tầng gọi (service/router) quyết định khi nào lưu hẳn."""

COT = "ma_tai_khoan, ten_dang_nhap, mat_khau_hash, vai_tro, mssv, dang_hoat_dong, email"


def _thanh_dict(r):
    if r is None:
        return None
    return {"ma_tai_khoan": r[0], "ten_dang_nhap": r[1], "mat_khau_hash": r[2],
            "vai_tro": r[3], "mssv": r[4], "dang_hoat_dong": r[5], "email": r[6]}


def tim_theo_ten_dang_nhap(conn, ten_dang_nhap):
    r = conn.execute(f"SELECT {COT} FROM tai_khoan WHERE ten_dang_nhap = %s",
                     (ten_dang_nhap,)).fetchone()
    return _thanh_dict(r)


def tim_theo_ma(conn, ma_tai_khoan):
    r = conn.execute(f"SELECT {COT} FROM tai_khoan WHERE ma_tai_khoan = %s",
                     (ma_tai_khoan,)).fetchone()
    return _thanh_dict(r)


def tim_theo_mssv(conn, mssv):
    r = conn.execute(f"SELECT {COT} FROM tai_khoan WHERE mssv = %s",
                     (mssv,)).fetchone()
    return _thanh_dict(r)



def tim_theo_email(conn, email):
    r = conn.execute(f"SELECT {COT} FROM tai_khoan WHERE email = %s", (email,)).fetchone()
    return _thanh_dict(r)

def tao_tai_khoan(conn, ten_dang_nhap, mat_khau_hash, vai_tro, mssv=None, email=None):
    """Thêm tài khoản, trả về ma_tai_khoan mới (cột IDENTITY tự tăng)."""
    r = conn.execute(
        """
        INSERT INTO tai_khoan (ten_dang_nhap, mat_khau_hash, vai_tro, mssv, email)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING ma_tai_khoan
        """,
        (ten_dang_nhap, mat_khau_hash, vai_tro, mssv, email),
    ).fetchone()
    return r[0]


def doi_mat_khau(conn, ma_tai_khoan, mat_khau_hash):
    conn.execute("UPDATE tai_khoan SET mat_khau_hash = %s WHERE ma_tai_khoan = %s",
                 (mat_khau_hash, ma_tai_khoan))


# Chạy thử: python -m backend.repositories.tai_khoan_repo
# Tạo tài khoản thử rồi ROLLBACK: không để lại dữ liệu trong database.
if __name__ == "__main__":
    from backend.core.database import get_connection

    with get_connection() as conn:
        ma = tao_tai_khoan(conn, "thu_repo", "$2b$12$chuoi_bam_gia", "user", "TEST01")
        print("Tạo xong, ma_tai_khoan =", ma)
        print("Tìm theo tên  :", tim_theo_ten_dang_nhap(conn, "thu_repo"))
        print("Tìm theo mssv :", tim_theo_mssv(conn, "TEST01"))
        print("Tìm tên không có:", tim_theo_ten_dang_nhap(conn, "khong_ton_tai"))
        conn.rollback()
        print("Đã ROLLBACK. Còn lại:", tim_theo_ten_dang_nhap(conn, "thu_repo"))

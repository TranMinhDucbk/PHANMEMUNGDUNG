"""Service quản trị: quy tắc khóa/mở tài khoản, gom thống kê tổng hợp."""
from backend.core.database import get_connection
from backend.core.security import bam_mat_khau
from backend.repositories import quan_tri_repo, sinh_vien_repo, tai_khoan_repo

# Nhóm nhỏ hơn số này thì không hiện số liệu (tránh suy ra điểm của từng người)
NGUONG_AN_DANH = 5


class KhongTimThay(Exception):
    """Không có tài khoản."""


class KhongDuocPhep(Exception):
    """Thao tác không được phép (tự khóa mình, khóa admin khác)."""


class TrungTaiKhoan(Exception):
    """Tên đăng nhập / email / MSSV đã có tài khoản, hoặc không có CTĐT cho khóa đó."""


def tao_tai_khoan(du_lieu):
    """Admin tạo tài khoản sinh viên hoặc admin, KHÔNG cần mã email (admin tự chịu trách nhiệm).
    Sinh viên: chưa có hồ sơ thì tạo sinh_vien (CTĐT theo khóa), có rồi (ví dụ TEST01) thì chỉ gắn tài khoản.
    Một transaction: lỗi giữa chừng thì không tạo gì."""
    with get_connection() as conn:
        if tai_khoan_repo.tim_theo_ten_dang_nhap(conn, du_lieu.ten_dang_nhap):
            raise TrungTaiKhoan("Tên đăng nhập đã được dùng")
        if du_lieu.email and tai_khoan_repo.tim_theo_email(conn, du_lieu.email):
            raise TrungTaiKhoan("Email này đã có tài khoản")
        if du_lieu.vai_tro == "user":
            if tai_khoan_repo.tim_theo_mssv(conn, du_lieu.mssv):
                raise TrungTaiKhoan("MSSV này đã có tài khoản")
            if sinh_vien_repo.lay_sinh_vien(conn, du_lieu.mssv) is None:
                ma_ctdt = sinh_vien_repo.chon_ctdt_theo_khoa(conn, du_lieu.ma_ctdt, du_lieu.khoa)
                if ma_ctdt is None:
                    raise TrungTaiKhoan(f"Không có chương trình đào tạo {du_lieu.ma_ctdt} cho khóa {du_lieu.khoa}")
                sinh_vien_repo.tao_sinh_vien(conn, du_lieu.mssv, du_lieu.ho_dem, du_lieu.ten, ma_ctdt, du_lieu.khoa)
        ma = tai_khoan_repo.tao_tai_khoan(conn, du_lieu.ten_dang_nhap, bam_mat_khau(du_lieu.mat_khau),
                                          du_lieu.vai_tro, du_lieu.mssv, du_lieu.email)
        return quan_tri_repo.lay_tai_khoan(conn, ma)


def danh_sach_tai_khoan(tim=None):
    with get_connection() as conn:
        return quan_tri_repo.lay_danh_sach_tai_khoan(conn, tim.strip() if tim else None)


def doi_trang_thai(admin, ma_tai_khoan, dang_hoat_dong):
    """Khóa / mở khóa tài khoản sinh viên.
    - Không tự khóa chính mình (tránh không ai vào được trang quản trị).
    - Không đụng tài khoản admin (admin quản lý bằng script trên máy chủ)."""
    if ma_tai_khoan == admin["ma_tai_khoan"]:
        raise KhongDuocPhep("Không thể tự khóa hoặc mở tài khoản của chính mình")
    with get_connection() as conn:
        tk = quan_tri_repo.lay_tai_khoan(conn, ma_tai_khoan)
        if tk is None:
            raise KhongTimThay("Không có tài khoản này")
        if tk["vai_tro"] == "admin":
            raise KhongDuocPhep("Không khóa tài khoản quản trị trên web; dùng script trên máy chủ")
        quan_tri_repo.dat_trang_thai(conn, ma_tai_khoan, dang_hoat_dong)
        tk["dang_hoat_dong"] = dang_hoat_dong
    return tk


def thong_ke():
    with get_connection() as conn:
        tai_khoan = quan_tri_repo.dem_tai_khoan(conn)
        nhap_diem = quan_tri_repo.dem_nhap_diem(conn)
        mon = quan_tri_repo.thong_ke_mon(conn, NGUONG_AN_DANH)
        cpa = quan_tri_repo.phan_bo_cpa(conn)
    tong_co_cpa = sum(m["so_sinh_vien"] for m in cpa)
    return {
        "tai_khoan": tai_khoan,
        "nhap_diem": nhap_diem,
        "nguong_an_danh": NGUONG_AN_DANH,
        # Quá ít người thì không hiện phân bố (nhìn vào là đoán được CPA của ai)
        "phan_bo_cpa": cpa if tong_co_cpa >= NGUONG_AN_DANH else None,
        "so_sinh_vien_co_cpa": tong_co_cpa,
        "mon": mon,
    }

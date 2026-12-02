"""Service quản trị: quy tắc khóa/mở tài khoản, gom thống kê tổng hợp."""
from backend.core.database import get_connection
from backend.repositories import quan_tri_repo

# Nhóm nhỏ hơn số này thì không hiện số liệu (tránh suy ra điểm của từng người)
NGUONG_AN_DANH = 5


class KhongTimThay(Exception):
    """Không có tài khoản."""


class KhongDuocPhep(Exception):
    """Thao tác không được phép (tự khóa mình, khóa admin khác)."""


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

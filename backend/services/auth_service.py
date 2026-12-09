"""Service đăng ký / đăng nhập: các quy tắc nghiệp vụ.
Không biết HTTP: báo lỗi bằng exception riêng, router đổi sang mã HTTP."""
from backend.core.database import get_connection
from backend.core.security import bam_mat_khau, kiem_tra_mat_khau, tao_token
from backend.repositories import sinh_vien_repo, tai_khoan_repo
from backend.services import xac_thuc_service


class LoiDangKy(Exception):
    """Dữ liệu đăng ký bị trùng hoặc không hợp lệ."""


class LoiDangNhap(Exception):
    """Sai tên đăng nhập hoặc mật khẩu."""


class TaiKhoanBiKhoa(Exception):
    """Tài khoản bị admin khóa (dang_hoat_dong = FALSE)."""


# Chuỗi băm giả: dùng khi không tìm thấy tên đăng nhập, để thời gian trả lời
# giống hệt trường hợp sai mật khẩu (kẻ gian không đoán được tên nào có thật).
_BAM_GIA = bam_mat_khau("khong_dung_de_dang_nhap")


def dang_ky(du_lieu):
    """Kiểm tra mã email → tạo sinh viên (nếu chưa có) + tài khoản user, trong MỘT transaction."""
    with get_connection() as conn:
        if tai_khoan_repo.tim_theo_ten_dang_nhap(conn, du_lieu.ten_dang_nhap):
            raise LoiDangKy("Tên đăng nhập đã được dùng")
        if tai_khoan_repo.tim_theo_mssv(conn, du_lieu.mssv):
            raise LoiDangKy("MSSV này đã có tài khoản")
        # Ngành ET1 có 2 CTĐT theo khóa (K69 trở về trước / K70 trở đi): hệ thống tự chọn theo khóa đã nhập
        ma_ctdt = sinh_vien_repo.chon_ctdt_theo_khoa(conn, du_lieu.ma_ctdt, du_lieu.khoa)
        if ma_ctdt is None:
            raise LoiDangKy(f"Không có chương trình đào tạo {du_lieu.ma_ctdt} cho khóa {du_lieu.khoa}")
        if tai_khoan_repo.tim_theo_email(conn, du_lieu.email):
            raise LoiDangKy("Email này đã có tài khoản")

        # Kiểm tra mã TRƯỚC mọi lệnh INSERT (mã sai sẽ commit số lần sai rồi báo lỗi).
        xac_thuc_service.kiem_tra_ma(conn, du_lieu.email, "dang_ky", du_lieu.ma)

        # Sinh viên đã có hồ sơ (ví dụ TEST01) nhưng chưa có tài khoản: chỉ gắn tài khoản.
        if sinh_vien_repo.lay_sinh_vien(conn, du_lieu.mssv) is None:
            sinh_vien_repo.tao_sinh_vien(conn, du_lieu.mssv, du_lieu.ho_dem, du_lieu.ten,
                                         ma_ctdt, du_lieu.khoa)

        ma = tai_khoan_repo.tao_tai_khoan(conn, du_lieu.ten_dang_nhap,
                                          bam_mat_khau(du_lieu.mat_khau), "user", du_lieu.mssv,
                                          du_lieu.email)
        return tai_khoan_repo.tim_theo_ma(conn, ma)
    # thoát khối with không lỗi → COMMIT cả sinh_vien lẫn tai_khoan


def dang_nhap(ten_dang_nhap, mat_khau):
    """Đúng tên + mật khẩu và tài khoản còn hoạt động → trả token."""
    with get_connection() as conn:
        tk = tai_khoan_repo.tim_theo_ten_dang_nhap(conn, ten_dang_nhap)

    if tk is None:
        kiem_tra_mat_khau(mat_khau, _BAM_GIA)   # tốn thời gian như thật
        raise LoiDangNhap("Sai tên đăng nhập hoặc mật khẩu")
    if not kiem_tra_mat_khau(mat_khau, tk["mat_khau_hash"]):
        raise LoiDangNhap("Sai tên đăng nhập hoặc mật khẩu")
    if not tk["dang_hoat_dong"]:
        raise TaiKhoanBiKhoa("Tài khoản đã bị khóa")

    return tao_token(tk["ma_tai_khoan"], tk["vai_tro"], tk["mssv"])

"""Service đánh giá ứng dụng: sinh viên viết/sửa/xóa đánh giá của mình; admin trả lời, ẩn/hiện."""
from backend.core.database import get_connection
from backend.repositories import nhan_xet_repo


class KhongDuocPhep(Exception):
    """Admin không viết đánh giá (chỉ trả lời)."""


class KhongTimThay(Exception):
    """Không có đánh giá."""


def danh_sach(nguoi_dung):
    """Sinh viên: chỉ thấy bình luận đang hiện. Admin: thấy cả bình luận đã ẩn (để kiểm duyệt)."""
    la_admin = nguoi_dung["vai_tro"] == "admin"
    with get_connection() as conn:
        cac_nhan_xet = nhan_xet_repo.lay_danh_sach(conn, ca_bi_an=la_admin)
        tong = nhan_xet_repo.tong_hop(conn)
    return {"tong_hop": tong, "nhan_xet": cac_nhan_xet}


def cua_toi(nguoi_dung):
    with get_connection() as conn:
        return nhan_xet_repo.lay_cua_tai_khoan(conn, nguoi_dung["ma_tai_khoan"])


def viet(nguoi_dung, so_sao, noi_dung):
    """Thêm hoặc sửa đánh giá của chính mình. Trả về đánh giá sau khi lưu và cờ la_moi."""
    if nguoi_dung["vai_tro"] != "user":
        raise KhongDuocPhep("Tài khoản quản trị không viết đánh giá, chỉ trả lời")
    with get_connection() as conn:
        la_moi = nhan_xet_repo.lay_cua_tai_khoan(conn, nguoi_dung["ma_tai_khoan"]) is None
        nhan_xet_repo.luu_cua_tai_khoan(conn, nguoi_dung["ma_tai_khoan"], so_sao, noi_dung)
        nx = nhan_xet_repo.lay_cua_tai_khoan(conn, nguoi_dung["ma_tai_khoan"])
    return {"la_moi": la_moi, "nhan_xet": nx}


def xoa_cua_toi(nguoi_dung):
    with get_connection() as conn:
        if nhan_xet_repo.xoa_cua_tai_khoan(conn, nguoi_dung["ma_tai_khoan"]) == 0:
            raise KhongTimThay("Bạn chưa có đánh giá nào")


def phan_hoi(admin, ma_nhan_xet, noi_dung):
    """noi_dung rỗng/None = gỡ phản hồi."""
    with get_connection() as conn:
        if nhan_xet_repo.dat_phan_hoi(conn, ma_nhan_xet, noi_dung or None, admin["ma_tai_khoan"]) == 0:
            raise KhongTimThay("Không có đánh giá này")
        return nhan_xet_repo.lay_theo_ma(conn, ma_nhan_xet)


def an_hien(ma_nhan_xet, dang_hien):
    with get_connection() as conn:
        if nhan_xet_repo.dat_hien(conn, ma_nhan_xet, dang_hien) == 0:
            raise KhongTimThay("Không có đánh giá này")
        return nhan_xet_repo.lay_theo_ma(conn, ma_nhan_xet)

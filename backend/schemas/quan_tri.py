"""Schema trang quản trị."""
from datetime import datetime

from pydantic import BaseModel


class TaiKhoanQuanTriRa(BaseModel):
    """Thông tin tài khoản admin được xem. KHÔNG có mat_khau_hash."""
    ma_tai_khoan: int
    ten_dang_nhap: str
    vai_tro: str
    mssv: str | None
    email: str | None
    ngay_tao: datetime
    dang_hoat_dong: bool


class DoiTrangThaiVao(BaseModel):
    dang_hoat_dong: bool

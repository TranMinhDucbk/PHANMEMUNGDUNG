"""Schema (Pydantic): mô tả dữ liệu vào/ra của API đăng ký, đăng nhập.
FastAPI tự kiểm tra dữ liệu gửi lên theo schema; sai thì trả lỗi 422 trước khi vào code."""
from typing import Literal

from pydantic import BaseModel, Field, field_validator


EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+$"


def _chuan_hoa_email(v):
    """Bỏ dấu cách thừa, đổi về chữ thường. Dùng với field_validator(mode="before")."""
    return v.strip().lower() if isinstance(v, str) else v


class DangKyVao(BaseModel):
    email: str = Field(pattern=EMAIL_PATTERN, max_length=254,
                       examples=["minh.nn2414250@sis.hust.edu.vn"])
    ma: str = Field(pattern=r"^\d{6}$", examples=["123456"], description="Mã 6 số nhận qua email")
    mssv: str = Field(pattern=r"^[A-Za-z0-9]{4,12}$", examples=["20241425"])
    ho_dem: str = Field(min_length=1, max_length=100, examples=["Nguyễn Nhật"])
    ten: str = Field(min_length=1, max_length=50, examples=["Minh"])
    khoa: int = Field(ge=60, le=80, examples=[69])
    ma_ctdt: str = Field(default="ET1", max_length=20)
    ten_dang_nhap: str = Field(pattern=r"^[A-Za-z0-9_.]{3,50}$", examples=["minhnn"])
    mat_khau: str = Field(min_length=8, max_length=72, examples=["matkhau123"])

    _email = field_validator("email", mode="before")(_chuan_hoa_email)


class TaiKhoanRa(BaseModel):
    """Thông tin tài khoản trả về. KHÔNG có mat_khau_hash."""
    ma_tai_khoan: int
    ten_dang_nhap: str
    vai_tro: str
    mssv: str | None
    email: str | None = None


class TokenRa(BaseModel):
    """Đúng định dạng chuẩn OAuth2, để nút Authorize trên /docs dùng được."""
    access_token: str
    token_type: str = "bearer"


class GuiMaVao(BaseModel):
    """Yêu cầu gửi mã xác thực 6 số tới email."""
    email: str = Field(pattern=EMAIL_PATTERN, max_length=254,
                       examples=["minh.nn2414250@sis.hust.edu.vn"])
    muc_dich: Literal["dang_ky", "quen_mat_khau"] = "dang_ky"

    # Chạy TRƯỚC khi kiểm tra pattern
    _email = field_validator("email", mode="before")(_chuan_hoa_email)


class DatLaiMatKhauVao(BaseModel):
    email: str = Field(pattern=EMAIL_PATTERN, max_length=254)
    ma: str = Field(pattern=r"^\d{6}$", examples=["123456"])
    mat_khau_moi: str = Field(min_length=8, max_length=72)

    _email = field_validator("email", mode="before")(_chuan_hoa_email)

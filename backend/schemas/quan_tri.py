"""Schema trang quản trị."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from backend.schemas.auth import EMAIL_PATTERN, _chuan_hoa_email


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


class TaoTaiKhoanVao(BaseModel):
    """Admin tạo tài khoản trên web (không cần mã email). Sinh viên: bắt buộc mssv, họ tên, khóa;
    CTĐT tự chọn theo khóa như lúc đăng ký. Admin: không có mssv."""
    vai_tro: Literal["user", "admin"]
    ten_dang_nhap: str = Field(pattern=r"^[A-Za-z0-9_.]{3,50}$", examples=["minhnn"])
    mat_khau: str = Field(min_length=8, max_length=72, examples=["matkhau123"])
    email: str | None = Field(None, pattern=EMAIL_PATTERN, max_length=254)
    mssv: str | None = Field(None, pattern=r"^[A-Za-z0-9]{4,12}$")
    ho_dem: str | None = Field(None, min_length=1, max_length=100)
    ten: str | None = Field(None, min_length=1, max_length=50)
    khoa: int | None = Field(None, ge=60, le=80)
    ma_ctdt: str = Field(default="ET1", max_length=20)

    @field_validator("email", mode="before")
    @classmethod
    def _email(cls, v):
        v = _chuan_hoa_email(v) if isinstance(v, str) else v
        return v or None                                  # ô trống = không có email

    @field_validator("mssv", "ho_dem", "ten", mode="before")
    @classmethod
    def _bo_trong(cls, v):
        return (v.strip() or None) if isinstance(v, str) else v

    @model_validator(mode="after")
    def _theo_vai_tro(self):
        if self.vai_tro == "user":
            thieu = [t for t, g in (("MSSV", self.mssv), ("họ và tên đệm", self.ho_dem), ("tên", self.ten),
                                     ("khóa", self.khoa)) if g is None]
            if thieu:
                raise ValueError("Tài khoản sinh viên cần: " + ", ".join(thieu))
        elif self.mssv is not None:
            raise ValueError("Tài khoản quản trị không gắn MSSV")
        return self

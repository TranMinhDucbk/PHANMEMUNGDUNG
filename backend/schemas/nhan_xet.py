"""Schema đánh giá ứng dụng."""
from datetime import datetime

from pydantic import BaseModel, Field, field_validator


def _bo_dau_cach(v):
    return v.strip() if isinstance(v, str) else v


class NhanXetVao(BaseModel):
    so_sao: int = Field(ge=1, le=5, examples=[5])
    noi_dung: str = Field(min_length=1, max_length=1000, examples=["Nhập điểm nhanh, CPA tính đúng."])

    # Bỏ dấu cách thừa TRƯỚC khi kiểm tra độ dài: "   " thành "" và bị chặn (422)
    _noi_dung = field_validator("noi_dung", mode="before")(_bo_dau_cach)


class PhanHoiVao(BaseModel):
    """Để trống / null = gỡ phản hồi."""
    noi_dung: str | None = Field(default=None, max_length=1000)

    _noi_dung = field_validator("noi_dung", mode="before")(_bo_dau_cach)


class AnHienVao(BaseModel):
    dang_hien: bool


class NhanXetRa(BaseModel):
    """Một đánh giá. Chỉ có tên đăng nhập, KHÔNG có email, mssv, mã tài khoản."""
    ma_nhan_xet: int
    ten_dang_nhap: str
    so_sao: int
    noi_dung: str
    ngay_tao: datetime
    ngay_sua: datetime | None
    dang_hien: bool
    phan_hoi_admin: str | None
    ngay_phan_hoi: datetime | None


class TongHopRa(BaseModel):
    so_luong: int
    sao_tb: float | None
    theo_sao: dict[str, int]


class DanhSachNhanXetRa(BaseModel):
    tong_hop: TongHopRa
    nhan_xet: list[NhanXetRa]


class VietNhanXetRa(BaseModel):
    la_moi: bool
    nhan_xet: NhanXetRa

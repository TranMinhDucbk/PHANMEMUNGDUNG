"""Schema nhập điểm. Pydantic kiểm tra khuôn dữ liệu; quy tắc cần database
(môn thuộc CTĐT, học kỳ tồn tại) do service kiểm tra."""
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator


class MotDiem(BaseModel):
    ma_hp: str = Field(min_length=1, max_length=10, examples=["MI1111"])
    ma_hoc_ky: str = Field(pattern=r"^\d{4}[123]$", examples=["20241"])
    # None = đang học, chưa có điểm. Decimal để giữ đúng 1 chữ số thập phân (8.7 không thành 8.69999)
    diem: Decimal | None = Field(default=None, ge=0, le=10, decimal_places=1, examples=[8.7])


class NhapDiemVao(BaseModel):
    """Lưu một lúc nhiều môn (nút "Lưu bảng điểm" trên form)."""
    diem: list[MotDiem] = Field(min_length=1, max_length=300)

    @field_validator("diem")
    @classmethod
    def khong_trung(cls, ds):
        da_co = set()
        for d in ds:
            khoa = (d.ma_hp, d.ma_hoc_ky)
            if khoa in da_co:
                raise ValueError(f"{d.ma_hp} kỳ {d.ma_hoc_ky} xuất hiện 2 lần trong cùng một lần lưu")
            da_co.add(khoa)
        return ds

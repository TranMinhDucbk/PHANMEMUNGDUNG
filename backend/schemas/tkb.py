"""Schema xếp thời khóa biểu: giờ bận, và dữ liệu gửi lên khi xếp.
Giờ trong API viết "HH:MM"; trong lớp học (đọc từ file TKB) giờ là SỐ PHÚT tính từ 0h (405 = 06:45)."""
import re

from pydantic import BaseModel, Field, field_validator, model_validator

GIO = r"^([01]\d|2[0-3]):[0-5]\d$"      # 00:00 … 23:59


class GioBan(BaseModel):
    """Một khoảng giờ bận trong tuần (bắt buộc né khi xếp)."""
    thu: int = Field(ge=2, le=8, description="2 = Thứ hai … 8 = Chủ nhật", examples=[3])
    gio_bat_dau: str = Field(pattern=GIO, examples=["13:00"])
    gio_ket_thuc: str = Field(pattern=GIO, examples=["17:00"])
    ghi_chu: str | None = Field(None, max_length=100, examples=["đi làm thêm"])

    @model_validator(mode="after")
    def bat_dau_truoc_ket_thuc(self):
        # "HH:MM" cùng độ dài nên so chuỗi = so giờ
        if self.gio_bat_dau >= self.gio_ket_thuc:
            raise ValueError("Giờ bắt đầu phải trước giờ kết thúc")
        return self


class GioBanVao(BaseModel):
    gio_ban: list[GioBan] = Field(default_factory=list, max_length=30)


class BuoiVao(BaseModel):
    thu: int = Field(ge=2, le=8)
    bat_dau: int = Field(ge=0, le=1440, description="phút tính từ 0h")
    ket_thuc: int = Field(ge=0, le=1440)
    tuan: str = Field("", max_length=200, pattern=r"^[0-9,\- ]*$", description='"25-32,34-42"; trống = mọi tuần')
    phong: str = Field("", max_length=50)

    @model_validator(mode="after")
    def kiem_tra(self):
        if self.bat_dau >= self.ket_thuc:
            raise ValueError("Buổi học: giờ bắt đầu phải trước giờ kết thúc")
        if any(int(t) > 53 for t in re.findall(r"\d+", self.tuan)):
            raise ValueError("Tuần phải trong khoảng 1–53")
        return self


class LopVao(BaseModel):
    """Một lớp, đúng dạng /api/tkb/doc-file trả về."""
    ma_lop: str = Field(max_length=20)
    ma_hp: str = Field(max_length=20)
    loai: str = Field("", max_length=20)
    ma_lop_kem: str | None = Field(None, max_length=20)
    ghi_chu: str = Field("", max_length=500)
    can_tn: bool = False
    sl_dk: int | None = None
    sl_max: int | None = None
    buoi: list[BuoiVao] = Field(default_factory=list, max_length=30)


class MonVao(BaseModel):
    ten_hp: str = Field("", max_length=200)
    lop: list[LopVao] = Field(max_length=600)


class XepVao(BaseModel):
    """Xếp TKB. mon_tkb: lớp của các môn muốn học (frontend lấy từ kết quả đọc file, chỉ gửi môn cần xếp).
    Giờ bận KHÔNG gửi ở đây: backend tự lấy giờ bận đã lưu."""
    mon_tkb: dict[str, MonVao] = Field(max_length=15)
    danh_sach_mon: list[str] = Field(min_length=1, max_length=15, examples=[["ET2060", "MI2020"]])
    co_dinh: dict[str, list[str]] = Field(default_factory=dict, description="môn → lớp tự chọn",
                                         examples=[{"MI2020": ["161234"]}])
    ngay_nghi: list[int] = Field(default_factory=list, max_length=7, examples=[[7]])

    @field_validator("mon_tkb")
    @classmethod
    def lop_dung_mon(cls, v):
        # Lớp của môn nào phải mang đúng mã môn đó (kể cả lớp thí nghiệm): không ghép lớp môn khác vào
        for ma, mon in v.items():
            sai = [l.ma_lop for l in mon.lop if l.ma_hp != ma]
            if sai:
                raise ValueError(f"{ma}: lớp {', '.join(sai[:5])} không phải lớp của môn này")
        return v

    @field_validator("ngay_nghi")
    @classmethod
    def ngay_hop_le(cls, v):
        if any(not 2 <= t <= 8 for t in v):
            raise ValueError("Ngày muốn nghỉ phải từ 2 (Thứ hai) tới 8 (Chủ nhật)")
        return sorted(set(v))


class LopLuu(BaseModel):
    """Một lớp trong TKB lưu lại (lấy từ phương án đã xếp)."""
    ma_hp: str = Field(max_length=10)
    ma_lop: str = Field(max_length=20)
    loai: str = Field("", max_length=20)
    buoi: list[BuoiVao] = Field(default_factory=list, max_length=30)


class LuuTkbVao(BaseModel):
    lop: list[LopLuu] = Field(min_length=1, max_length=40)

    @field_validator("lop")
    @classmethod
    def khong_trung_lop(cls, v):
        ma = [l.ma_lop for l in v]
        if len(ma) != len(set(ma)):
            raise ValueError("Một lớp xuất hiện 2 lần")
        return v

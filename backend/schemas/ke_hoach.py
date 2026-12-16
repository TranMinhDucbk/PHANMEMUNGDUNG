"""Schema kế hoạch học tập (Planner)."""
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from backend.services.planner import TC_TOI_DA_KY_CHINH, TC_TOI_DA_KY_HE, TC_TOI_THIEU_KY_CHINH


class KeHoachVao(BaseModel):
    """Thông tin sinh viên chọn để lập lộ trình. Số tín chỉ theo quy chế: kỳ chính 12–24, hè 0–8;
    đang bị cảnh cáo học vụ thì kỳ đầu 8–14 (planner kiểm tra chi tiết từng kỳ)."""
    kich_ban: Literal["ra_truong_som", "gian_tai", "nang_cpa", "tuy_chinh"] = "tuy_chinh"
    tc_moi_ky: int = Field(ge=TC_TOI_THIEU_KY_CHINH, le=TC_TOI_DA_KY_CHINH, examples=[20])
    canh_cao: bool = Field(False, description="Đang bị cảnh cáo học vụ: kỳ đầu của lộ trình chỉ 8–14 TC")
    tc_ky_he: int = Field(0, ge=0, le=TC_TOI_DA_KY_HE, examples=[0])
    tc_theo_ky: dict[str, int] = Field(default_factory=dict, examples=[{"20271": 10}])
    ma_mo_dun: str | None = Field(None, max_length=20, examples=["MD1"])
    bo_tro: list[str] = Field(default_factory=list, max_length=3, examples=[["EM1010", "ED3220", "ET3262"]])
    tot_nghiep: Literal["datn", "nghien_cuu"] = "datn"
    ky_bat_dau: str | None = Field(None, pattern=r"^\d{4}[12]$", examples=["20262"])
    # Kỳ đang học (sinh viên chọn); không gửi thì đoán theo ngày. Lộ trình bắt đầu từ kỳ chính sau kỳ này.
    ky_hien_tai: str | None = Field(None, pattern=r"^\d{4}[123]$", examples=["20261"])

    @field_validator("tc_theo_ky")
    @classmethod
    def kiem_tra_tung_ky(cls, d):
        import re
        for ma, so in d.items():
            if not re.fullmatch(r"\d{4}[123]", ma):
                raise ValueError(f"Mã học kỳ {ma} không hợp lệ")
            tran = TC_TOI_DA_KY_HE if ma.endswith("3") else TC_TOI_DA_KY_CHINH
            if not 0 <= so <= tran:
                raise ValueError(f"Kỳ {ma}: số tín chỉ phải từ 0 đến {tran} (quy chế)")
            # mức tối thiểu (12, hoặc 8 khi cảnh cáo) do planner kiểm tra vì cần biết kỳ đầu
        return d

    @field_validator("bo_tro")
    @classmethod
    def khong_trung(cls, ds):
        if len(set(ds)) != len(ds):
            raise ValueError("Môn bổ trợ bị chọn trùng")
        return ds


class GoiYSoNamVao(KeHoachVao):
    """Như KeHoachVao, thêm số năm muốn học (tính từ lúc nhập học), bước 0,5 năm, và CPA mục tiêu (tùy chọn)."""
    so_nam: float = Field(ge=2, le=8, examples=[4])
    # Chặng 6 bước 6c: có thì kiểm tra thêm CPA mục tiêu có đạt được trong số năm đó không
    cpa_muc_tieu: float | None = Field(None, ge=0, le=4, examples=[3.2])
    tc_moi_ky: int = Field(20, ge=TC_TOI_THIEU_KY_CHINH, le=TC_TOI_DA_KY_CHINH)   # không dùng: hệ thống tự thử

    @field_validator("so_nam")
    @classmethod
    def buoc_nua_nam(cls, x):
        if round(x * 2) != x * 2:
            raise ValueError("Số năm phải theo bước 0,5 (ví dụ 3.5, 4, 4.5)")
        return x

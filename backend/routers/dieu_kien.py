"""API học phần điều kiện (GDQP, ngoại ngữ, GDTC dạng tick) + điều kiện tốt nghiệp. mssv LUÔN lấy từ token."""
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from backend.core.phan_quyen import lay_nguoi_dung_hien_tai
from backend.services import dieu_kien_service

router = APIRouter(prefix="/api/dieu-kien", tags=["Học phần điều kiện"])


class DieuKienVao(BaseModel):
    danh_dau: list[str] = Field(default_factory=list, max_length=100, examples=[["MIL1210", "PE1014"]])
    co_chung_chi_nn: bool = False


def _mssv_cua(nguoi_dung):
    if nguoi_dung["mssv"] is None:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Chỉ tài khoản sinh viên mới có học phần điều kiện")
    return nguoi_dung["mssv"]


@router.get("")
def lay(nguoi_dung=Depends(lay_nguoi_dung_hien_tai)):
    """Trạng thái 3 nhóm: GDQP, ngoại ngữ (kèm cờ chứng chỉ), GDTC (bắt buộc + tự chọn, đếm x/4)."""
    return dieu_kien_service.lay(_mssv_cua(nguoi_dung))


@router.put("")
def luu(du_lieu: DieuKienVao, nguoi_dung=Depends(lay_nguoi_dung_hien_tai)):
    """Ghi đè toàn bộ: danh sách môn đã tick + có chứng chỉ ngoại ngữ hay không."""
    try:
        return dieu_kien_service.luu(_mssv_cua(nguoi_dung), du_lieu.danh_dau, du_lieu.co_chung_chi_nn)
    except dieu_kien_service.LoiDieuKien as loi:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(loi))


@router.get("/tot-nghiep")
def tot_nghiep(nguoi_dung=Depends(lay_nguoi_dung_hien_tai)):
    """Danh sách kiểm tra điều kiện tốt nghiệp (thẻ ở Tổng quan)."""
    return dieu_kien_service.tot_nghiep(_mssv_cua(nguoi_dung))

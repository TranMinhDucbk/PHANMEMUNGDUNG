"""API What-if. mssv LUÔN lấy từ token. Chỉ tính, không lưu gì.
Sinh viên chỉ nêu CPA mục tiêu, không phải tự đoán điểm từng môn."""
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status

from backend.core.phan_quyen import lay_nguoi_dung_hien_tai
from backend.services import what_if_service

router = APIRouter(prefix="/api/what-if", tags=["What-if"])


def _mssv_cua(nguoi_dung):
    """Chỉ tài khoản sinh viên mới có bảng điểm (admin không có mssv)."""
    if nguoi_dung["mssv"] is None:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Chỉ tài khoản sinh viên mới dùng được What-if")
    return nguoi_dung["mssv"]


@router.get("")
def phan_tich(
    cpa_muc_tieu: float = Query(ge=0, le=4, examples=[3.2]),
    toi_da: Literal["A", "B+", "B", "C+", "C"] = Query("B+", description="Mức cao nhất nghĩ mình đạt được"),
    tc_toi_da: int = Query(24, ge=8, le=24, description="Tín chỉ tối đa kỳ tới: 12–24, đang cảnh cáo 8–14"),
    canh_cao: bool = Query(False, description="Đang bị cảnh cáo học vụ"),
    nguoi_dung=Depends(lay_nguoi_dung_hien_tai),
):
    """Muốn CPA = cpa_muc_tieu thì: kế hoạch kỳ tới (môn mới + học cải thiện, điểm cần đạt từng môn);
    (1) các môn còn lại cần TB bao nhiêu; (2) chỉ học cải thiện thì môn nào, lên mức nào."""
    try:
        return what_if_service.phan_tich(_mssv_cua(nguoi_dung), cpa_muc_tieu, toi_da, tc_toi_da, canh_cao)
    except what_if_service.LoiWhatIf as loi:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(loi))


@router.get("/muc-tieu")
def muc_tieu(nguoi_dung=Depends(lay_nguoi_dung_hien_tai)):
    """Muốn đạt từng xếp loại thì các môn còn lại cần trung bình bao nhiêu."""
    return what_if_service.muc_tieu(_mssv_cua(nguoi_dung))

"""API Dự báo (chặng 6 bước 6b). mssv LUÔN lấy từ token. Chỉ tính, không lưu gì."""
from fastapi import APIRouter, Depends, HTTPException, status

from backend.core.phan_quyen import lay_nguoi_dung_hien_tai
from backend.services import du_bao_service

router = APIRouter(prefix="/api/du-bao", tags=["Dự báo (ML)"])


@router.get("")
def du_bao(nguoi_dung=Depends(lay_nguoi_dung_hien_tai)):
    """Điểm dự báo từng môn còn lại (± sai số MAE) và CPA dự kiến khi ra trường. Mô hình học trên dữ liệu giả lập."""
    if nguoi_dung["mssv"] is None:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Chỉ tài khoản sinh viên mới dùng được Dự báo")
    return du_bao_service.du_bao_sinh_vien(nguoi_dung["mssv"])

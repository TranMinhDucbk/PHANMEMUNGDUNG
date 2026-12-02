"""API đánh giá ứng dụng (bình luận công khai). Mọi API cần đăng nhập."""
from fastapi import APIRouter, Depends, HTTPException, Response, status

from backend.core.phan_quyen import lay_nguoi_dung_hien_tai, yeu_cau_admin
from backend.schemas.nhan_xet import (AnHienVao, DanhSachNhanXetRa, NhanXetRa, NhanXetVao,
                                      PhanHoiVao, VietNhanXetRa)
from backend.services import nhan_xet_service

router = APIRouter(prefix="/api/nhan-xet", tags=["Đánh giá"])


@router.get("", response_model=DanhSachNhanXetRa)
def danh_sach(nguoi_dung=Depends(lay_nguoi_dung_hien_tai)):
    """Tổng hợp số sao + các đánh giá (admin thấy cả đánh giá đã ẩn)."""
    return nhan_xet_service.danh_sach(nguoi_dung)


# Các route "/cua-toi" khai báo TRƯỚC "/{ma_nhan_xet}" để không bị hiểu nhầm "cua-toi" là một mã
@router.get("/cua-toi", response_model=NhanXetRa | None)
def cua_toi(nguoi_dung=Depends(lay_nguoi_dung_hien_tai)):
    """Đánh giá của chính mình, chưa có thì null."""
    return nhan_xet_service.cua_toi(nguoi_dung)


@router.put("/cua-toi", response_model=VietNhanXetRa)
def viet(du_lieu: NhanXetVao, nguoi_dung=Depends(lay_nguoi_dung_hien_tai)):
    """Viết mới hoặc sửa đánh giá của mình (mỗi tài khoản 1 đánh giá)."""
    try:
        return nhan_xet_service.viet(nguoi_dung, du_lieu.so_sao, du_lieu.noi_dung)
    except nhan_xet_service.KhongDuocPhep as loi:
        raise HTTPException(status.HTTP_403_FORBIDDEN, str(loi))


@router.delete("/cua-toi", status_code=status.HTTP_204_NO_CONTENT)
def xoa_cua_toi(nguoi_dung=Depends(lay_nguoi_dung_hien_tai)):
    """Xóa đánh giá của mình. 204 = thành công, không có nội dung trả về."""
    try:
        nhan_xet_service.xoa_cua_toi(nguoi_dung)
    except nhan_xet_service.KhongTimThay as loi:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(loi))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------- Admin ----------
@router.put("/{ma_nhan_xet}/phan-hoi", response_model=NhanXetRa)
def phan_hoi(ma_nhan_xet: int, du_lieu: PhanHoiVao, admin=Depends(yeu_cau_admin)):
    """Admin trả lời công khai (nội dung rỗng = gỡ phản hồi)."""
    try:
        return nhan_xet_service.phan_hoi(admin, ma_nhan_xet, du_lieu.noi_dung)
    except nhan_xet_service.KhongTimThay as loi:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(loi))


@router.patch("/{ma_nhan_xet}", response_model=NhanXetRa)
def an_hien(ma_nhan_xet: int, du_lieu: AnHienVao, admin=Depends(yeu_cau_admin)):
    """Admin ẩn (false) / hiện lại (true) một đánh giá. Không xóa."""
    try:
        return nhan_xet_service.an_hien(ma_nhan_xet, du_lieu.dang_hien)
    except nhan_xet_service.KhongTimThay as loi:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(loi))

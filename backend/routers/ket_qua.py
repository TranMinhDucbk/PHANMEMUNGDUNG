"""API nhập điểm. mssv LUÔN lấy từ token, không nhận từ URL hay dữ liệu gửi lên."""
from fastapi import APIRouter, Depends, HTTPException, status

from backend.core.phan_quyen import lay_nguoi_dung_hien_tai
from backend.schemas.ket_qua import NhapDiemVao
from backend.services import ket_qua_service

router = APIRouter(prefix="/api/ket-qua", tags=["Nhập điểm"])


def _mssv_cua(nguoi_dung):
    """Chỉ tài khoản sinh viên mới có bảng điểm (admin không có mssv)."""
    if nguoi_dung["mssv"] is None:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Chỉ tài khoản sinh viên mới có bảng điểm")
    return nguoi_dung["mssv"]


@router.get("/form")
def lay_form(nguoi_dung=Depends(lay_nguoi_dung_hien_tai)):
    """Dữ liệu cho form nhập điểm: môn theo kỳ khuyến nghị + điểm đã nhập."""
    return ket_qua_service.tao_form(_mssv_cua(nguoi_dung))


@router.put("")
def luu_bang_diem(du_lieu: NhapDiemVao, nguoi_dung=Depends(lay_nguoi_dung_hien_tai)):
    """Thêm hoặc sửa điểm nhiều môn một lúc. Có một dòng sai thì không lưu gì."""
    try:
        return ket_qua_service.luu_bang_diem(_mssv_cua(nguoi_dung), du_lieu.diem)
    except ket_qua_service.LoiNhapDiem as loi:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, loi.cac_loi)


@router.delete("/{ma_hp}/{ma_hoc_ky}")
def xoa_lan_hoc(ma_hp: str, ma_hoc_ky: str, nguoi_dung=Depends(lay_nguoi_dung_hien_tai)):
    """Xóa một lần học nhập nhầm. Chỉ xóa được điểm của chính mình (mssv lấy từ token)."""
    try:
        return ket_qua_service.xoa_lan_hoc(_mssv_cua(nguoi_dung), ma_hp, ma_hoc_ky)
    except ket_qua_service.KhongTimThay as loi:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(loi))

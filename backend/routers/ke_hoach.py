"""API kế hoạch học tập (Planner). mssv LUÔN lấy từ token; kế hoạch của người khác → 404."""
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from backend.core.phan_quyen import lay_nguoi_dung_hien_tai
from backend.schemas.ke_hoach import GoiYSoNamVao, KeHoachVao
from backend.services import ke_hoach_service as kh

router = APIRouter(prefix="/api/ke-hoach", tags=["Kế hoạch học tập"])


def _mssv_cua(nguoi_dung):
    if nguoi_dung["mssv"] is None:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Chỉ tài khoản sinh viên mới lập kế hoạch học tập")
    return nguoi_dung["mssv"]


@router.get("/lua-chon")
def lua_chon(ky_hien_tai: str | None = Query(None, pattern=r"^\d{4}[123]$", description="Kỳ đang học; bỏ trống = theo ngày"),
             nguoi_dung=Depends(lay_nguoi_dung_hien_tai)):
    """Dữ liệu cho form: mô đun, môn bổ trợ, kỳ hiện tại, kỳ bắt đầu gợi ý, giới hạn tín chỉ theo quy chế."""
    return kh.lua_chon(_mssv_cua(nguoi_dung), ky_hien_tai)


@router.post("/xem")
def xem_truoc(du_lieu: KeHoachVao, nguoi_dung=Depends(lay_nguoi_dung_hien_tai)):
    """Lập lộ trình để xem, không lưu."""
    try:
        return kh.xem_truoc(_mssv_cua(nguoi_dung), du_lieu)
    except kh.LoiKeHoach as loi:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(loi))


@router.post("/goi-y-so-nam")
def goi_y_so_nam(du_lieu: GoiYSoNamVao, nguoi_dung=Depends(lay_nguoi_dung_hien_tai)):
    """Muốn tốt nghiệp sau N năm: có kịp không, nên học bao nhiêu tín chỉ mỗi kỳ, kịch bản nào."""
    try:
        return kh.goi_y_so_nam(_mssv_cua(nguoi_dung), du_lieu)
    except kh.LoiKeHoach as loi:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(loi))


@router.post("", status_code=status.HTTP_201_CREATED)
def luu(du_lieu: KeHoachVao, nguoi_dung=Depends(lay_nguoi_dung_hien_tai)):
    """Lập lộ trình và lưu (201 = đã tạo)."""
    try:
        return kh.luu(_mssv_cua(nguoi_dung), du_lieu)
    except kh.LoiKeHoach as loi:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(loi))
    except kh.QuaNhieu as loi:
        raise HTTPException(status.HTTP_409_CONFLICT, str(loi))


@router.get("")
def danh_sach(nguoi_dung=Depends(lay_nguoi_dung_hien_tai)):
    """Các kế hoạch đã lưu của mình."""
    return kh.danh_sach(_mssv_cua(nguoi_dung))


@router.get("/{ma_ke_hoach}")
def chi_tiet(ma_ke_hoach: int, nguoi_dung=Depends(lay_nguoi_dung_hien_tai)):
    try:
        return kh.chi_tiet(_mssv_cua(nguoi_dung), ma_ke_hoach)
    except kh.KhongTimThay as loi:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(loi))


@router.patch("/{ma_ke_hoach}/chot")
def chot(ma_ke_hoach: int, nguoi_dung=Depends(lay_nguoi_dung_hien_tai)):
    """Chốt kế hoạch này (các kế hoạch khác bỏ chốt)."""
    try:
        return kh.chot(_mssv_cua(nguoi_dung), ma_ke_hoach)
    except kh.KhongTimThay as loi:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(loi))


@router.delete("/{ma_ke_hoach}", status_code=status.HTTP_204_NO_CONTENT)
def xoa(ma_ke_hoach: int, nguoi_dung=Depends(lay_nguoi_dung_hien_tai)):
    try:
        kh.xoa(_mssv_cua(nguoi_dung), ma_ke_hoach)
    except kh.KhongTimThay as loi:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(loi))
    return Response(status_code=status.HTTP_204_NO_CONTENT)

"""API thời khóa biểu: đọc file TKB của trường, giờ bận, xếp lớp. mssv LUÔN lấy từ token; admin 403."""
from fastapi import APIRouter, Depends, File, HTTPException, Path, Response, UploadFile, status

from backend.core.phan_quyen import lay_nguoi_dung_hien_tai
from backend.schemas.tkb import GioBanVao, LuuTkbVao, XepVao
from backend.services import tkb_service as tkb

router = APIRouter(prefix="/api/tkb", tags=["Thời khóa biểu"])


def _mssv_cua(nguoi_dung):
    if nguoi_dung["mssv"] is None:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Chỉ tài khoản sinh viên mới xếp thời khóa biểu")
    return nguoi_dung["mssv"]


# "def" thường (không async): FastAPI chạy hàm trong luồng riêng, đọc file ~1–2 s không làm treo server
@router.post("/doc-file")
def doc_file(file: UploadFile = File(..., description="File TKB của trường (.xlsx/.csv, ≤ 10 MB)"),
             nguoi_dung=Depends(lay_nguoi_dung_hien_tai)):
    """Đọc file TKB (không lưu file) → lớp của các môn trong CTĐT + môn gợi ý cho kỳ của file."""
    mssv = _mssv_cua(nguoi_dung)
    # Đọc tối đa 10 MB + 1 byte: đủ biết file có quá lớn không mà không phải đọc hết file khổng lồ
    noi_dung = file.file.read(tkb.KICH_THUOC_TOI_DA + 1)
    try:
        return tkb.doc_file(mssv, noi_dung, file.filename)
    except tkb.FileQuaLon as loi:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, str(loi))
    except tkb.LoiTkb as loi:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(loi))


@router.get("/gio-ban")
def lay_gio_ban(nguoi_dung=Depends(lay_nguoi_dung_hien_tai)):
    return tkb.lay_gio_ban(_mssv_cua(nguoi_dung))


@router.put("/gio-ban")
def luu_gio_ban(du_lieu: GioBanVao, nguoi_dung=Depends(lay_nguoi_dung_hien_tai)):
    """Thay toàn bộ giờ bận (gửi danh sách rỗng = xóa hết)."""
    return tkb.luu_gio_ban(_mssv_cua(nguoi_dung), [g.model_dump() for g in du_lieu.gio_ban])


@router.post("/xep")
def xep(du_lieu: XepVao, nguoi_dung=Depends(lay_nguoi_dung_hien_tai)):
    """Xếp lớp: tối đa 5 phương án không trùng lịch, né giờ bận, ưu tiên ngày muốn nghỉ."""
    try:
        return tkb.xep(_mssv_cua(nguoi_dung), du_lieu)
    except tkb.LoiTkb as loi:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(loi))


# ---------- TKB đã lưu (mỗi kỳ một TKB; tải file mới thì xếp lại và lưu đè) ----------
MA_KY = Path(pattern=r"^\d{4}[123]$", description="Mã học kỳ, ví dụ 20252")


@router.get("/da-luu")
def lay_da_luu(nguoi_dung=Depends(lay_nguoi_dung_hien_tai)):
    """Các TKB đã lưu, kỳ mới nhất trước."""
    return tkb.lay_da_luu(_mssv_cua(nguoi_dung))


@router.put("/da-luu/{ma_hoc_ky}")
def luu_tkb(du_lieu: LuuTkbVao, ma_hoc_ky: str = MA_KY, nguoi_dung=Depends(lay_nguoi_dung_hien_tai)):
    """Lưu (đè) TKB của kỳ này: các lớp của phương án đã chọn, kèm lịch học."""
    try:
        return tkb.luu_tkb(_mssv_cua(nguoi_dung), ma_hoc_ky, [l.model_dump() for l in du_lieu.lop])
    except tkb.LoiTkb as loi:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(loi))


@router.put("/dang-hoc/{ma_hoc_ky}")
def luu_tkb_dang_hoc(du_lieu: LuuTkbVao, ma_hoc_ky: str = MA_KY, nguoi_dung=Depends(lay_nguoi_dung_hien_tai)):
    """Bước B: lưu TKB kỳ ĐANG HỌC (lớp sinh viên tự chọn, không xếp) + các môn đó thành "môn đang học"."""
    try:
        return tkb.luu_tkb_dang_hoc(_mssv_cua(nguoi_dung), ma_hoc_ky, [l.model_dump() for l in du_lieu.lop])
    except tkb.LoiTkb as loi:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(loi))


@router.delete("/da-luu/{ma_hoc_ky}", status_code=status.HTTP_204_NO_CONTENT)
def xoa_tkb(ma_hoc_ky: str = MA_KY, nguoi_dung=Depends(lay_nguoi_dung_hien_tai)):
    try:
        tkb.xoa_tkb(_mssv_cua(nguoi_dung), ma_hoc_ky)
    except tkb.KhongTimThay as loi:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(loi))
    return Response(status_code=status.HTTP_204_NO_CONTENT)

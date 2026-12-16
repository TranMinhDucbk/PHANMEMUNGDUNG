"""API quản trị. MỌI API ở đây đều cần vai trò admin (Depends(yeu_cau_admin))."""
from fastapi import APIRouter, Depends, HTTPException, status

from backend.core.phan_quyen import yeu_cau_admin
from backend.schemas.quan_tri import DoiTrangThaiVao, TaiKhoanQuanTriRa, TaoTaiKhoanVao
from backend.services import ml_service, quan_tri_service

# dependencies=[...] ở cấp router: áp cho mọi API bên dưới, không sợ quên ở API nào
router = APIRouter(prefix="/api/admin", tags=["Quản trị"], dependencies=[Depends(yeu_cau_admin)])


@router.get("/tai-khoan", response_model=list[TaiKhoanQuanTriRa])
def danh_sach_tai_khoan(tim: str | None = None):
    """Danh sách tài khoản. ?tim=... lọc theo tên đăng nhập / mssv / email."""
    return quan_tri_service.danh_sach_tai_khoan(tim)


@router.post("/tai-khoan", response_model=TaiKhoanQuanTriRa, status_code=status.HTTP_201_CREATED)
def tao_tai_khoan(du_lieu: TaoTaiKhoanVao):
    """Tạo tài khoản sinh viên hoặc admin (không cần mã email). Sinh viên: CTĐT tự chọn theo khóa."""
    try:
        return quan_tri_service.tao_tai_khoan(du_lieu)
    except quan_tri_service.TrungTaiKhoan as loi:
        raise HTTPException(status.HTTP_409_CONFLICT, str(loi))


@router.patch("/tai-khoan/{ma_tai_khoan}", response_model=TaiKhoanQuanTriRa)
def doi_trang_thai(ma_tai_khoan: int, du_lieu: DoiTrangThaiVao, admin=Depends(yeu_cau_admin)):
    """Khóa (dang_hoat_dong = false) hoặc mở khóa (true) một tài khoản sinh viên."""
    try:
        return quan_tri_service.doi_trang_thai(admin, ma_tai_khoan, du_lieu.dang_hoat_dong)
    except quan_tri_service.KhongTimThay as loi:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(loi))
    except quan_tri_service.KhongDuocPhep as loi:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(loi))


@router.get("/thong-ke")
def thong_ke():
    """Số liệu tổng hợp, không kèm tên. Nhóm dưới ngưỡng ẩn danh thì không hiện."""
    return quan_tri_service.thong_ke()


@router.get("/ml")
def thong_tin_ml():
    """Chặng 6 bước 6d: các mô hình đã train (chỉ số MAE / silhouette…), dữ liệu huấn luyện, trạng thái train lại."""
    return ml_service.thong_tin()


@router.post("/ml/train-lai", status_code=status.HTTP_202_ACCEPTED)
def train_lai():
    """Train lại K-Means + hồi quy trên dữ liệu đang có (chạy nền; xem tiến độ ở GET /api/admin/ml)."""
    try:
        return ml_service.train_lai()
    except ml_service.DangChay as loi:
        raise HTTPException(status.HTTP_409_CONFLICT, str(loi))

"""API đăng ký, đăng nhập, xem 'tôi là ai'."""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from backend.core.phan_quyen import lay_nguoi_dung_hien_tai
from backend.schemas.auth import DangKyVao, TaiKhoanRa, TokenRa
from backend.services import auth_service

router = APIRouter(prefix="/api/auth", tags=["Đăng nhập"])


@router.post("/dang-ky", response_model=TaiKhoanRa, status_code=status.HTTP_201_CREATED)
def dang_ky(du_lieu: DangKyVao):
    """Sinh viên tự đăng ký. Luôn tạo vai trò user (admin tạo bằng script)."""
    try:
        return auth_service.dang_ky(du_lieu)
    except auth_service.LoiDangKy as loi:
        raise HTTPException(status.HTTP_409_CONFLICT, str(loi))


@router.post("/dang-nhap", response_model=TokenRa)
def dang_nhap(form: OAuth2PasswordRequestForm = Depends()):
    """Gửi dạng form: username + password (chuẩn OAuth2). Trả về token."""
    try:
        token = auth_service.dang_nhap(form.username, form.password)
    except auth_service.LoiDangNhap as loi:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, str(loi),
                            headers={"WWW-Authenticate": "Bearer"})
    except auth_service.TaiKhoanBiKhoa as loi:
        raise HTTPException(status.HTTP_403_FORBIDDEN, str(loi))
    return {"access_token": token, "token_type": "bearer"}


@router.get("/toi", response_model=TaiKhoanRa)
def toi_la_ai(nguoi_dung=Depends(lay_nguoi_dung_hien_tai)):
    """Cần token. Trả về tài khoản đang đăng nhập."""
    return nguoi_dung

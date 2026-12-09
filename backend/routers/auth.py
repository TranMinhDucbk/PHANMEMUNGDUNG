"""API đăng ký, đăng nhập, xem 'tôi là ai'."""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from backend.core.phan_quyen import lay_nguoi_dung_hien_tai
from backend.schemas.auth import DangKyVao, DatLaiMatKhauVao, GuiMaVao, TaiKhoanRa, TokenRa
from backend.services import auth_service, xac_thuc_service

router = APIRouter(prefix="/api/auth", tags=["Đăng nhập"])


@router.post("/dang-ky", response_model=TaiKhoanRa, status_code=status.HTTP_201_CREATED)
def dang_ky(du_lieu: DangKyVao):
    """Sinh viên tự đăng ký: gọi /gui-ma trước để nhận mã, rồi gửi kèm email + mã.
    Luôn tạo vai trò user (admin tạo bằng script)."""
    try:
        return auth_service.dang_ky(du_lieu)
    except auth_service.LoiDangKy as loi:
        raise HTTPException(status.HTTP_409_CONFLICT, str(loi))
    except xac_thuc_service.MaKhongHopLe as loi:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(loi))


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


@router.post("/gui-ma")
def gui_ma(du_lieu: GuiMaVao):
    """Gửi mã 6 số tới email (đăng ký hoặc quên mật khẩu). Không cần đăng nhập."""
    try:
        return xac_thuc_service.gui_ma(du_lieu.email, du_lieu.muc_dich)
    except xac_thuc_service.EmailKhongHopLe as loi:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(loi))
    except xac_thuc_service.EmailDaCoTaiKhoan as loi:
        raise HTTPException(status.HTTP_409_CONFLICT, str(loi))
    except xac_thuc_service.GuiQuaNhanh as loi:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, str(loi))
    except xac_thuc_service.GuiMailThatBai as loi:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(loi))


@router.post("/dat-lai-mat-khau")
def dat_lai_mat_khau(du_lieu: DatLaiMatKhauVao):
    """Quên mật khẩu: gửi mã (muc_dich = quen_mat_khau) ở /gui-ma trước, rồi gọi API này."""
    try:
        return xac_thuc_service.dat_lai_mat_khau(du_lieu.email, du_lieu.ma, du_lieu.mat_khau_moi)
    except xac_thuc_service.MaKhongHopLe as loi:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(loi))

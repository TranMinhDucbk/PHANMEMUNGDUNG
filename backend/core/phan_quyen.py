"""Dependency của FastAPI: đọc token trong header, trả về người dùng hiện tại.
Gắn vào API nào thì API đó bắt buộc đăng nhập."""
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

from backend.core.database import get_connection
from backend.core.security import doc_token
from backend.repositories import tai_khoan_repo

# Lấy token từ header "Authorization: Bearer <token>".
# tokenUrl: địa chỉ đăng nhập, để nút Authorize trên /docs biết gửi mật khẩu tới đâu.
oauth2 = OAuth2PasswordBearer(tokenUrl="/api/auth/dang-nhap")


def lay_nguoi_dung_hien_tai(token: str = Depends(oauth2)):
    """Không có token / token sai / hết hạn → 401. Tài khoản bị khóa → 403."""
    try:
        noi_dung = doc_token(token)
    except ValueError as loi:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, str(loi),
                            headers={"WWW-Authenticate": "Bearer"})

    # Tra lại database: tài khoản bị khóa/xóa sau khi cấp token thì chặn ngay
    with get_connection() as conn:
        tk = tai_khoan_repo.tim_theo_ma(conn, noi_dung["ma_tai_khoan"])
    if tk is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Tài khoản không còn tồn tại")
    if not tk["dang_hoat_dong"]:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Tài khoản đã bị khóa")

    tk.pop("mat_khau_hash")   # không mang chuỗi băm đi xa hơn
    return tk


def yeu_cau_admin(nguoi_dung=Depends(lay_nguoi_dung_hien_tai)):
    """Đã đăng nhập nhưng không phải admin → 403."""
    if nguoi_dung["vai_tro"] != "admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Chỉ admin được dùng chức năng này")
    return nguoi_dung


def kiem_tra_quyen_xem(nguoi_dung, mssv):
    """Chỉ chính sinh viên đó được xem điểm của mình. Admin cũng KHÔNG xem được
    (điểm là dữ liệu riêng tư; admin chỉ quản lý tài khoản và xem thống kê tổng hợp).
    Kiểm tra quyền TRƯỚC khi tra database, để không dò được mssv nào có thật."""
    if nguoi_dung["mssv"] is None or nguoi_dung["mssv"] != mssv:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Bạn chỉ được xem điểm của chính mình")

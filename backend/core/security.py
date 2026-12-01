"""Bảo mật: băm mật khẩu (bcrypt) và tạo/đọc token đăng nhập (JWT).
Không biết gì về database. Chỉ xử lý chuỗi."""
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from backend.core import config

MAT_KHAU_TOI_DA_BYTE = 72  # giới hạn của thuật toán bcrypt


# ---------- Mật khẩu ----------
def bam_mat_khau(mat_khau: str) -> str:
    """'matkhau123' → '$2b$12$...' (mỗi lần băm ra chuỗi khác nhau nhờ salt)."""
    du_lieu = mat_khau.encode("utf-8")
    if len(du_lieu) > MAT_KHAU_TOI_DA_BYTE:
        raise ValueError(f"Mật khẩu dài quá {MAT_KHAU_TOI_DA_BYTE} byte")
    return bcrypt.hashpw(du_lieu, bcrypt.gensalt()).decode("utf-8")


def kiem_tra_mat_khau(mat_khau: str, chuoi_bam: str) -> bool:
    """Băm mật khẩu vừa gõ theo cùng salt rồi so với chuỗi đã lưu."""
    du_lieu = mat_khau.encode("utf-8")
    if len(du_lieu) > MAT_KHAU_TOI_DA_BYTE:
        return False
    return bcrypt.checkpw(du_lieu, chuoi_bam.encode("utf-8"))


# ---------- Token ----------
def tao_token(ma_tai_khoan: int, vai_tro: str, mssv: str | None) -> str:
    """Tạo 'vé' có chữ ký, hết hạn sau TOKEN_HET_HAN_PHUT phút."""
    bay_gio = datetime.now(timezone.utc)
    noi_dung = {
        "sub": str(ma_tai_khoan),  # ai (JWT quy định sub là chuỗi)
        "vai_tro": vai_tro,
        "mssv": mssv,
        "iat": bay_gio,            # cấp lúc
        "exp": bay_gio + timedelta(minutes=config.TOKEN_HET_HAN_PHUT),  # hết hạn lúc
    }
    return jwt.encode(noi_dung, config.SECRET_KEY, algorithm=config.JWT_THUAT_TOAN)


def doc_token(token: str) -> dict:
    """Kiểm tra chữ ký + hạn dùng. Sai thì báo ValueError."""
    try:
        noi_dung = jwt.decode(token, config.SECRET_KEY, algorithms=[config.JWT_THUAT_TOAN])
    except jwt.ExpiredSignatureError:
        raise ValueError("Token đã hết hạn, hãy đăng nhập lại")
    except jwt.InvalidTokenError:
        raise ValueError("Token không hợp lệ")
    return {
        "ma_tai_khoan": int(noi_dung["sub"]),
        "vai_tro": noi_dung["vai_tro"],
        "mssv": noi_dung.get("mssv"),
    }


# Chạy thử: python -m backend.core.security
if __name__ == "__main__":
    h = bam_mat_khau("matkhau123")
    print("Chuỗi băm      :", h)
    print("Đúng mật khẩu  :", kiem_tra_mat_khau("matkhau123", h))
    print("Sai mật khẩu   :", kiem_tra_mat_khau("matkhau124", h))
    t = tao_token(1, "user", "TEST01")
    print("Token          :", t)
    print("Đọc token      :", doc_token(t))

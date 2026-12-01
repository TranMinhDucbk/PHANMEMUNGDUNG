"""Unit test cho backend/core/security.py. Không cần database.
Chạy: python -m pytest tests -v"""
from datetime import datetime, timedelta, timezone

import jwt
import pytest

from backend.core import config
from backend.core.security import bam_mat_khau, kiem_tra_mat_khau, tao_token, doc_token


# ---------- Mật khẩu ----------
def test_chuoi_bam_khac_mat_khau_goc():
    h = bam_mat_khau("matkhau123")
    assert h != "matkhau123" and h.startswith("$2b$")


def test_cung_mat_khau_bam_hai_lan_ra_khac_nhau():
    # nhờ salt ngẫu nhiên: hai người cùng mật khẩu vẫn có chuỗi băm khác nhau
    assert bam_mat_khau("abc12345") != bam_mat_khau("abc12345")


def test_kiem_tra_dung_sai():
    h = bam_mat_khau("matkhau123")
    assert kiem_tra_mat_khau("matkhau123", h) is True
    assert kiem_tra_mat_khau("matkhau124", h) is False
    assert kiem_tra_mat_khau("", h) is False


def test_mat_khau_tieng_viet():
    h = bam_mat_khau("Mậtkhẩu@2024")
    assert kiem_tra_mat_khau("Mậtkhẩu@2024", h)


def test_mat_khau_qua_dai_bao_loi():
    with pytest.raises(ValueError):
        bam_mat_khau("a" * 73)


# ---------- Token ----------
def test_tao_roi_doc_token():
    t = tao_token(5, "user", "TEST01")
    assert doc_token(t) == {"ma_tai_khoan": 5, "vai_tro": "user", "mssv": "TEST01"}


def test_token_admin_khong_co_mssv():
    assert doc_token(tao_token(1, "admin", None))["mssv"] is None


def test_token_bi_sua_bao_loi():
    """Kẻ gian tự sửa vai_tro user → admin nhưng giữ chữ ký cũ: phải bị loại."""
    import base64, json
    t = tao_token(5, "user", "TEST01")
    dau, than, chu_ky = t.split(".")
    noi_dung = json.loads(base64.urlsafe_b64decode(than + "=" * (-len(than) % 4)))
    noi_dung["vai_tro"] = "admin"
    than_gia = base64.urlsafe_b64encode(json.dumps(noi_dung).encode()).decode().rstrip("=")
    with pytest.raises(ValueError, match="không hợp lệ"):
        doc_token(f"{dau}.{than_gia}.{chu_ky}")


def test_token_ky_bang_key_khac_bao_loi():
    gia = jwt.encode({"sub": "1", "vai_tro": "admin", "mssv": None,
                      "exp": datetime.now(timezone.utc) + timedelta(minutes=5)},
                     "key_cua_ke_gian_" * 4, algorithm="HS256")
    with pytest.raises(ValueError, match="không hợp lệ"):
        doc_token(gia)


def test_token_het_han_bao_loi():
    qua_han = jwt.encode({"sub": "1", "vai_tro": "user", "mssv": "TEST01",
                          "exp": datetime.now(timezone.utc) - timedelta(seconds=1)},
                         config.SECRET_KEY, algorithm=config.JWT_THUAT_TOAN)
    with pytest.raises(ValueError, match="hết hạn"):
        doc_token(qua_han)


def test_chuoi_rac_bao_loi():
    with pytest.raises(ValueError):
        doc_token("day.khong.phai.token")

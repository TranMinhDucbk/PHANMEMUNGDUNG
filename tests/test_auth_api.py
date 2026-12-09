"""Test API đăng nhập + phân quyền, KHÔNG cần database.
Thay repository thật bằng "database giả" trong bộ nhớ (monkeypatch),
nên test chạy được trên mọi máy và không để lại dữ liệu.
Chạy: python -m pytest tests -v"""
from contextlib import nullcontext

import pytest
from fastapi.testclient import TestClient

from backend.core import phan_quyen
from backend.core.security import bam_mat_khau
from backend.main import app
from backend.repositories import sinh_vien_repo, tai_khoan_repo
from backend.routers import gpa as gpa_router
from backend.services import auth_service, xac_thuc_service
from tests.test_gpa_engine import THANG_DIEM, TEST01


class DatabaseGia:
    """Giả lập bảng sinh_vien, tai_khoan bằng dict."""

    def __init__(self):
        self.sinh_vien = {"TEST01": {"mssv": "TEST01"}}
        self.tai_khoan = {}
        self.ma_tiep = 1

    def them(self, ten, mat_khau, vai_tro, mssv, hoat_dong=True):
        ma = self.ma_tiep
        self.ma_tiep += 1
        self.tai_khoan[ma] = {"ma_tai_khoan": ma, "ten_dang_nhap": ten,
                              "mat_khau_hash": bam_mat_khau(mat_khau), "vai_tro": vai_tro,
                              "mssv": mssv, "dang_hoat_dong": hoat_dong}
        return ma

    def tim(self, **dieu_kien):
        for tk in self.tai_khoan.values():
            if all(tk.get(k) == v for k, v in dieu_kien.items()):
                return dict(tk)
        return None


@pytest.fixture
def db(monkeypatch):
    d = DatabaseGia()
    # Không mở kết nối thật
    for module in (auth_service, phan_quyen, gpa_router):
        monkeypatch.setattr(module, "get_connection", lambda: nullcontext())
    # Repository tài khoản / sinh viên
    monkeypatch.setattr(tai_khoan_repo, "tim_theo_ten_dang_nhap", lambda c, t: d.tim(ten_dang_nhap=t))
    monkeypatch.setattr(tai_khoan_repo, "tim_theo_mssv", lambda c, m: d.tim(mssv=m))
    monkeypatch.setattr(tai_khoan_repo, "tim_theo_ma", lambda c, ma: d.tim(ma_tai_khoan=ma))
    monkeypatch.setattr(tai_khoan_repo, "tim_theo_email", lambda c, e: d.tim(email=e))
    monkeypatch.setattr(tai_khoan_repo, "tao_tai_khoan",
                        lambda c, t, h, v, m=None, e=None: _tao(d, t, h, v, m, e))
    # Mã email: ở file này chỉ cần "123456" là đúng (test mã thật nằm ở test_xac_thuc_api.py)
    monkeypatch.setattr(xac_thuc_service, "kiem_tra_ma", _kiem_tra_ma_gia)
    monkeypatch.setattr(sinh_vien_repo, "lay_sinh_vien", lambda c, m: d.sinh_vien.get(m))
    monkeypatch.setattr(sinh_vien_repo, "tao_sinh_vien",
                        lambda c, m, ho_dem, ten, ma_ctdt, khoa: d.sinh_vien.__setitem__(
                            m, {"mssv": m, "ma_ctdt": ma_ctdt, "khoa": khoa}))
    monkeypatch.setattr(sinh_vien_repo, "ctdt_ton_tai", lambda c, ma: ma == "ET1")
    monkeypatch.setattr(sinh_vien_repo, "chon_ctdt_theo_khoa",
                        lambda c, ma, khoa: ("ET1-K70" if khoa >= 70 else "ET1") if ma == "ET1" else None)
    # Repository điểm: chỉ TEST01 có dữ liệu
    monkeypatch.setattr(gpa_router, "lay_thang_diem",
                        lambda c, m: THANG_DIEM if m in d.sinh_vien else [])
    monkeypatch.setattr(gpa_router, "lay_ket_qua", lambda c, m: TEST01 if m == "TEST01" else [])
    return d


def _tao(d, ten, chuoi_bam, vai_tro, mssv, email=None):
    ma = d.ma_tiep
    d.ma_tiep += 1
    d.tai_khoan[ma] = {"ma_tai_khoan": ma, "ten_dang_nhap": ten, "mat_khau_hash": chuoi_bam,
                       "vai_tro": vai_tro, "mssv": mssv, "dang_hoat_dong": True, "email": email}
    return ma


def _kiem_tra_ma_gia(conn, email, muc_dich, ma):
    if ma != "123456":
        raise xac_thuc_service.MaKhongHopLe("Mã không đúng")


client = TestClient(app)
DANG_KY = {"email": "minh.nn@sis.hust.edu.vn", "ma": "123456", "mssv": "20241425", "ho_dem": "Nguyễn Nhật", "ten": "Minh", "khoa": 69,
           "ten_dang_nhap": "minhnn", "mat_khau": "matkhau123"}


def dang_nhap(ten, mat_khau):
    return client.post("/api/auth/dang-nhap", data={"username": ten, "password": mat_khau})


def header(ten, mat_khau):
    return {"Authorization": "Bearer " + dang_nhap(ten, mat_khau).json()["access_token"]}


# ---------- Đăng ký ----------
def test_dang_ky_thanh_cong(db):
    r = client.post("/api/auth/dang-ky", json=DANG_KY)
    assert r.status_code == 201
    assert r.json()["vai_tro"] == "user"
    assert "mat_khau_hash" not in r.json()            # không lộ chuỗi băm
    assert "20241425" in db.sinh_vien                 # đã tạo hồ sơ sinh viên


def test_dang_ky_khong_tu_lam_admin_duoc(db):
    r = client.post("/api/auth/dang-ky", json={**DANG_KY, "vai_tro": "admin"})
    assert r.json()["vai_tro"] == "user"               # trường lạ bị bỏ qua


def test_mat_khau_luu_dang_bam(db):
    client.post("/api/auth/dang-ky", json=DANG_KY)
    assert db.tim(ten_dang_nhap="minhnn")["mat_khau_hash"].startswith("$2b$")


@pytest.mark.parametrize("sua, ma_loi", [
    ({"mssv": "20240001", "email": "x1@sis.hust.edu.vn"}, 409),    # trùng tên đăng nhập
    ({"ten_dang_nhap": "khac", "email": "x2@sis.hust.edu.vn"}, 409), # trùng mssv
    ({"mssv": "20240001", "ten_dang_nhap": "khac"}, 409),          # trùng email
])
def test_dang_ky_trung(db, sua, ma_loi):
    client.post("/api/auth/dang-ky", json=DANG_KY)
    assert client.post("/api/auth/dang-ky", json={**DANG_KY, **sua}).status_code == ma_loi


@pytest.mark.parametrize("sua", [
    {"mat_khau": "123"}, {"ten_dang_nhap": "a b"}, {"khoa": 200}, {"mssv": "!!"},
    {"ma": "12345"}, {"ma": "abcdef"}, {"email": "khong-phai-email"},
])
def test_dang_ky_du_lieu_sai_422(db, sua):
    assert client.post("/api/auth/dang-ky", json={**DANG_KY, **sua}).status_code == 422


def test_dang_ky_thieu_ma_422(db):
    du_lieu = dict(DANG_KY)
    du_lieu.pop("ma")
    assert client.post("/api/auth/dang-ky", json=du_lieu).status_code == 422


def test_dang_ky_sai_ma_400_khong_tao_gi(db):
    r = client.post("/api/auth/dang-ky", json={**DANG_KY, "ma": "000000"})
    assert r.status_code == 400
    assert db.tai_khoan == {} and "20241425" not in db.sinh_vien


def test_dang_ky_luu_email(db):
    r = client.post("/api/auth/dang-ky", json={**DANG_KY, "email": " Minh.NN@SIS.hust.edu.vn "})
    assert r.json()["email"] == "minh.nn@sis.hust.edu.vn"


@pytest.mark.parametrize("khoa, ma_ctdt", [(69, "ET1"), (66, "ET1"), (70, "ET1-K70"), (71, "ET1-K70")])
def test_dang_ky_tu_chon_ctdt_theo_khoa(db, khoa, ma_ctdt):
    """Ngành ET1: K69 trở về trước dùng CTĐT 'ET1', K70 trở đi 'ET1-K70' (trình duyệt vẫn gửi ma_ctdt = ET1)."""
    assert client.post("/api/auth/dang-ky", json={**DANG_KY, "khoa": khoa}).status_code == 201
    assert db.sinh_vien["20241425"]["ma_ctdt"] == ma_ctdt


def test_dang_ky_ctdt_khong_ton_tai(db):
    assert client.post("/api/auth/dang-ky", json={**DANG_KY, "ma_ctdt": "XX"}).status_code == 409


# ---------- Đăng nhập ----------
def test_dang_nhap_dung(db):
    db.them("test01", "matkhau123", "user", "TEST01")
    r = dang_nhap("test01", "matkhau123")
    assert r.status_code == 200 and r.json()["token_type"] == "bearer"


def test_sai_mat_khau_va_sai_ten_cung_thong_bao(db):
    db.them("test01", "matkhau123", "user", "TEST01")
    sai_mk, sai_ten = dang_nhap("test01", "saimatkhau"), dang_nhap("khongco", "saimatkhau")
    assert sai_mk.status_code == sai_ten.status_code == 401
    assert sai_mk.json() == sai_ten.json()


def test_tai_khoan_bi_khoa(db):
    db.them("bikhoa", "matkhau123", "user", "TEST01", hoat_dong=False)
    assert dang_nhap("bikhoa", "matkhau123").status_code == 403


def test_khoa_sau_khi_da_co_token(db):
    ma = db.them("test01", "matkhau123", "user", "TEST01")
    h = header("test01", "matkhau123")
    db.tai_khoan[ma]["dang_hoat_dong"] = False        # admin khóa sau khi đã cấp token
    assert client.get("/api/auth/toi", headers=h).status_code == 403


# ---------- /toi ----------
def test_toi_can_token(db):
    assert client.get("/api/auth/toi").status_code == 401
    assert client.get("/api/auth/toi", headers={"Authorization": "Bearer rac"}).status_code == 401


def test_toi_tra_dung_nguoi(db):
    db.them("test01", "matkhau123", "user", "TEST01")
    r = client.get("/api/auth/toi", headers=header("test01", "matkhau123"))
    assert r.json()["mssv"] == "TEST01" and "mat_khau_hash" not in r.json()


# ---------- Phân quyền xem điểm ----------
@pytest.mark.parametrize("ai, url, ma", [
    (None, "/api/cpa/TEST01", 401),
    ("user", "/api/cpa/TEST01", 200),
    ("user", "/api/gpa/TEST01", 200),
    ("user", "/api/cpa/20241425", 403),
    ("user", "/api/cpa/ABC", 403),            # không lộ mssv có tồn tại hay không
    ("admin", "/api/cpa/TEST01", 403),        # admin không xem điểm từng sinh viên
    ("admin", "/api/gpa/TEST01", 403),
    ("admin", "/api/cpa/ABC", 403),
])
def test_phan_quyen_xem_diem(db, ai, url, ma):
    db.them("test01", "matkhau123", "user", "TEST01")
    db.them("admin", "admin12345", "admin", None)
    h = {} if ai is None else header(*{"user": ("test01", "matkhau123"),
                                         "admin": ("admin", "admin12345")}[ai])
    assert client.get(url, headers=h).status_code == ma


def test_user_xem_cpa_dung_so(db):
    db.them("test01", "matkhau123", "user", "TEST01")
    r = client.get("/api/cpa/TEST01", headers=header("test01", "matkhau123"))
    assert r.json() == {"mssv": "TEST01", "cpa": 3.1, "tc_tich_luy": 10}

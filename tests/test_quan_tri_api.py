"""Test API quản trị, KHÔNG cần database (repository thay bằng hàm giả).
Chạy: python -m pytest tests -v"""
from contextlib import nullcontext
from datetime import datetime, timezone

import pytest

from backend.repositories import quan_tri_repo
from backend.services import quan_tri_service
from tests.test_auth_api import client, db, header  # noqa: F401  (db là fixture)


@pytest.fixture
def qt(db, monkeypatch):
    """Tài khoản giả: test01 (user), svkhac (user), admin, admin2."""
    db.them("test01", "matkhau123", "user", "TEST01")
    db.them("svkhac", "matkhau123", "user", "20240001")
    db.them("admin", "admin12345", "admin", None)
    db.them("admin2", "admin12345", "admin", None)
    for tk in db.tai_khoan.values():
        tk["ngay_tao"] = datetime(2026, 12, 1, tzinfo=timezone.utc)
        tk.setdefault("email", None)

    monkeypatch.setattr(quan_tri_service, "get_connection", lambda: nullcontext())
    an_hash = lambda tk: {k: v for k, v in tk.items() if k != "mat_khau_hash"}
    monkeypatch.setattr(quan_tri_repo, "lay_danh_sach_tai_khoan", lambda c, tim=None: [
        an_hash(tk) for tk in db.tai_khoan.values()
        if not tim or tim.lower() in f"{tk['ten_dang_nhap']} {tk['mssv']} {tk.get('email')}".lower()])
    monkeypatch.setattr(quan_tri_repo, "lay_tai_khoan",
                        lambda c, ma: an_hash(db.tai_khoan[ma]) if ma in db.tai_khoan else None)

    def dat(c, ma, gia_tri):
        db.tai_khoan[ma]["dang_hoat_dong"] = gia_tri
        return 1
    monkeypatch.setattr(quan_tri_repo, "dat_trang_thai", dat)

    so_lieu = {"cpa_dem": 3}
    monkeypatch.setattr(quan_tri_repo, "dem_tai_khoan", lambda c: {"sinh_vien": 2})
    monkeypatch.setattr(quan_tri_repo, "dem_nhap_diem", lambda c: {"so_sinh_vien": 1, "so_luot_diem": 5})
    monkeypatch.setattr(quan_tri_repo, "thong_ke_mon", lambda c, nguong: [])
    monkeypatch.setattr(quan_tri_repo, "phan_bo_cpa", lambda c: [
        {"muc": "Giỏi", "tu_cpa": 3.2, "so_sinh_vien": so_lieu["cpa_dem"]},
        {"muc": "Khá", "tu_cpa": 2.5, "so_sinh_vien": 0}])
    return so_lieu


ADMIN = lambda: header("admin", "admin12345")
USER = lambda: header("test01", "matkhau123")


@pytest.mark.parametrize("phuong_thuc, url", [
    ("get", "/api/admin/tai-khoan"),
    ("get", "/api/admin/thong-ke"),
    ("patch", "/api/admin/tai-khoan/2"),
])
def test_chi_admin_duoc_vao(qt, phuong_thuc, url):
    goi = getattr(client, phuong_thuc)
    kw = {"json": {"dang_hoat_dong": False}} if phuong_thuc == "patch" else {}
    assert goi(url, **kw).status_code == 401                      # chưa đăng nhập
    assert goi(url, headers=USER(), **kw).status_code == 403      # sinh viên
    assert goi(url, headers=ADMIN(), **kw).status_code in (200,)  # admin


def test_danh_sach_khong_lo_mat_khau(qt):
    r = client.get("/api/admin/tai-khoan", headers=ADMIN())
    assert len(r.json()) == 4
    assert all("mat_khau_hash" not in tk for tk in r.json())


def test_tim_kiem(qt):
    r = client.get("/api/admin/tai-khoan", params={"tim": "svkhac"}, headers=ADMIN())
    assert [tk["ten_dang_nhap"] for tk in r.json()] == ["svkhac"]


def test_khoa_roi_mo_sinh_vien(qt, db):
    h = USER()                                                     # test01 đăng nhập trước
    r = client.patch("/api/admin/tai-khoan/1", json={"dang_hoat_dong": False}, headers=ADMIN())
    assert r.status_code == 200 and r.json()["dang_hoat_dong"] is False
    assert client.get("/api/auth/toi", headers=h).status_code == 403          # bị chặn ngay
    client.patch("/api/admin/tai-khoan/1", json={"dang_hoat_dong": True}, headers=ADMIN())
    assert client.get("/api/auth/toi", headers=h).status_code == 200


def test_khong_tu_khoa_minh(qt):
    r = client.patch("/api/admin/tai-khoan/3", json={"dang_hoat_dong": False}, headers=ADMIN())
    assert r.status_code == 400


def test_khong_khoa_admin_khac(qt):
    r = client.patch("/api/admin/tai-khoan/4", json={"dang_hoat_dong": False}, headers=ADMIN())
    assert r.status_code == 400


def test_khoa_tai_khoan_khong_co(qt):
    assert client.patch("/api/admin/tai-khoan/99", json={"dang_hoat_dong": False},
                        headers=ADMIN()).status_code == 404


def test_thieu_truong_422(qt):
    assert client.patch("/api/admin/tai-khoan/1", json={}, headers=ADMIN()).status_code == 422


def test_thong_ke_it_nguoi_thi_an_phan_bo(qt):
    qt["cpa_dem"] = 3                                              # 3 < ngưỡng 5
    r = client.get("/api/admin/thong-ke", headers=ADMIN()).json()
    assert r["phan_bo_cpa"] is None and r["so_sinh_vien_co_cpa"] == 3


def test_thong_ke_du_nguoi_thi_hien(qt):
    qt["cpa_dem"] = 7
    r = client.get("/api/admin/thong-ke", headers=ADMIN()).json()
    assert r["phan_bo_cpa"][0] == {"muc": "Giỏi", "tu_cpa": 3.2, "so_sinh_vien": 7}
    assert r["nguong_an_danh"] == 5

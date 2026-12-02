"""Test API đánh giá ứng dụng, KHÔNG cần database.
Chạy: python -m pytest tests -v"""
from contextlib import nullcontext
from datetime import datetime, timezone

import pytest

from backend.repositories import nhan_xet_repo
from backend.services import nhan_xet_service
from tests.test_auth_api import client, db, header  # noqa: F401  (db là fixture)


@pytest.fixture
def nx(db, monkeypatch):
    """Bảng nhan_xet giả: {ma_nhan_xet: dict}. Tài khoản: test01, svkhac (user), admin."""
    db.them("test01", "matkhau123", "user", "TEST01")       # ma 1
    db.them("svkhac", "matkhau123", "user", "20240001")     # ma 2
    db.them("admin", "admin12345", "admin", None)           # ma 3
    bang = {}
    bay_gio = lambda: datetime.now(timezone.utc)
    ten = lambda ma_tk: db.tai_khoan[ma_tk]["ten_dang_nhap"]

    def ra(n):
        return {k: v for k, v in n.items() if k not in ("ma_tai_khoan", "ma_admin_phan_hoi")}

    monkeypatch.setattr(nhan_xet_service, "get_connection", lambda: nullcontext())
    monkeypatch.setattr(nhan_xet_repo, "lay_danh_sach", lambda c, ca_bi_an: [
        ra(n) for n in sorted(bang.values(), key=lambda n: n["ngay_tao"], reverse=True)
        if ca_bi_an or n["dang_hien"]])

    def tong(c):
        hien = [n["so_sao"] for n in bang.values() if n["dang_hien"]]
        return {"so_luong": len(hien), "sao_tb": round(sum(hien) / len(hien), 2) if hien else None,
                "theo_sao": {str(i): hien.count(i) for i in range(1, 6)}}
    monkeypatch.setattr(nhan_xet_repo, "tong_hop", tong)

    def cua(c, ma_tk):
        for n in bang.values():
            if n["ma_tai_khoan"] == ma_tk:
                return ra(n)
        return None
    monkeypatch.setattr(nhan_xet_repo, "lay_cua_tai_khoan", cua)

    def luu(c, ma_tk, so_sao, noi_dung):
        for n in bang.values():
            if n["ma_tai_khoan"] == ma_tk:
                n.update(so_sao=so_sao, noi_dung=noi_dung, ngay_sua=bay_gio())
                return
        ma = len(bang) + 1
        bang[ma] = {"ma_nhan_xet": ma, "ma_tai_khoan": ma_tk, "ten_dang_nhap": ten(ma_tk),
                    "so_sao": so_sao, "noi_dung": noi_dung, "ngay_tao": bay_gio(), "ngay_sua": None,
                    "dang_hien": True, "phan_hoi_admin": None, "ma_admin_phan_hoi": None,
                    "ngay_phan_hoi": None}
    monkeypatch.setattr(nhan_xet_repo, "luu_cua_tai_khoan", luu)

    def xoa(c, ma_tk):
        for ma, n in list(bang.items()):
            if n["ma_tai_khoan"] == ma_tk:
                del bang[ma]
                return 1
        return 0
    monkeypatch.setattr(nhan_xet_repo, "xoa_cua_tai_khoan", xoa)

    def phan_hoi(c, ma, noi_dung, ma_admin):
        if ma not in bang:
            return 0
        bang[ma].update(phan_hoi_admin=noi_dung, ma_admin_phan_hoi=ma_admin if noi_dung else None,
                        ngay_phan_hoi=bay_gio() if noi_dung else None)
        return 1
    monkeypatch.setattr(nhan_xet_repo, "dat_phan_hoi", phan_hoi)

    def hien(c, ma, gia_tri):
        if ma not in bang:
            return 0
        bang[ma]["dang_hien"] = gia_tri
        return 1
    monkeypatch.setattr(nhan_xet_repo, "dat_hien", hien)
    monkeypatch.setattr(nhan_xet_repo, "lay_theo_ma", lambda c, ma: ra(bang[ma]) if ma in bang else None)
    return bang


SV = lambda: header("test01", "matkhau123")
SV2 = lambda: header("svkhac", "matkhau123")
AD = lambda: header("admin", "admin12345")


def viet(h, so_sao=5, noi_dung="Rất hữu ích"):
    return client.put("/api/nhan-xet/cua-toi", json={"so_sao": so_sao, "noi_dung": noi_dung}, headers=h)


# ---------- Sinh viên ----------
def test_can_dang_nhap(nx):
    assert client.get("/api/nhan-xet").status_code == 401
    assert client.put("/api/nhan-xet/cua-toi", json={"so_sao": 5, "noi_dung": "x"}).status_code == 401


def test_chua_co_danh_gia(nx):
    assert client.get("/api/nhan-xet/cua-toi", headers=SV()).json() is None


def test_viet_moi_roi_sua(nx):
    r1 = viet(SV(), 4, "Khá tốt")
    assert r1.status_code == 200 and r1.json()["la_moi"] is True
    r2 = viet(SV(), 5, "  Rất tốt  ")
    assert r2.json()["la_moi"] is False
    assert r2.json()["nhan_xet"]["noi_dung"] == "Rất tốt"           # đã bỏ dấu cách thừa
    assert r2.json()["nhan_xet"]["ngay_sua"] is not None
    assert len(nx) == 1                                             # vẫn chỉ 1 đánh giá


def test_cong_khai_chi_hien_ten_dang_nhap(nx):
    viet(SV())
    n = client.get("/api/nhan-xet", headers=SV2()).json()["nhan_xet"][0]
    assert n["ten_dang_nhap"] == "test01"
    assert not {"email", "mssv", "ma_tai_khoan"} & set(n)


def test_tong_hop_sao(nx):
    viet(SV(), 5); viet(SV2(), 3)
    th = client.get("/api/nhan-xet", headers=SV()).json()["tong_hop"]
    assert th == {"so_luong": 2, "sao_tb": 4.0, "theo_sao": {"1": 0, "2": 0, "3": 1, "4": 0, "5": 1}}


@pytest.mark.parametrize("du_lieu", [
    {"so_sao": 0, "noi_dung": "x"}, {"so_sao": 6, "noi_dung": "x"},
    {"so_sao": 5, "noi_dung": ""}, {"so_sao": 5, "noi_dung": "    "},
    {"so_sao": 5, "noi_dung": "a" * 1001}, {"so_sao": 5},
])
def test_du_lieu_sai_422(nx, du_lieu):
    assert client.put("/api/nhan-xet/cua-toi", json=du_lieu, headers=SV()).status_code == 422


def test_xoa_cua_minh(nx):
    viet(SV())
    assert client.delete("/api/nhan-xet/cua-toi", headers=SV()).status_code == 204
    assert client.delete("/api/nhan-xet/cua-toi", headers=SV()).status_code == 404


def test_khong_xoa_duoc_cua_nguoi_khac(nx):
    viet(SV())
    client.delete("/api/nhan-xet/cua-toi", headers=SV2())          # svkhac xóa "của mình"
    assert len(nx) == 1                                             # đánh giá của test01 còn nguyên


def test_admin_khong_viet_danh_gia(nx):
    assert viet(AD()).status_code == 403


# ---------- Admin ----------
def test_sinh_vien_khong_tra_loi_khong_an_duoc(nx):
    viet(SV())
    assert client.put("/api/nhan-xet/1/phan-hoi", json={"noi_dung": "x"}, headers=SV2()).status_code == 403
    assert client.patch("/api/nhan-xet/1", json={"dang_hien": False}, headers=SV2()).status_code == 403


def test_admin_tra_loi_va_go(nx):
    viet(SV())
    r = client.put("/api/nhan-xet/1/phan-hoi", json={"noi_dung": "Cảm ơn bạn!"}, headers=AD())
    assert r.json()["phan_hoi_admin"] == "Cảm ơn bạn!" and r.json()["ngay_phan_hoi"]
    hien_cho_sv = client.get("/api/nhan-xet", headers=SV2()).json()["nhan_xet"][0]
    assert hien_cho_sv["phan_hoi_admin"] == "Cảm ơn bạn!"           # trả lời công khai
    r2 = client.put("/api/nhan-xet/1/phan-hoi", json={"noi_dung": "  "}, headers=AD())
    assert r2.json()["phan_hoi_admin"] is None and r2.json()["ngay_phan_hoi"] is None


def test_admin_an_roi_hien(nx):
    viet(SV(), 1, "Spam spam")
    client.patch("/api/nhan-xet/1", json={"dang_hien": False}, headers=AD())
    assert client.get("/api/nhan-xet", headers=SV2()).json()["nhan_xet"] == []      # sinh viên không thấy
    assert client.get("/api/nhan-xet", headers=SV2()).json()["tong_hop"]["so_luong"] == 0
    tat_ca = client.get("/api/nhan-xet", headers=AD()).json()["nhan_xet"]
    assert len(tat_ca) == 1 and tat_ca[0]["dang_hien"] is False                     # admin vẫn thấy
    assert len(nx) == 1                                                              # không bị xóa
    client.patch("/api/nhan-xet/1", json={"dang_hien": True}, headers=AD())
    assert len(client.get("/api/nhan-xet", headers=SV2()).json()["nhan_xet"]) == 1


def test_bi_an_roi_sua_van_an(nx):
    viet(SV(), 1, "Spam")
    client.patch("/api/nhan-xet/1", json={"dang_hien": False}, headers=AD())
    viet(SV(), 5, "Sửa lại cho hiện")
    assert client.get("/api/nhan-xet/cua-toi", headers=SV()).json()["dang_hien"] is False


@pytest.mark.parametrize("phuong_thuc, url, body", [
    ("put", "/api/nhan-xet/99/phan-hoi", {"noi_dung": "x"}),
    ("patch", "/api/nhan-xet/99", {"dang_hien": False}),
])
def test_admin_ma_khong_co_404(nx, phuong_thuc, url, body):
    assert getattr(client, phuong_thuc)(url, json=body, headers=AD()).status_code == 404

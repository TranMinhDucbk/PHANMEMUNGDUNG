"""Test API What-if, KHÔNG cần database. Dùng lại bảng điểm giả của test_ket_qua_api
(TEST01: MI1111 A 4 TC, MI1141 B 4 TC (trước đó F), PH1111 D+ 2 TC → CPA 3.10).
Chạy: python -m pytest tests/test_what_if_api.py -v"""
from contextlib import nullcontext

import pytest

from backend.repositories import ctdt_repo, mo_hinh_repo
from backend.services import du_bao_service, what_if_service
from tests.test_auth_api import client, db, header  # noqa: F401  (fixture)
from tests.test_ket_qua_api import bang_diem, sv  # noqa: F401  (fixture)
from tests.test_what_if import XEP_LOAI


@pytest.fixture
def wi(bang_diem, monkeypatch):
    monkeypatch.setattr(what_if_service, "get_connection", lambda: nullcontext())
    monkeypatch.setattr(ctdt_repo, "lay_quy_che", lambda c, mssv: {
        "tong_tc": 126, "nguong_pct": 5.0, "bang_xep_loai": XEP_LOAI})
    monkeypatch.setattr(ctdt_repo, "lay_tien_quyet", lambda c, mssv: [])
    # Chặng 6 bước 6c: mặc định chưa train mô hình
    monkeypatch.setattr(du_bao_service, "kha_nang_dat", lambda c, mssv, cpa, ma_mo_dun=None: None)
    monkeypatch.setattr(mo_hinh_repo, "lay_do_kho", lambda c: {})
    return bang_diem


def get(tham_so, h=None):
    return client.get("/api/what-if", params=tham_so, headers=sv() if h is None else h)


# ---------- quyền ----------
def test_chua_dang_nhap_401(wi):
    assert client.get("/api/what-if", params={"cpa_muc_tieu": 3.2}).status_code == 401
    assert client.get("/api/what-if/muc-tieu").status_code == 401


def test_admin_403(wi):
    h = header("admin", "admin12345")
    assert get({"cpa_muc_tieu": 3.2}, h).status_code == 403
    assert client.get("/api/what-if/muc-tieu", headers=h).status_code == 403


# ---------- GET /api/what-if ----------
def test_phan_tich_gioi_mac_dinh_b_cong(wi):
    r = get({"cpa_muc_tieu": 3.2})
    assert r.status_code == 200
    d = r.json()
    assert d["diem_chu_toi_da"] == "B+" and d["tc_bi_f"] == 4 and d["bi_ha"] is False
    assert d["hoc_tiep"]["tb_can_dat"] == 3.21 and d["hoc_tiep"]["diem_chu_tuong_ung"] == "B+"
    ct = d["cai_thien"]
    assert ct["cpa_hien_tai"] == 3.1 and ct["kha_thi"] is True
    # Chỉ cần học lại PH1111 (D+ → C): (31 − 3 + 4) / 10 = 3.2
    assert [(m["ma_hp"], m["chu_can_dat"], m["ten_hp"]) for m in ct["cac_mon"]] == [("PH1111", "C", "Vật lý I")]
    assert ct["tc_hoc_lai"] == 2


def test_phan_tich_toi_da_a(wi):
    d = get({"cpa_muc_tieu": 3.6, "toi_da": "A"}).json()
    assert [(m["ma_hp"], m["chu_can_dat"]) for m in d["cai_thien"]["cac_mon"]] == [("PH1111", "A")]
    assert d["cai_thien"]["cpa_sau"] == 3.6


def test_phan_tich_da_dat(wi):
    d = get({"cpa_muc_tieu": 3.0}).json()
    assert d["cai_thien"]["da_dat"] is True and d["cai_thien"]["cac_mon"] == []


def test_phan_tich_khong_luu_vao_database(wi):
    truoc = dict(wi)
    get({"cpa_muc_tieu": 3.6, "toi_da": "A"})
    assert wi == truoc


def test_phan_tich_co_ke_hoach_ky_toi(wi):
    # CTĐT giả: môn chưa học bắt buộc có kỳ = ET2000 (2 TC). ET3000 tự chọn, PE1014 không tính CPA
    d = get({"cpa_muc_tieu": 3.2}).json()["ke_hoach_ky_toi"]
    assert d["co_ke_hoach"] and d["kha_thi"] and d["cpa_sau"] >= 3.2
    assert "ET2000" in {m["ma_hp"] for m in d["cac_mon"]}
    assert all(m["do_kho"] == "Vừa" for m in d["cac_mon"])


def test_phan_tich_gioi_han_tin_chi(wi):
    d = get({"cpa_muc_tieu": 3.2, "tc_toi_da": 12}).json()["ke_hoach_ky_toi"]
    assert d["tc_ke_hoach"] <= 12 and d["tc_toi_thieu"] == 12
    assert d["duoi_toi_thieu"] is (d["tc_ke_hoach"] < 12)


@pytest.mark.parametrize("tc, canh_cao, ma", [
    (11, False, 400), (14, True, 200), (8, True, 200), (15, True, 400), (12, False, 200),
])
def test_tin_chi_ky_toi_theo_quy_che_va_canh_cao(wi, tc, canh_cao, ma):
    r = get({"cpa_muc_tieu": 3.2, "tc_toi_da": tc, "canh_cao": canh_cao})
    assert r.status_code == ma
    if ma == 200:
        assert r.json()["ke_hoach_ky_toi"]["tc_ke_hoach"] <= tc


@pytest.mark.parametrize("tham_so", [
    {"cpa_muc_tieu": 3.2, "tc_toi_da": 7}, {"cpa_muc_tieu": 3.2, "tc_toi_da": 25},
    {}, {"cpa_muc_tieu": 4.5}, {"cpa_muc_tieu": -1}, {"cpa_muc_tieu": "abc"},
    {"cpa_muc_tieu": 3.2, "toi_da": "A+"}, {"cpa_muc_tieu": 3.2, "toi_da": "F"},
])
def test_tham_so_sai_422(wi, tham_so):
    assert get(tham_so).status_code == 422


# ---------- GET /api/what-if/muc-tieu ----------
def test_muc_tieu(wi):
    r = client.get("/api/what-if/muc-tieu", headers=sv())
    assert r.status_code == 200
    d = r.json()
    assert (d["tong_tc"], d["tc_da_qua"], d["tc_con_lai"]) == (126, 10, 116)
    assert [m["tb_can_dat"] for m in d["cac_muc"]] == [3.64, 3.21, 2.45, 1.91]


# ---------- chặng 6 bước 6c: ML ----------
def test_chua_train_khong_co_kha_nang_ml(wi):
    assert get({"cpa_muc_tieu": 3.2}).json()["kha_nang_ml"] is None


def test_co_mo_hinh_tra_kha_nang_ml(wi, monkeypatch):
    goi = []
    def gia(c, mssv, cpa, ma_mo_dun=None):
        goi.append((mssv, cpa))
        return {"xac_suat": 42, "cpa_du_kien": 3.1, "cpa_thap": 2.9, "cpa_cao": 3.3, "sai_so_do_that": True, "ghi_chu": "GIẢ LẬP"}
    monkeypatch.setattr(du_bao_service, "kha_nang_dat", gia)
    d = get({"cpa_muc_tieu": 3.2}).json()
    assert d["kha_nang_ml"]["xac_suat"] == 42 and goi == [("TEST01", 3.2)]


def test_ba_muc_do_kho():
    assert [what_if_service.ba_muc(m) for m in (1, 2, 3, 4, 5)] == ["Dễ", "Dễ", "Vừa", "Khó", "Khó"]

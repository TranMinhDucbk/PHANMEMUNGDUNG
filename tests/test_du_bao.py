"""Test tab Dự báo (chặng 6 bước 6b): phần tính thuần du_bao.py + API /api/du-bao, KHÔNG cần database.
Chạy: python -m pytest tests/test_du_bao.py -v"""
from contextlib import nullcontext

import pytest

from backend.repositories import ctdt_repo, ke_hoach_repo, ket_qua_repo, mo_hinh_repo
from backend.services import du_bao, du_bao_service
from ml.du_doan_diem import DAC_TRUNG
from tests.test_auth_api import client, db, header  # noqa: F401  (fixture)
from tests.test_gpa_engine import THANG_DIEM, kq
from tests.test_planner import mon

CTDT = [mon("A1", 1, 4), mon("A2", 2, 4), mon("A3", 3, 3), mon("A4", 4, 3),
        mon("FL1", 1, 0, "NN", tinh_cpa=False),
        mon("M1", 7, 3, "MO_DUN", bat_buoc=False), mon("M2", 7, 3, "MO_DUN", bat_buoc=False),
        mon("BT1", 6, 2, "BO_TRO", bat_buoc=False)]
KHOI = {"A1": "TOAN", "A2": "TOAN", "A3": "DIEN", "A4": "DIEN", "M1": "DIEN", "M2": "DIEN", "BT1": "KHAC"}
QUY_CHE = {"tong_tc": 22, "nguong_pct": 5.0, "bang_xep_loai": [
    {"ten": "Xuất sắc", "thu_bac": 1, "cpa_toi_thieu": 3.6}, {"ten": "Giỏi", "thu_bac": 2, "cpa_toi_thieu": 3.2},
    {"ten": "Khá", "thu_bac": 3, "cpa_toi_thieu": 2.5}, {"ten": "Trung bình", "thu_bac": 4, "cpa_toi_thieu": 2.0}]}
DO_KHO = {"A3": {"muc": 5, "do_tin_cay": "cao"}, "A4": {"muc": 2, "do_tin_cay": "thap"}}


def mo_hinh(chan=0.0, he_so_tb=1.0, he_so_kho=0.0, mae=0.5, lech=(0.0, 0.0)):
    """Mô hình giả: điểm = chan + he_so_tb × diem_tb_truoc + he_so_kho × muc_do_kho.
    lech = (lệch chung sinh viên, lệch riêng môn) cho mô phỏng; None = mô hình cũ chưa có 2 số này."""
    chi_so = {"mae": mae, "rmse": mae}
    if lech is not None:
        chi_so.update(do_lech_sv=lech[0], do_lech_mon=lech[1])
    ts = {"loai": "linear_regression", "dac_trung": DAC_TRUNG, "chan": chan, "chi_so": chi_so}
    ts.update({c: 0.0 for c in DAC_TRUNG})
    ts["diem_tb_truoc"], ts["muc_do_kho"] = he_so_tb, he_so_kho
    return {"thuat_toan": "Linear Regression", "ngay_huan_luyen": None, "tham_so": ts}


def tinh(ket_qua, mh=None, mo_dun=frozenset(), dang_hoc=frozenset(), cpa_muc_tieu=None):
    return du_bao.du_bao(ket_qua, THANG_DIEM, CTDT, KHOI, [], DO_KHO, set(mo_dun), set(dang_hoc),
                         mh or mo_hinh(), QUY_CHE, cpa_muc_tieu)


def test_chua_co_mo_hinh():
    assert du_bao.du_bao([], THANG_DIEM, CTDT, KHOI, [], {}, set(), set(), None, QUY_CHE) == {"co_mo_hinh": False}


def test_chua_co_diem():
    r = tinh([])
    assert r["co_mo_hinh"] and not r["du_du_lieu"]


def test_chon_mon_can_du_bao():
    """Bỏ môn đã qua, môn không tính CPA, môn tự chọn chưa chọn; giữ bắt buộc + mô đun đã chọn."""
    r = tinh([kq("A1", "20241", 8.0, 4)], mo_dun={"M1"})
    assert [m["ma_hp"] for m in r["cac_mon"]] == ["A2", "A3", "A4", "M1"]     # theo kỳ khuyến nghị
    assert all(m["trang_thai"] == "chua_hoc" for m in r["cac_mon"])
    assert not r["chua_chon_mo_dun"]


def test_trang_thai_hoc_lai_va_dang_hoc():
    r = tinh([kq("A1", "20241", 8.0, 4), kq("A2", "20242", 3.0, 4)], dang_hoc={"A3"})
    tt = {m["ma_hp"]: m["trang_thai"] for m in r["cac_mon"]}
    assert tt == {"A2": "hoc_lai", "A3": "dang_hoc", "A4": "chua_hoc"}


def test_diem_theo_he_so_va_khoang_mae():
    """Mô hình giả: điểm = TB các môn đã học − 0,2 × mức khó."""
    r = tinh([kq("A1", "20241", 8.0, 4)], mh=mo_hinh(he_so_kho=-0.2, mae=0.5))
    a3 = next(m for m in r["cac_mon"] if m["ma_hp"] == "A3")
    assert a3["diem"] == 7.0 and a3["diem_chu"] == "B"           # 8 − 0,2 × 5
    assert (a3["thap"], a3["cao"]) == (6.5, 7.5)
    assert a3["do_kho"] == {"muc": 5, "do_tin_cay": "cao", "ten": "Rất khó"}
    a2 = next(m for m in r["cac_mon"] if m["ma_hp"] == "A2")
    assert a2["diem"] == 7.4 and a2["do_kho"] is None             # chưa có độ khó → mức 3 mặc định


def test_hoc_lai_khong_dung_diem_f_cua_chinh_no():
    r = tinh([kq("A1", "20241", 8.0, 4), kq("A2", "20242", 2.0, 4)])
    a2 = next(m for m in r["cac_mon"] if m["ma_hp"] == "A2")
    assert a2["diem"] == 8.0                                      # chỉ dựa vào A1


def test_nguy_co_khi_can_duoi_duoi_nguong_qua():
    r = tinh([kq("A1", "20241", 4.5, 4)], mh=mo_hinh(mae=0.7))
    assert r["so_mon_nguy_co"] == len(r["cac_mon"]) and all(m["nguy_co"] for m in r["cac_mon"])


def test_cpa_du_kien_va_kich_ban():
    """Điểm dự báo 8,2 (B+ = 3,5) cho mọi môn còn lại; A1 = 8,2 → CPA dự kiến 3,5. Chưa chọn mô đun → thiếu TC."""
    r = tinh([kq("A1", "20241", 8.2, 4)], mh=mo_hinh(mae=0.6))          # sai số 0 → mô phỏng không đổi
    assert r["cpa_hien_tai"] == 3.5 and r["cpa_du_kien"] == r["cpa_thap"] == r["cpa_cao"] == 3.5
    assert r["xep_loai_du_kien"] == "Giỏi"
    assert r["tc_tich_luy_du_kien"] == 14 and r["tc_con_thieu"] == 8 and r["chua_chon_mo_dun"]
    assert "GIẢ LẬP" in r["mo_hinh"]["ghi_chu"] and r["mo_hinh"]["mae"] == 0.6


# ---------- API ----------
@pytest.fixture
def api(db, monkeypatch):
    monkeypatch.setattr(du_bao_service, "get_connection", lambda: nullcontext())
    monkeypatch.setattr(mo_hinh_repo, "lay_mo_hinh", lambda c: mo_hinh())
    monkeypatch.setattr(mo_hinh_repo, "lay_khoi_mon", lambda c, mssv: KHOI)
    monkeypatch.setattr(mo_hinh_repo, "lay_do_kho", lambda c: DO_KHO)
    monkeypatch.setattr(ctdt_repo, "lay_mon_theo_ctdt", lambda c, mssv: CTDT)
    monkeypatch.setattr(ctdt_repo, "lay_tien_quyet", lambda c, mssv: [])
    monkeypatch.setattr(ctdt_repo, "lay_quy_che", lambda c, mssv: QUY_CHE)
    monkeypatch.setattr(ket_qua_repo, "lay_ket_qua", lambda c, mssv: [kq("A1", "20241", 8.0, 4)] if mssv == "TEST01" else [])
    monkeypatch.setattr(ket_qua_repo, "lay_thang_diem", lambda c, mssv: THANG_DIEM)
    monkeypatch.setattr(ket_qua_repo, "lay_cac_lan_hoc", lambda c, mssv: [])
    monkeypatch.setattr(ke_hoach_repo, "lay_mo_dun", lambda c, mssv: [{"ma_mo_dun": "MD1", "ten_mo_dun": "MD1", "mon": ["M1"]}])
    monkeypatch.setattr(ke_hoach_repo, "lay_thong_tin", lambda c, mssv: {"khoa": 69, "ma_mo_dun": "MD1"})
    db.them("test01", "matkhau123", "user", "TEST01")
    db.them("admin", "admin12345", "admin", None)


def test_api_401_va_admin_403(api):
    assert client.get("/api/du-bao").status_code == 401
    assert client.get("/api/du-bao", headers=header("admin", "admin12345")).status_code == 403


def test_api_sinh_vien(api):
    r = client.get("/api/du-bao", headers=header("test01", "matkhau123"))
    assert r.status_code == 200
    d = r.json()
    assert d["du_du_lieu"] and "M1" in [m["ma_hp"] for m in d["cac_mon"]]   # mô đun đã chọn của chính sinh viên


def test_api_chua_co_mo_hinh(api, monkeypatch):
    monkeypatch.setattr(mo_hinh_repo, "lay_mo_hinh", lambda c: None)
    assert client.get("/api/du-bao", headers=header("test01", "matkhau123")).json() == {"co_mo_hinh": False}


# ---------- Mô phỏng CPA + xác suất đạt (bước 6c) ----------
def test_mo_phong_co_sai_so_thi_co_khoang():
    r = tinh([kq("A1", "20241", 7.7, 4)], mh=mo_hinh(mae=0.6, lech=(0.2, 0.8)), cpa_muc_tieu=3.0)
    assert r["cpa_thap"] < r["cpa_du_kien"] < r["cpa_cao"]
    assert 0 < r["xac_suat_dat"] < 100 and r["mo_hinh"]["sai_so_do_that"]


def test_xac_suat_giam_khi_muc_tieu_tang():
    mh = mo_hinh(mae=0.6, lech=(0.2, 0.8))
    p = [tinh([kq("A1", "20241", 7.7, 4)], mh=mh, cpa_muc_tieu=t)["xac_suat_dat"] for t in (2.0, 3.0, 3.9)]
    assert p[0] == 100 and p[0] >= p[1] >= p[2] and p[2] == 0


def test_mo_phong_lap_lai_duoc():
    mh = mo_hinh(mae=0.6, lech=(0.2, 0.8))
    assert tinh([kq("A1", "20241", 7.7, 4)], mh=mh, cpa_muc_tieu=3.0) == tinh([kq("A1", "20241", 7.7, 4)], mh=mh, cpa_muc_tieu=3.0)


def test_mo_hinh_cu_chua_co_do_lech_dung_rmse():
    r = tinh([kq("A1", "20241", 7.7, 4)], mh=mo_hinh(mae=0.6, lech=None), cpa_muc_tieu=3.0)
    assert not r["mo_hinh"]["sai_so_do_that"] and r["cpa_thap"] < r["cpa_cao"]


def test_tach_sai_so():
    """Sai số = lệch chung mỗi sinh viên (±1) + nhiễu riêng nhỏ → tách ra lệch_sv ≈ 1, lệch_môn nhỏ."""
    import numpy as np
    from ml.du_doan_diem import tach_sai_so
    rng = np.random.default_rng(1)
    nhom = np.repeat(np.arange(200), 30)
    sai = np.repeat(rng.normal(0, 1.0, 200), 30) + rng.normal(0, 0.3, 6000)
    t = tach_sai_so(sai, nhom)
    assert abs(t["do_lech_sv"] - 1.0) < 0.15 and abs(t["do_lech_mon"] - 0.3) < 0.05

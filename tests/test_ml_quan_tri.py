"""Test quản trị mô hình ML (chặng 6 bước 6d), KHÔNG cần database: repository và phần train thay bằng đồ giả.
Chạy: python -m pytest tests/test_ml_quan_tri.py -v"""
import threading
from contextlib import nullcontext

import pytest

from backend.repositories import mo_hinh_repo
from backend.services import ml_service
from tests.test_auth_api import client, header  # noqa: F401
from tests.test_quan_tri_api import qt  # noqa: F401  (fixture: test01, admin)
from tests.test_auth_api import db  # noqa: F401

MO_HINH = [
    {"ma_mo_hinh": "do_kho_kmeans_v1", "loai": "phan_cum_do_kho", "thuat_toan": "KMeans", "ngay_huan_luyen": None,
     "chi_so_danh_gia": "silhouette=0.45", "tham_so": {"silhouette": 0.45, "khao_sat": {"spearman": 0.6},
                                                       "cum": [{"muc": 1, "so_mon": 10, "diem_tb": 8.2, "ti_le_a": 0.4,
                                                                "ti_le_kem": 0.01, "tam": [1, 2, 3]}]}},
    {"ma_mo_hinh": "du_doan_diem_v1", "loai": "du_doan_diem", "thuat_toan": "Linear Regression", "ngay_huan_luyen": None,
     "chi_so_danh_gia": "MAE=0.66", "tham_so": {"dac_trung": ["diem_tb_truoc"], "chan": 0.8681, "diem_tb_truoc": 0.4551,
                                                "chi_so": {"mae": 0.66, "rmse": 1.03, "do_lech_sv": 0.1, "do_lech_mon": 1.0}}},
]


@pytest.fixture
def ml(qt, monkeypatch):
    monkeypatch.setattr(ml_service, "get_connection", lambda: nullcontext())
    monkeypatch.setattr(mo_hinh_repo, "lay_cac_mo_hinh", lambda c: MO_HINH)
    monkeypatch.setattr(mo_hinh_repo, "dem_du_lieu", lambda c: {"sv_gia_lap": 600, "sv_that": 3,
                                                                "lan_hoc_gia_lap": 24000, "lan_hoc_that": 40})
    monkeypatch.setattr(ml_service, "_khoa", threading.Lock())
    monkeypatch.setattr(ml_service, "_trang_thai", {"dang_chay": False, "bat_dau": None, "ket_thuc": None,
                                                    "giay": None, "loi": None, "nhat_ky": []})
    return qt


def ad():
    return header("admin", "admin12345")


def test_chi_admin(ml):
    h = header("test01", "matkhau123")
    assert client.get("/api/admin/ml", headers=h).status_code == 403
    assert client.post("/api/admin/ml/train-lai", headers=h).status_code == 403
    assert client.get("/api/admin/ml").status_code == 401


def test_thong_tin(ml):
    d = client.get("/api/admin/ml", headers=ad()).json()
    kmeans, hoi_quy = d["mo_hinh"]
    assert kmeans["chi_so"] == {"silhouette": 0.45, "spearman_khao_sat": 0.6}
    assert "tam" not in kmeans["cum"][0]                          # không trả tâm cụm thô
    assert hoi_quy["chi_so"]["mae"] == 0.66 and hoi_quy["he_so"] == {"chan": 0.868, "diem_tb_truoc": 0.455}
    assert d["du_lieu"]["sv_gia_lap"] == 600 and d["trang_thai"]["dang_chay"] is False


def test_train_lai_chay_nen_va_khong_chay_trung(ml, monkeypatch):
    cho = threading.Event()
    monkeypatch.setattr(ml_service, "_chay", lambda: (cho.wait(5), ml_service._trang_thai.update(dang_chay=False),
                                                      ml_service._khoa.release()))
    r = client.post("/api/admin/ml/train-lai", headers=ad())
    assert r.status_code == 202 and r.json()["dang_chay"] is True
    assert client.post("/api/admin/ml/train-lai", headers=ad()).status_code == 409     # đang chạy
    cho.set()
    for _ in range(50):
        if not client.get("/api/admin/ml", headers=ad()).json()["trang_thai"]["dang_chay"]:
            break
        threading.Event().wait(0.05)
    assert client.post("/api/admin/ml/train-lai", headers=ad()).status_code == 202     # xong thì chạy lại được
    cho.set()


def test_train_lai_loi_giu_mo_hinh_cu(ml, monkeypatch):
    """Lỗi giữa chừng: ghi lỗi vào trạng thái, mở khóa (with get_connection rollback nên mô hình cũ còn nguyên)."""
    import ml.do_kho as dk
    monkeypatch.setattr(dk, "chay", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("hỏng")))
    r = ml_service.train_lai(chay_nen=False)
    assert r["dang_chay"] is False and "hỏng" in r["loi"] and not ml_service._khoa.locked()


def test_khong_tao_duoc_luong_thi_nha_khoa(ml, monkeypatch):
    """Thread.start() lỗi (máy chủ hết luồng): không được kẹt ở trạng thái "đang train"."""
    class LuongHong:
        def __init__(self, **k): pass
        def start(self): raise RuntimeError("can't start new thread")
    monkeypatch.setattr(ml_service.threading, "Thread", LuongHong)
    with pytest.raises(RuntimeError):
        ml_service.train_lai()
    assert ml_service._trang_thai["dang_chay"] is False and ml_service._trang_thai["loi"]
    assert ml_service._khoa.acquire(blocking=False)               # khóa đã nhả, lần sau bấm lại được

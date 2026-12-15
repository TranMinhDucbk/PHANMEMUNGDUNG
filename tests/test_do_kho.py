"""Test K-Means độ khó (ml/do_kho.py), KHÔNG cần database: điểm tạo trong bộ nhớ.
Chạy: python -m pytest tests/test_do_kho.py -v"""
import numpy as np
import pytest

from ml.do_kho import N_TOI_THIEU, dac_trung, lan_dau, phan_cum, spearman

# 5 nhóm môn rõ ràng: điểm TB 9,0 / 8,0 / 7,0 / 6,0 / 5,0 — mỗi nhóm 3 môn, mỗi môn 120 điểm
NHOM = {9.0: ["A1", "A2", "A3"], 8.0: ["B1", "B2", "B3"], 7.0: ["C1", "C2", "C3"],
        6.0: ["D1", "D2", "D3"], 5.0: ["E1", "E2", "E3"]}


@pytest.fixture
def theo_mon():
    rng = np.random.default_rng(1)
    return {m: list(np.clip(rng.normal(tb, 0.6, 120), 0, 10).round(1)) for tb, ds in NHOM.items() for m in ds}


def test_lan_dau_chi_lay_lan_hoc_dau_va_bo_chua_co_diem():
    lh = [{"mssv": "S1", "ma_hp": "X", "ma_hoc_ky": "20242", "diem": 8.0},
          {"mssv": "S1", "ma_hp": "X", "ma_hoc_ky": "20241", "diem": 3.0},       # lần đầu (kỳ nhỏ hơn)
          {"mssv": "S2", "ma_hp": "X", "ma_hoc_ky": "20251", "diem": None}]      # đang học
    assert lan_dau(lh) == {"X": [3.0]}


def test_dac_trung():
    d = dac_trung([9.0, 8.5, 5.0, 3.0])
    assert d["diem_tb"] == 6.375 and d["ti_le_a"] == 0.5 and d["ti_le_kem"] == 0.5 and d["ti_le_f"] == 0.25


def test_phan_dung_5_muc_theo_thu_tu(theo_mon):
    kq = phan_cum(theo_mon, set(theo_mon) | {"MOI"})
    muc = {m: v["muc"] for m, v in kq["mon"].items()}
    for muc_dung, (tb, ds) in enumerate(NHOM.items(), start=1):           # 9,0 → 1 Rất dễ … 5,0 → 5 Rất khó
        assert {muc[m] for m in ds} == {muc_dung}
    assert kq["mon"]["MOI"] == {"muc": 3, "n": 0, "do_tin_cay": "thap"}    # chưa có dữ liệu → Vừa
    assert kq["mon"]["A1"]["do_tin_cay"] == "cao" and kq["silhouette"] > 0.5
    assert [c["muc"] for c in kq["cum"]] == [1, 2, 3, 4, 5]
    assert kq["cum"][0]["diem_tb"] > kq["cum"][-1]["diem_tb"]


def test_cung_hat_giong_cung_ket_qua(theo_mon):
    assert phan_cum(theo_mon, set(theo_mon)) == phan_cum(theo_mon, set(theo_mon))


def test_it_du_lieu(theo_mon):
    it = {**theo_mon, "A1": theo_mon["A1"][:N_TOI_THIEU - 1]}
    assert phan_cum(it, set(it))["mon"]["A1"]["do_tin_cay"] == "thap"
    with pytest.raises(ValueError):
        phan_cum({"A1": theo_mon["A1"]}, {"A1"})


def test_spearman():
    assert spearman([1, 2, 3, 4], [10, 20, 30, 40]) == pytest.approx(1.0)
    assert spearman([1, 2, 3, 4], [4, 3, 2, 1]) == pytest.approx(-1.0)
    assert spearman([1, 1, 2, 2], [1, 2, 3, 4]) > 0.8

"""Unit test khả thi / bất khả thi (chặng 6 bước 6c), KHÔNG cần database.
Chạy: python -m pytest tests/test_kha_thi.py -v"""
from backend.services import kha_thi
from tests.test_gpa_engine import THANG_DIEM, kq

# Đã qua: X1 4 TC A (4,0), X2 4 TC C (2,0), X3 2 TC D (1,0); tổng chương trình 20 TC → còn 10 TC
DA_HOC = [kq("X1", "20241", 9.0, 4), kq("X2", "20241", 5.6, 4), kq("X3", "20242", 4.2, 2)]


def ky(ma, tc, la_he=False):
    return {"ma_hoc_ky": ma, "tong_tc": tc, "la_he": la_he}


def test_khong_can_hoc_lai():
    r = kha_thi.hoc_cai_thien_toi_thieu(DA_HOC, THANG_DIEM, 20, 2.5)      # cần (50 − 26 − 40) < 0
    assert r["dat_duoc"] and not r["can_hoc_lai"] and r["tc_hoc_lai"] == 0


def test_hoc_lai_mon_diem_thap_truoc():
    # CPA 3,5 → cần 70; đã có 26 + 40 (10 TC còn lại toàn A) = 66 → thiếu 4. X3 (D, 2 TC) tăng 6 → đủ, chỉ 2 TC
    r = kha_thi.hoc_cai_thien_toi_thieu(DA_HOC, THANG_DIEM, 20, 3.5)
    assert r["dat_duoc"] and r["tc_hoc_lai"] == 2 and [m["ma_hp"] for m in r["mon_hoc_lai"]] == ["X3"]


def test_hoc_lai_het_van_thieu():
    r = kha_thi.hoc_cai_thien_toi_thieu([kq("X1", "20241", 4.2, 20)], THANG_DIEM, 20, 4.01)
    assert not r["dat_duoc"] and r["cpa_toi_da"] == 4.0


def test_cpa_toi_da():
    assert kha_thi.hoc_cai_thien_toi_thieu(DA_HOC, THANG_DIEM, 20, 3.0)["cpa_toi_da"] == 4.0


def test_ky_tot_nghiep_khi_them_vua_cho_trong():
    lt = {"ky_tot_nghiep": "20262", "cac_ky": [ky("20253", 0, True), ky("20261", 20), ky("20262", 22), ky("20263", 0, True)]}
    assert kha_thi.ky_tot_nghiep_khi_them(lt, 14) == "20262"           # dư 8 (hè 20253) + 4 + 2 = 14; hè 20263 sau kỳ tốt nghiệp không tính


def test_ky_tot_nghiep_khi_them_phai_them_ky():
    lt = {"ky_tot_nghiep": "20262", "cac_ky": [ky("20261", 24), ky("20262", 24)]}
    assert kha_thi.ky_tot_nghiep_khi_them(lt, 25) == "20272"           # thêm 2 kỳ chính


def _danh_gia(so_nam, cpa, du_tc=True, ky_som="20272"):
    kq_so_nam = {"kha_thi": du_tc}
    lt = {"ky_tot_nghiep": ky_som, "cac_ky": [ky("20271", 24), ky("20272", 24)]}
    return kha_thi.danh_gia(so_nam, 69, kq_so_nam, lt, DA_HOC, THANG_DIEM, 20, cpa)


def test_danh_gia_kha_thi():
    r = _danh_gia(4, 2.5)
    assert r["kha_thi"] and r["ly_do"] == [] and r["so_nam_toi_thieu"] == 4.0   # K69: 20272 là kỳ 8


def test_danh_gia_khong_du_tin_chi():
    r = _danh_gia(3.5, 2.5, du_tc=False)
    assert not r["kha_thi"] and r["ly_do"] == ["khong_du_tin_chi"] and r["so_nam_toi_thieu"] == 4.0


def test_danh_gia_hoc_cai_thien_lam_tre():
    """Đủ TC trong 4 năm, nhưng CPA 3,9 phải học lại X2 + X3 (6 TC) mà lộ trình nhanh nhất đã kín → 4,5 năm."""
    r = _danh_gia(4, 3.9)
    assert r["ly_do"] == ["cpa_can_them_thoi_gian"] and r["so_nam_toi_thieu"] == 4.5
    assert r["cpa"]["tc_hoc_lai"] == 6


def test_danh_gia_cpa_khong_the():
    r = kha_thi.danh_gia(8, 69, {"kha_thi": True}, {"ky_tot_nghiep": "20272", "cac_ky": []},
                         [kq("X1", "20241", 4.2, 20)], THANG_DIEM, 20, 4.01)
    assert "cpa_khong_the" in r["ly_do"] and r["so_nam_toi_thieu"] is None


def test_danh_gia_khong_dat_cpa():
    r = _danh_gia(4, None)
    assert r["kha_thi"] and r["cpa"] is None

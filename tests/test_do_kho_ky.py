"""Test gắn độ khó + nhận xét kỳ vào lộ trình (backend/services/do_kho_ky.py), Python thuần.
Chạy: python -m pytest tests/test_do_kho_ky.py -v"""
import pytest

from backend.services.do_kho_ky import gan_do_kho, nhan_xet

DK = {"A": {"muc": 1, "do_tin_cay": "cao"}, "B": {"muc": 2, "do_tin_cay": "cao"},
      "C": {"muc": 3, "do_tin_cay": "thap"}, "D": {"muc": 4, "do_tin_cay": "cao"},
      "E": {"muc": 5, "do_tin_cay": "trung_binh"}, "GDTC": {"muc": 3, "do_tin_cay": "thap"}}


def ky(ma, *mon):
    return {"ma_hoc_ky": ma, "mon": [{"ma_hp": m, "so_tc": tc} for m, tc in mon]}


@pytest.mark.parametrize("tb, so_kho, ve_sau, kq", [
    (3.3, 0, False, "qua_suc"), (2.5, 4, False, "qua_suc"),               # TB cao / dồn 4 môn khó
    (3.2, 3, True, "an_toan"),
    (2.2, 0, True, "qua_de"), (2.2, 0, False, "an_toan"),                  # dễ mà về sau không còn môn khó → an toàn
    (2.0, 1, True, "an_toan"),
])
def test_nhan_xet(tb, so_kho, ve_sau, kq):
    assert nhan_xet(tb, so_kho, ve_sau) == kq


def test_gan_do_kho():
    lt = {"cac_ky": [ky("20261", ("A", 3), ("B", 3), ("GDTC", 0)),          # TB 1,5, còn D/E về sau → Quá dễ
                     ky("20262", ("D", 3), ("E", 3), ("C", 2)),             # TB (12+15+6)/8 = 4,125 → Quá sức
                     ky("20271", ("B", 2), ("C", 2), ("D", 2)),             # TB 3,0, 1 môn khó → An toàn
                     ky("20272", ("X", 4))]}                                 # môn không có độ khó → không nhận xét
    r = gan_do_kho(lt, DK)
    k1, k2, k3, k4 = r["cac_ky"]
    assert k1["mon"][0]["do_kho"] == {"muc": 1, "ten": "Rất dễ", "do_tin_cay": "cao"}
    assert "do_kho" not in k1["mon"][2]                                      # 0 TC (GDTC) không gắn
    assert k1["nhan_xet"] == {"loai": "qua_de", "chu": "Quá dễ — môn khó dồn về sau", "do_kho_tb": 1.5, "so_mon_kho": 0}
    assert k2["nhan_xet"]["loai"] == "qua_suc" and abs(k2["nhan_xet"]["do_kho_tb"] - 4.125) < 0.01
    assert k3["nhan_xet"]["loai"] == "an_toan" and k3["nhan_xet"]["so_mon_kho"] == 1
    assert "nhan_xet" not in k4 and "do_kho" not in k4["mon"][0]
    assert "GIẢ LẬP" in r["do_kho"]["ghi_chu"]


def test_chua_train_thi_giu_nguyen():
    lt = {"cac_ky": [ky("20261", ("A", 3))]}
    assert gan_do_kho(lt, {}) == {"cac_ky": [ky("20261", ("A", 3))]}

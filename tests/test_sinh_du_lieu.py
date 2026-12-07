"""Test script sinh dữ liệu GIẢ LẬP cho ML (ml/sinh_du_lieu.py), KHÔNG cần database:
CTĐT ET1 đọc thẳng từ các file CSV trong seed/.
Chạy: python -m pytest tests/test_sinh_du_lieu.py -v"""
import copy
import csv
import os
from collections import defaultdict

import numpy as np
import pytest

from ml.sinh_du_lieu import (FILE_THAM_SO, LoiThamSo, doc_tham_so, khoi_cua, ma_ky, ma_tran_tuong_quan,
                             sinh_bang_diem, so_ky_da_xong, tom_tat)
from tests.test_gpa_engine import THANG_DIEM

SEED = os.path.join(os.path.dirname(__file__), "..", "seed")
NHOM = {  # tên nhóm trong CSV → (mã nhóm, tính CPA) — giống seed/gen_seed.py
    "Lý luận chính trị + Pháp luật đại cương": ("LLCT", True), "Toán và Khoa học cơ bản": ("TOAN_KHCB", True),
    "Cơ sở và cốt lõi ngành": ("CS_COTLOI", True), "Kiến thức bổ trợ": ("BO_TRO", True),
    "Mô đun chuyên sâu (chọn 1)": ("MO_DUN", True), "Tốt nghiệp": ("TOT_NGHIEP", True),
    "Ngoại ngữ (không tính CPA)": ("NGOAI_NGU", False),
    "Giáo dục Quốc phòng - An ninh (không tính CPA)": ("GDQP", False),
    "Giáo dục thể chất (không tính CPA)": ("GDTC", False),
}


def _csv(ten):
    with open(os.path.join(SEED, ten), encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def _ctdt():
    khoi = {r["ma_hp"]: r["ma_khoi"] for r in _csv("khoi_hoc_phan_ET1.csv")}
    mon = []
    for r in _csv("hoc_phan_ET1.csv"):
        ky = [int(k) for k in r["ky_hoc_khuyen_nghi"].split(",") if k.strip()]
        ma_nhom, cpa = NHOM[r["nhom"]]
        mon.append({"ma_hp": r["ma_hp"], "so_tc": int(r["so_tc"]), "ky": min(ky) if ky else None,
                    "bat_buoc": r["bat_buoc"] == "1", "ma_nhom": ma_nhom, "tinh_cpa": cpa, "ma_khoi": khoi.get(r["ma_hp"])})
    tq = [{"ma_hp": r["ma_hp"], "ma_hp_truoc": r["ma_hp_dieu_kien"], "loai": r["loai"]} for r in _csv("tien_quyet_ET1.csv")]
    md = defaultdict(list)
    for r in _csv("mo_dun_ET1.csv"):
        md["MD" + r["mo_dun"].split()[-1]].append(r["ma_hp"])
    return mon, tq, dict(md)


MON, TQ, MD = _ctdt()
MON_THEO_MA = {m["ma_hp"]: m for m in MON}


@pytest.fixture(scope="module")
def du_lieu():
    """240 sinh viên (60 mỗi khóa) theo tham số tạm — sinh một lần cho cả file."""
    ts = doc_tham_so()
    return sinh_bang_diem(MON, TQ, MD, ts, so_luong=240)


def _theo_sv(lan_hoc):
    d = defaultdict(list)
    for x in lan_hoc:
        d[x["mssv"]].append(x)
    return d


# ---------- hàm nhỏ ----------
@pytest.mark.parametrize("nam, ky, ma", [(2024, 1, "20241"), (2024, 2, "20242"), (2024, 3, "20251"), (2024, 8, "20272")])
def test_ma_ky(nam, ky, ma):
    assert ma_ky(nam, ky) == ma


@pytest.mark.parametrize("khoa, so", [(66, 8), (67, 8), (68, 6), (69, 4), (70, 2), (71, 0)])
def test_so_ky_da_xong(khoa, so):
    assert so_ky_da_xong(khoa, "20261") == so          # đang học HK1 2026–2027


def test_khoi_cua_doan_theo_tien_to():
    assert khoi_cua({"ma_hp": "MI9999", "ma_khoi": None}) == "TOAN"
    assert khoi_cua({"ma_hp": "XX1000", "ma_khoi": None}) == "KY_NANG"
    assert khoi_cua({"ma_hp": "MI1111", "ma_khoi": "VAT_LY"}) == "VAT_LY"      # có trong database thì dùng


def test_ma_tran_tuong_quan_sai():
    ts = doc_tham_so()
    sai = {**ts, "tuong_quan": [["TOAN", "TIN_HIEU", 0.99], ["TOAN", "VAT_LY", -0.99], ["VAT_LY", "TIN_HIEU", 0.99]]}
    with pytest.raises(LoiThamSo):
        ma_tran_tuong_quan(list(ts["do_kho_khoi"]), sai)


def test_thieu_do_kho_cua_khoi():
    ts = copy.deepcopy(doc_tham_so())
    del ts["do_kho_khoi"]["TOAN"]
    with pytest.raises(LoiThamSo):
        sinh_bang_diem(MON, TQ, MD, ts, so_luong=4)


def test_file_tham_so_ghi_ro_la_gia_dinh():
    ts = doc_tham_so(FILE_THAM_SO)
    assert ts["nguon"] == "gia_dinh_nhom" and "GIẢ LẬP" in ts["ghi_chu"]


# ---------- dữ liệu sinh ra ----------
def test_cung_hat_giong_cung_ket_qua():
    ts = doc_tham_so()
    a = sinh_bang_diem(MON, TQ, MD, ts, so_luong=8)[1]
    b = sinh_bang_diem(MON, TQ, MD, ts, so_luong=8)[1]
    c = sinh_bang_diem(MON, TQ, MD, {**ts, "hat_giong": 7}, so_luong=8)[1]
    assert a == b and a != c


def test_diem_hop_le_va_khong_trung(du_lieu):
    sv, lh = du_lieu
    assert len(sv) == 240 and all(s["mssv"].startswith("GL") for s in sv)
    assert all(0 <= x["diem"] <= 10 and round(x["diem"], 1) == x["diem"] for x in lh)
    assert len({(x["mssv"], x["ma_hp"], x["ma_hoc_ky"]) for x in lh}) == len(lh)
    assert all(x["ma_hoc_ky"] < "20261" for x in lh)           # chỉ kỳ đã qua
    assert all(MON_THEO_MA[x["ma_hp"]]["tinh_cpa"] for x in lh)  # chỉ môn tính CPA


def test_khoa_66_hoc_du_mon_bat_buoc(du_lieu):
    sv, lh = du_lieu
    bat_buoc = {m["ma_hp"] for m in MON if m["tinh_cpa"] and m["bat_buoc"] and m["ma_nhom"] != "TOT_NGHIEP"}
    theo = _theo_sv(lh)
    for s in sv:
        if s["khoa"] == 66:
            assert bat_buoc <= {x["ma_hp"] for x in theo[s["mssv"]]}


def test_khoa_69_chi_hoc_toi_ky_4(du_lieu):
    sv, lh = du_lieu
    k69 = {s["mssv"] for s in sv if s["khoa"] == 69}
    lan_dau = [x for x in lh if x["mssv"] in k69]
    assert lan_dau and all(x["ma_hoc_ky"] <= "20253" for x in lan_dau)
    assert all((MON_THEO_MA[x["ma_hp"]]["ky"] or 6) <= 4 for x in lan_dau)


def test_mo_dun_va_bo_tro(du_lieu):
    sv, lh = du_lieu
    theo = _theo_sv(lh)
    bo_tro_tu_chon = {m["ma_hp"] for m in MON if m["ma_nhom"] == "BO_TRO" and not m["bat_buoc"]}
    for s in sv:
        if s["khoa"] != 66:
            continue
        hoc = {x["ma_hp"] for x in theo[s["mssv"]]}
        assert s["ma_mo_dun"] in MD and set(MD[s["ma_mo_dun"]]) <= hoc
        assert len(hoc & bo_tro_tu_chon) == 3
        assert {"ET4900", "ET3270"} <= hoc or "ET4920" in hoc


def test_khoi_kho_diem_thap_hon(du_lieu):
    sv, lh = du_lieu
    t = tom_tat(sv, lh, MON, THANG_DIEM)["theo_khoi"]
    assert t["TRUONG_SONG"]["diem_tb"] < t["TOAN"]["diem_tb"] < t["CHINH_TRI"]["diem_tb"] < t["KY_NANG"]["diem_tb"]
    assert t["TRUONG_SONG"]["ti_le_f"] > t["KY_NANG"]["ti_le_f"]


def test_nang_luc_cac_khoi_tuong_quan_dung(du_lieu):
    sv, _ = du_lieu
    toan = [s["nang_luc_khoi"]["TOAN"] for s in sv]
    tin_hieu = [s["nang_luc_khoi"]["TIN_HIEU"] for s in sv]
    chinh_tri = [s["nang_luc_khoi"]["CHINH_TRI"] for s in sv]
    assert np.corrcoef(toan, tin_hieu)[0, 1] > np.corrcoef(toan, chinh_tri)[0, 1] + 0.2


def test_mon_hoc_truoc_anh_huong_mon_sau(du_lieu):
    _, lh = du_lieu
    dau = {}
    for x in sorted(lh, key=lambda x: x["ma_hoc_ky"]):
        dau.setdefault((x["mssv"], x["ma_hp"]), x["diem"])
    cap = [(dau[(m, "MI1141")], dau[(m, "ET2060")]) for (m, hp) in dau if hp == "ET2060" and (m, "MI1141") in dau]
    assert len(cap) > 50 and np.corrcoef(*zip(*cap))[0, 1] > 0.2


def test_hoc_lai_sau_khi_truot(du_lieu):
    _, lh = du_lieu
    lan = defaultdict(list)
    for x in lh:
        lan[(x["mssv"], x["ma_hp"])].append(x)
    co_hoc_lai = [v for v in lan.values() if len(v) > 1]
    assert co_hoc_lai
    for v in co_hoc_lai:
        v.sort(key=lambda x: x["ma_hoc_ky"])
        assert v[0]["diem"] < 5.5                         # chỉ học lại khi F hoặc D/D+
        assert len(v) <= 3


def test_tom_tat_hop_ly(du_lieu):
    sv, lh = du_lieu
    t = tom_tat(sv, lh, MON, THANG_DIEM)
    assert 2.0 < t["cpa_tb"] < 3.5 and sum(t["phan_bo_cpa"].values()) == 240
    assert t["theo_khoa"] == {66: 60, 67: 60, 68: 60, 69: 60}

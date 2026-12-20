"""Test học phần điều kiện dạng tick (GDQP, ngoại ngữ, GDTC; chốt 19/12) + Planner + API, KHÔNG cần database.
Chạy: python -m pytest tests/test_dieu_kien.py -v"""
from contextlib import nullcontext

import pytest

from backend.repositories import ctdt_repo, dieu_kien_repo, ket_qua_repo
from backend.services import dieu_kien, dieu_kien_service, planner
from tests.test_auth_api import client, db, header  # noqa: F401  (fixture)
from tests.test_gpa_engine import THANG_DIEM, kq
from tests.test_planner import mon
from tests.test_what_if import XEP_LOAI

CTDT = [
    mon("A1", 1, 4), mon("A2", 2, 4),
    mon("MIL1", 1, 0, "GDQP", tinh_cpa=False), mon("MIL2", 2, 0, "GDQP", tinh_cpa=False),
    mon("FL1", 1, 0, "NGOAI_NGU", tinh_cpa=False), mon("FL2", 2, 0, "NGOAI_NGU", tinh_cpa=False),
    mon("PE0", 1, 0, "GDTC", tinh_cpa=False),
    *[mon(f"PE{i}", 3, 0, "GDTC", bat_buoc=False, tinh_cpa=False) for i in range(1, 7)],
]
LUA_CHON = {"ma_mo_dun": None, "bo_tro": [], "tot_nghiep": "datn"}


def lan(ma, ky, diem):
    return {"ma_hp": ma, "ma_hoc_ky": ky, "diem": diem}


# ---------- phần thuần ----------
def test_trang_thai_diem_tick_chung_chi():
    t = dieu_kien.trang_thai(CTDT, [lan("MIL1", "20241", 8.0), lan("PE1", "20241", 3.0)], THANG_DIEM,
                             {"MIL2", "PE2"}, True, 5)
    gq = {d["ma_hp"]: d["nguon"] for d in t["gdqp"]["mon"]}
    assert gq == {"MIL1": "diem", "MIL2": "tick"} and t["gdqp"]["xong"]
    assert t["ngoai_ngu"]["xong"] and all(d["nguon"] == "chung_chi" for d in t["ngoai_ngu"]["mon"])
    assert t["ngoai_ngu"]["chu_y_chung_chi"] == dieu_kien.CHU_Y_CHUNG_CHI
    g = t["gdtc"]
    assert g["can_tu_chon"] == 4 and g["so_tu_chon_qua"] == 1                 # PE1 điểm 3.0 = F, không tính
    assert not g["xong"] and "còn thiếu: Lý luận" not in g["chu_y"]["chu"]     # tên môn bắt buộc lấy từ CTĐT
    assert g["chu_y"]["thieu_bat_buoc"] == ["Môn PE0"] and g["chu_y"]["con_thieu_tu_chon"] == 3


def test_khong_chung_chi_thi_khong_co_chu_y():
    t = dieu_kien.trang_thai(CTDT, [], THANG_DIEM, set(), False, 5)
    assert t["ngoai_ngu"]["chu_y_chung_chi"] is None and not t["ngoai_ngu"]["xong"]


def test_du_gdtc_thi_het_chu_y():
    da = {"PE0", "PE1", "PE2", "PE3", "PE4"}
    assert dieu_kien.chu_y_gdtc(CTDT, da, 5) is None
    assert dieu_kien.chu_y_gdtc(CTDT, da - {"PE0"}, 5)["thieu_bat_buoc"] == ["Môn PE0"]


def test_da_xong_them_chi_nhan_mon_dieu_kien():
    assert dieu_kien.da_xong_them(CTDT, {"MIL1", "A1"}, True) == {"MIL1", "FL1", "FL2"}


# ---------- Planner ----------
def lap(da_xong=(), ket_qua=()):
    return planner.lap_lo_trinh(list(ket_qua), THANG_DIEM, CTDT, [], {}, LUA_CHON, "20241", 69, "tuy_chinh", 12, 0,
                                da_xong_them=set(da_xong))


def mon_cua(r):
    return {m["ma_hp"]: k["ma_hoc_ky"] for k in r["cac_ky"] for m in k["mon"]}


def test_gdqp_chua_qua_xep_vao_ky_he_gan_nhat():
    r = lap()
    x = mon_cua(r)
    assert x["MIL1"] == x["MIL2"] == "20243"                 # hè gần nhất, dù tc_ky_he = 0 (môn 0 TC)
    assert "FL1" in x and "PE0" in x                          # chưa tick vẫn đưa vào kế hoạch


def test_da_tick_thi_khong_xep():
    x = mon_cua(lap(da_xong={"MIL1", "MIL2", "FL1", "FL2", "PE0"}))
    assert not {"MIL1", "MIL2", "FL1", "FL2", "PE0"} & set(x)


def test_chu_y_gdtc_trong_lo_trinh():
    r = lap()
    assert r["chu_y_gdtc"]["con_thieu_tu_chon"] == 4 and r["chu_y_gdtc"]["thieu_bat_buoc"] == []   # PE0 đã xếp
    assert lap(da_xong={"PE1", "PE2", "PE3", "PE4"})["chu_y_gdtc"] is None
    assert all("thể chất" not in g for g in r["ghi_chu"])


def test_chi_con_gdqp_khong_bao_ky_trong():
    r = lap(da_xong={"FL1", "FL2", "PE0"}, ket_qua=[kq("A1", "20231", 8, 4), kq("A2", "20232", 8, 4)])
    assert [k["ma_hoc_ky"] for k in r["cac_ky"]] == ["20243"] and r["canh_bao"] == []


def test_doi_chieu_tick_la_da_qua():
    cac_ky = [{"ma_hoc_ky": "20243", "mon": [{"ma_hp": "MIL1"}, {"ma_hp": "MIL2"}]}]
    r = planner.doi_chieu(cac_ky, [], THANG_DIEM, {"MIL1"})
    tt = {m["ma_hp"]: m["trang_thai"] for m in r["cac_ky"][0]["mon"]}
    assert tt == {"MIL1": "da_qua", "MIL2": "chua_hoc"}


# ---------- API ----------
@pytest.fixture
def dk(db, monkeypatch):
    kho = {"tick": set(), "cc": False}
    monkeypatch.setattr(dieu_kien_service, "get_connection", lambda: nullcontext())
    monkeypatch.setattr(ctdt_repo, "lay_mon_theo_ctdt", lambda c, mssv: CTDT)
    monkeypatch.setattr(ctdt_repo, "lay_quy_che", lambda c, mssv: {"tong_tc": 8, "nguong_pct": 5.0, "bang_xep_loai": XEP_LOAI})
    monkeypatch.setattr(ket_qua_repo, "lay_cac_lan_hoc", lambda c, mssv: [lan("A1", "20241", 8.0), lan("MIL1", "20241", 7.0)])
    monkeypatch.setattr(ket_qua_repo, "lay_ket_qua", lambda c, mssv: [kq("A1", "20241", 8.0, 4)])
    monkeypatch.setattr(ket_qua_repo, "lay_thang_diem", lambda c, mssv: THANG_DIEM)
    monkeypatch.setattr(dieu_kien_repo, "lay_danh_dau", lambda c, mssv: set(kho["tick"]))
    monkeypatch.setattr(dieu_kien_repo, "lay_chung_chi", lambda c, mssv: kho["cc"])
    monkeypatch.setattr(dieu_kien_repo, "lay_so_hp_yeu_cau", lambda c, mssv, nhom: 5)
    monkeypatch.setattr(dieu_kien_repo, "thay_the", lambda c, mssv, ds, cc: kho.update(tick=set(ds), cc=cc))
    db.them("test01", "matkhau123", "user", "TEST01")
    db.them("admin", "admin12345", "admin", None)
    return kho


def sv():
    return header("test01", "matkhau123")


def test_api_quyen(dk):
    assert client.get("/api/dieu-kien").status_code == 401
    assert client.get("/api/dieu-kien", headers=header("admin", "admin12345")).status_code == 403


def test_api_luu_va_doc(dk):
    r = client.put("/api/dieu-kien", json={"danh_dau": ["MIL2", "PE0", "PE1"], "co_chung_chi_nn": True}, headers=sv())
    assert r.status_code == 200 and dk == {"tick": {"MIL2", "PE0", "PE1"}, "cc": True}
    d = r.json()
    assert d["gdqp"]["xong"] and d["ngoai_ngu"]["xong"] and d["gdtc"]["so_tu_chon_qua"] == 1
    assert client.get("/api/dieu-kien", headers=sv()).json() == d


def test_api_ma_khong_phai_dieu_kien_400(dk):
    r = client.put("/api/dieu-kien", json={"danh_dau": ["A2"], "co_chung_chi_nn": False}, headers=sv())
    assert r.status_code == 400 and "A2" in r.json()["detail"] and dk["tick"] == set()


def test_api_tot_nghiep(dk):
    dk.update(tick={"MIL2"})
    d = client.get("/api/dieu-kien/tot-nghiep", headers=sv()).json()
    dat = {x["ten"]: x["dat"] for x in d["dieu_kien"]}
    assert dat["Giáo dục quốc phòng – an ninh"] and not dat["Chứng chỉ ngoại ngữ chuẩn đầu ra"]
    assert not dat["Tín chỉ tích lũy"] and dat["CPA ≥ 2,0"]                     # 4/8 TC, CPA 3,5
    assert d["tong"] == 7 and d["so_dat"] == sum(dat.values()) and not d["ha_bang"]["bi_ha"]

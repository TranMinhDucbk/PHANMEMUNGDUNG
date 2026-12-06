"""Unit test cho Planner (thuật toán tham lam xếp môn theo kỳ), KHÔNG cần database.
Chạy: python -m pytest tests/test_planner.py -v"""
import pytest

from backend.services.planner import ky_tiep_theo, thu_tu_ky, lap_lo_trinh
from tests.test_gpa_engine import THANG_DIEM, kq


def mon(ma, ky, tc, nhom="CS", bat_buoc=True, tinh_cpa=True):
    return {"ma_hp": ma, "ten_hp": "Môn " + ma, "ky": ky, "so_tc": tc,
            "bat_buoc": bat_buoc, "ma_nhom": nhom, "tinh_cpa": tinh_cpa}


# CTĐT thu nhỏ, khóa 69 (nhập học 2024): kỳ 20251 là kỳ thứ 3
CTDT = [
    mon("A1", 1, 4), mon("A2", 2, 4), mon("A3", 3, 3), mon("A4", 4, 3), mon("A5", 5, 3),
    mon("B3", 3, 3), mon("B4", 4, 3),
    mon("FL1", 1, 0, "NN", tinh_cpa=False), mon("FL2", 2, 0, "NN", tinh_cpa=False),
    mon("FL3", 3, 0, "NN", tinh_cpa=False), mon("FL4", 4, 0, "NN", tinh_cpa=False),
    mon("BT1", 6, 2, "BO_TRO", bat_buoc=False), mon("BT2", 6, 2, "BO_TRO", bat_buoc=False),
    mon("BT3", None, 2, "BO_TRO", bat_buoc=False),
    mon("M1", 7, 3, "MO_DUN", bat_buoc=False), mon("M2", 7, 3, "MO_DUN", bat_buoc=False),
    mon("ET4900", 8, 6, "TOT_NGHIEP", bat_buoc=False), mon("ET3270", 8, 2, "TOT_NGHIEP", bat_buoc=False),
    mon("ET4920", 8, 8, "TOT_NGHIEP", bat_buoc=False),
]
MO_DUN = {"MD1": ["M1"], "MD2": ["M2"]}
LUA_CHON = {"ma_mo_dun": "MD1", "bo_tro": ["BT1", "BT2", "BT3"], "tot_nghiep": "datn"}
DA_HOC = [kq("A1", "20241", 8.0, 4), kq("A2", "20242", 7.0, 4),
          kq("FL1", "20241", 9.0, 0, False), kq("FL2", "20242", 9.0, 0, False)]


def lap(ket_qua=DA_HOC, tq=(), lua_chon=LUA_CHON, kich_ban="tuy_chinh", tc=12, he=6, bat_dau="20251", **kw):
    return lap_lo_trinh(ket_qua, THANG_DIEM, CTDT, list(tq), MO_DUN, lua_chon, bat_dau, 69,
                        kich_ban, tc, he, **kw)


def ky_cua(r):
    """ma_hp → mã học kỳ được xếp."""
    return {m["ma_hp"]: k["ma_hoc_ky"] for k in r["cac_ky"] for m in k["mon"]}


# ---------- tiện ích học kỳ ----------
@pytest.mark.parametrize("vao, ra", [("20251", "20252"), ("20252", "20253"), ("20253", "20261")])
def test_ky_tiep_theo(vao, ra):
    assert ky_tiep_theo(vao) == ra


@pytest.mark.parametrize("ma, n", [("20241", 1), ("20242", 2), ("20251", 3), ("20272", 8)])
def test_thu_tu_ky_khoa_69(ma, n):
    assert thu_tu_ky(ma, 69) == n


# ---------- xếp đủ, đúng quy tắc ----------
def test_xep_du_moi_mon_can_hoc():
    r = lap()
    assert r["chua_xep"] == [] and r["cho_chon"] == []
    assert set(ky_cua(r)) == {"A3", "A4", "A5", "B3", "B4", "FL3", "FL4", "BT1", "BT2", "BT3",
                              "M1", "ET4900", "ET3270"}
    assert "A1" not in ky_cua(r) and "M2" not in ky_cua(r)          # đã qua / mô đun không chọn


def test_mon_ky_le_chi_mo_hk1_ky_chan_chi_mo_hk2():
    for ma, ky in ky_cua(lap()).items():
        kkn = next(m["ky"] for m in CTDT if m["ma_hp"] == ma)
        mon_xep = next(m for k in lap()["cac_ky"] for m in k["mon"] if m["ma_hp"] == ma)
        if kkn is not None and ma not in ("ET4900", "ET3270") and not mon_xep["trai_ky"]:
            assert int(ky[4]) == (1 if kkn % 2 else 2), ma


def test_mon_khong_co_ky_khuyen_nghi_mo_ca_hai_ky():
    assert ky_cua(lap(tc=24))["BT3"] == "20251"


@pytest.mark.parametrize("tc, he, theo, cc", [
    (25, 0, None, False), (11, 0, None, False), (12, 9, None, False), (12, -1, None, False),
    (12, 0, {"20251": 25}, False), (12, 0, {"20251": 11}, False), (12, 0, {"20253": 9}, False),
    (12, 0, {"20251": 15}, True), (12, 0, {"20251": 7}, True),       # cảnh cáo: kỳ đầu 8–14
])
def test_sai_muc_quy_che(tc, he, theo, cc):
    with pytest.raises(ValueError, match="quy chế"):
        lap(tc=tc, he=he, tc_theo_ky=theo, canh_cao=cc)


def test_dung_24_tc_duoc():
    assert lap(tc=24, he=8)["chua_xep"] == []


@pytest.mark.parametrize("tc", [12, 15, 18, 24])
def test_khong_vuot_so_tin_chi_sinh_vien_chon(tc):
    for k in lap(tc=tc, he=4)["cac_ky"]:
        assert k["tong_tc"] <= (4 if k["la_he"] else tc)


def test_it_tin_chi_moi_ky_thi_nhieu_ky_hon():
    assert lap(tc=12)["so_ky_chinh"] > lap(tc=24)["so_ky_chinh"]


def test_chinh_rieng_tung_ky():
    r = lap(tc=24, tc_theo_ky={"20251": 12})
    assert r["cac_ky"][0]["ma_hoc_ky"] == "20251" and r["cac_ky"][0]["tong_tc"] <= 12


# ---------- cảnh cáo học vụ, tối thiểu 12 TC ----------
def test_canh_cao_ky_dau_toi_da_14():
    r = lap(tc=24, canh_cao=True)
    dau, sau = r["cac_ky"][0], [k for k in r["cac_ky"][1:] if not k["la_he"]]
    assert (dau["toi_thieu"], dau["toi_da"]) == (8, 14) and dau["tong_tc"] <= 14
    assert all(k["toi_da"] == 24 for k in sau)                       # kỳ sau hết cảnh cáo
    assert r["canh_cao"] is True


def test_canh_cao_cho_phep_8_tc_ky_dau():
    r = lap(tc=12, tc_theo_ky={"20251": 8}, canh_cao=True)
    assert r["cac_ky"][0]["tong_tc"] <= 8


def test_duoi_toi_thieu_thi_hoc_vuot_cho_du():
    # Kỳ 20251 (kỳ thứ 3) đúng lộ trình chỉ có A3, B3, BT3 = 8 TC < 12 → kéo thêm môn kỳ sau
    r = lap(tc=24)
    dau = r["cac_ky"][0]
    assert dau["tong_tc"] >= 12
    vuot = [m for m in dau["mon"] if m["hoc_vuot"]]
    assert vuot and all(m["ky_khuyen_nghi"] > 3 for m in vuot)


def test_van_thieu_thi_them_mon_trai_ky():
    # tc 12: kỳ 20251 lượt 1 + học vượt A5 = 11 TC; thêm A4 (kỳ 4, chẵn) dù HK1 → đủ 12, không cảnh báo
    r = lap(tc=12)
    dau = r["cac_ky"][0]
    assert dau["tong_tc"] == 12
    a4 = next(m for m in dau["mon"] if m["ma_hp"] == "A4")
    assert a4["trai_ky"] is True
    assert r["canh_bao"] == []


def test_doi_mon_cho_vua_toi_thieu():
    # 3 môn mở: 4 + 4 + 3 = 11 < 12; Y (4 TC, kỳ 5) không thêm được (15 > 12) → đổi X3 (3) lấy Y (4) = 12
    ctdt = [mon("X1", 3, 4), mon("X2", 3, 4), mon("X3", 3, 3), mon("Y", 5, 4)]
    r = lap_lo_trinh([], THANG_DIEM, ctdt, [], {}, {}, "20251", 69, "tuy_chinh", 12, 0)
    dau = r["cac_ky"][0]
    assert dau["tong_tc"] == 12 and {m["ma_hp"] for m in dau["mon"]} == {"X1", "X2", "Y"}
    assert "X3" in {m["ma_hp"] for k in r["cac_ky"][1:] for m in k["mon"]}


def test_ky_cuoi_duoc_duoi_toi_thieu():
    r = lap(tc=24)
    cuoi = [k for k in r["cac_ky"] if not k["la_he"]][-1]
    assert not any(x.startswith(cuoi["ma_hoc_ky"]) for x in r["canh_bao"])


def test_khong_hoc_he():
    ds = DA_HOC[:1] + [kq("A2", "20242", 2.0, 4)] + DA_HOC[2:]
    assert not any(k["la_he"] for k in lap(ket_qua=ds, kich_ban="nang_cpa", he=0)["cac_ky"])


def test_tien_quyet_phai_o_ky_truoc():
    r = lap(tq=[{"ma_hp": "A5", "ma_hp_truoc": "B4", "loai": "tien_quyet"}])
    k = ky_cua(r)
    assert k["B4"] < k["A5"]


def test_song_hanh_duoc_cung_ky():
    r = lap(tq=[{"ma_hp": "A3", "ma_hp_truoc": "B3", "loai": "song_hanh"}], tc=24)
    k = ky_cua(r)
    assert k["A3"] == k["B3"] == "20251"


def test_hoc_truoc_chap_nhan_mon_da_hoc_bi_f():
    ds = DA_HOC + [kq("B3", "20241", 2.0, 3)]                      # B3 đang F
    r = lap(ket_qua=ds, tq=[{"ma_hp": "A3", "ma_hp_truoc": "B3", "loai": "hoc_truoc"}], tc=24)
    assert ky_cua(r)["A3"] == "20251"


def test_tien_quyet_vong_tron_bao_chua_xep():
    r = lap(tq=[{"ma_hp": "A3", "ma_hp_truoc": "B3", "loai": "tien_quyet"},
                {"ma_hp": "B3", "ma_hp_truoc": "A3", "loai": "tien_quyet"}])
    assert {x["ma_hp"] for x in r["chua_xep"]} >= {"A3", "B3"}
    assert r["ky_tot_nghiep"] is None


# ---------- môn F, kỳ hè, nâng CPA ----------
def test_mon_f_hoc_lai_som_nhat_ke_ca_ky_khac_chan_le():
    ds = DA_HOC[:1] + [kq("A2", "20242", 2.0, 4)] + DA_HOC[2:]      # A2 (kỳ 2, chẵn) đang F
    m = {x["ma_hp"]: x for k in lap(ket_qua=ds)["cac_ky"] for x in k["mon"]}
    assert m["A2"]["loai"] == "hoc_lai_f" and ky_cua(lap(ket_qua=ds))["A2"] == "20251"   # HK1 vẫn học lại được


def test_ky_he_chi_hoc_lai():
    for k in lap()["cac_ky"]:
        if k["la_he"]:
            assert all(m["loai"] in ("hoc_lai_f", "cai_thien") for m in k["mon"])


def test_nang_cpa_xep_hoc_cai_thien_vao_ky_he():
    ds = [kq("A1", "20241", 5.2, 4), kq("A2", "20242", 7.0, 4)] + DA_HOC[2:]   # A1 D+ (< B)
    r = lap(ket_qua=ds, kich_ban="nang_cpa")
    he = [k for k in r["cac_ky"] if k["la_he"]]
    assert he and he[0]["mon"][0]["ma_hp"] == "A1" and he[0]["mon"][0]["loai"] == "cai_thien"
    assert "A1" not in ky_cua(lap(ket_qua=ds, kich_ban="tuy_chinh"))


# ---------- kịch bản ----------
def test_ra_truong_som_duoc_hoc_vuot():
    k = ky_cua(lap(kich_ban="ra_truong_som"))
    assert k["A5"] == "20251"                                      # kỳ khuyến nghị 5, đang kỳ thứ 3


def test_chi_hoc_vuot_khi_ra_truong_som_hoac_de_du_toi_thieu():
    for kb in ("gian_tai", "nang_cpa", "tuy_chinh"):
        for k in lap(kich_ban=kb, tc=24)["cac_ky"]:
            for m in k["mon"]:
                if m["loai"] != "tot_nghiep" and m["ky_khuyen_nghi"] \
                        and thu_tu_ky(k["ma_hoc_ky"], 69) < m["ky_khuyen_nghi"]:
                    assert m["hoc_vuot"], (kb, m["ma_hp"])


def test_ra_truong_som_khong_nhieu_ky_hon_cung_so_tin_chi():
    assert lap(kich_ban="ra_truong_som")["so_ky_chinh"] <= lap(kich_ban="gian_tai")["so_ky_chinh"]


# ---------- môn điều kiện (0 TC) ----------
def test_mon_0_tc_khong_som_hon_ky_khuyen_nghi_va_theo_thu_tu():
    k = ky_cua(lap(kich_ban="ra_truong_som"))
    assert k["FL3"] == "20251" and k["FL4"] == "20252"


def test_mon_0_tc_khong_chiem_gioi_han():
    r = lap(tc=12)
    assert all(k["tong_tc"] <= 12 for k in r["cac_ky"] if not k["la_he"])
    assert any(m["so_tc"] == 0 for k in r["cac_ky"] for m in k["mon"])


# ---------- lựa chọn của sinh viên, tốt nghiệp ----------
def test_tot_nghiep_o_ky_cuoi():
    r = lap()
    cuoi = r["cac_ky"][-1]
    assert {"ET4900", "ET3270"} <= {m["ma_hp"] for m in cuoi["mon"]}
    assert r["ky_tot_nghiep"] == cuoi["ma_hoc_ky"]


def test_chon_do_an_nghien_cuu():
    k = ky_cua(lap(lua_chon={**LUA_CHON, "tot_nghiep": "nghien_cuu"}))
    assert "ET4920" in k and "ET4900" not in k


def test_chua_chon_mo_dun_va_bo_tro_thi_nhac():
    r = lap(lua_chon={})
    assert len(r["cho_chon"]) == 2
    assert "M1" not in ky_cua(r) and "BT1" not in ky_cua(r)


def test_doi_mo_dun():
    k = ky_cua(lap(lua_chon={**LUA_CHON, "ma_mo_dun": "MD2"}))
    assert "M2" in k and "M1" not in k


def test_mon_dang_hoc_khong_xep_lai():
    assert "A3" not in ky_cua(lap(dang_hoc={"A3"}))


# ---------- doi_chieu: kế hoạch đã lưu so với điểm hiện tại ----------
from backend.services.planner import doi_chieu  # noqa: E402

KH_LUU = [{"ma_hoc_ky": "20251", "mon": [{"ma_hp": "A3"}, {"ma_hp": "B3"}, {"ma_hp": "FL3"}]},
          {"ma_hoc_ky": "20252", "mon": [{"ma_hp": "A4"}, {"ma_hp": "B4"}]},
          {"ma_hoc_ky": "20253", "mon": [{"ma_hp": "A1"}]}]          # A1: học cải thiện


def tt(r):
    return {m["ma_hp"]: (m["trang_thai"], m["ky_thuc_te"], m["diem_chu"]) for k in r["cac_ky"] for m in k["mon"]}


def lh(ma, ky, diem):
    return {"ma_hp": ma, "ma_hoc_ky": ky, "diem": diem}


def test_doi_chieu_chua_nhap_gi():
    r = doi_chieu(KH_LUU, [lh("A1", "20241", 8.0)], THANG_DIEM)       # điểm cũ trước kế hoạch
    assert set(v[0] for v in tt(r).values()) == {"chua_hoc"}
    assert r["tom_tat"]["nen_lap_lai"] is False and r["tom_tat"]["tong"] == 6


def test_doi_chieu_da_qua_bi_f_dang_hoc():
    ds = [lh("A1", "20241", 8.0), lh("A3", "20251", 8.2), lh("B3", "20251", 2.0), lh("FL3", "20251", None)]
    r = doi_chieu(KH_LUU, ds, THANG_DIEM)
    t = tt(r)
    assert t["A3"] == ("da_qua", "20251", "B+")
    assert t["B3"] == ("bi_f", "20251", "F")
    assert t["FL3"] == ("dang_hoc", "20251", None)
    assert t["A1"][0] == "chua_hoc"                                    # điểm cũ 20241 không tính
    assert r["tom_tat"]["nen_lap_lai"] is True                         # có môn bị F


def test_doi_chieu_hoc_lai_qua_sau_khi_f():
    r = doi_chieu(KH_LUU, [lh("B3", "20251", 2.0), lh("B3", "20252", 7.0)], THANG_DIEM)
    assert tt(r)["B3"] == ("da_qua", "20252", "B")


def test_doi_chieu_bo_lo_mon_ky_da_qua():
    # Đã nhập điểm kỳ 20252 nhưng B3 (dự kiến 20251) chưa học → bỏ lỡ → nên lập lại
    ds = [lh("A3", "20251", 8.0), lh("FL3", "20251", 9.0), lh("A4", "20252", 7.0)]
    r = doi_chieu(KH_LUU, ds, THANG_DIEM)
    assert r["tom_tat"]["bo_lo"] == ["B3", "B4"] and r["tom_tat"]["nen_lap_lai"] is True


def test_doi_chieu_hoc_som_hon_ke_hoach():
    r = doi_chieu(KH_LUU, [lh("A4", "20251", 9.0)], THANG_DIEM)
    assert tt(r)["A4"] == ("da_qua", "20251", "A")


# ---------- gợi ý theo số năm muốn học ----------
from backend.services.planner import ky_sau_so_nam, goi_y_so_nam  # noqa: E402


@pytest.mark.parametrize("so_nam, ky", [(4, "20272"), (3.5, "20271"), (4.5, "20281"), (2, "20252"), (5, "20282")])
def test_ky_sau_so_nam_k69(so_nam, ky):
    assert ky_sau_so_nam(69, so_nam) == ky


def test_goi_y_thu_tu_tu_nhe_den_nang():
    """lap giả: chỉ (ra trường sớm + hè 8 + ≥ 20 TC) mới kịp 20272."""
    da_goi = []

    def lap_gia(kb, tc, he):
        da_goi.append((kb, tc, he))
        kip = kb == "ra_truong_som" and he == 8 and tc >= 20
        return {"ky_tot_nghiep": "20272" if kip else "20282"}

    r = goi_y_so_nam(4, 69, lap_gia, "tuy_chinh", 0)
    assert r["kha_thi"] and (r["kich_ban"], r["tc_moi_ky"], r["tc_ky_he"]) == ("ra_truong_som", 20, 8)
    assert da_goi[0] == ("tuy_chinh", 12, 0)                       # thử cách nhẹ nhất trước


def test_goi_y_khong_kip_tra_moc_som_nhat():
    r = goi_y_so_nam(3, 69, lambda kb, tc, he: {"ky_tot_nghiep": "20272"}, "tuy_chinh", 0)
    assert r["kha_thi"] is False and r["ky_tot_nghiep"] == "20272" and r["so_nam_thuc_te"] == 4
    assert (r["tc_moi_ky"], r["tc_ky_he"]) == (24, 8)


def test_goi_y_du_lau_thi_12_tc_va_bao_som_hon():
    r = goi_y_so_nam(8, 69, lambda kb, tc, he: lap(kich_ban=kb, tc=tc, he=he), "tuy_chinh", 0)
    assert r["kha_thi"] and r["tc_moi_ky"] == 12 and r["som_hon_han"] is True


def test_goi_y_that_nhat_quan():
    for n in (2, 2.5, 3, 4):
        r = goi_y_so_nam(n, 69, lambda kb, tc, he: lap(kich_ban=kb, tc=tc, he=he), "tuy_chinh", 0)
        assert (r["ky_tot_nghiep"] <= r["han"]) is r["kha_thi"], n


# ---------- kỳ hiện tại ----------
from datetime import date  # noqa: E402

from backend.services.planner import ky_hien_tai_theo_ngay, ky_chinh_sau  # noqa: E402


@pytest.mark.parametrize("ngay, ky", [
    (date(2026, 12, 6), "20261"), (date(2027, 1, 15), "20261"), (date(2026, 9, 1), "20261"),
    (date(2027, 2, 1), "20262"), (date(2027, 6, 30), "20262"), (date(2027, 7, 10), "20263"),
    (date(2027, 8, 31), "20263"),
])
def test_ky_hien_tai_theo_ngay(ngay, ky):
    assert ky_hien_tai_theo_ngay(ngay) == ky


@pytest.mark.parametrize("vao, ra", [("20261", "20262"), ("20262", "20271"), ("20263", "20271")])
def test_ky_chinh_sau(vao, ra):
    assert ky_chinh_sau(vao) == ra

"""Unit test cho What-if: dữ liệu tự tạo, KHÔNG cần database.
Chạy: python -m pytest tests/test_what_if.py -v"""
import pytest
from backend.services.what_if import (
    tc_bi_f, bi_ha_bang, xep_loai, du_kien, muc_tieu, can_dat, cai_thien, ke_hoach_ky_toi,
)
from tests.test_gpa_engine import THANG_DIEM, TEST01, kq

XEP_LOAI = [
    {"ten": "Xuất sắc", "thu_bac": 1, "cpa_toi_thieu": 3.6},
    {"ten": "Giỏi", "thu_bac": 2, "cpa_toi_thieu": 3.2},
    {"ten": "Khá", "thu_bac": 3, "cpa_toi_thieu": 2.5},
    {"ten": "Trung bình", "thu_bac": 4, "cpa_toi_thieu": 2.0},
]
TONG_TC, NGUONG = 126, 5.0


def gd(ma_hp, diem, so_tc, tinh_cpa=True):
    return {"ma_hp": ma_hp, "diem": diem, "so_tc": so_tc, "tinh_cpa": tinh_cpa}


# ---------- tc_bi_f ----------
def test_tc_bi_f_test01():
    assert tc_bi_f(TEST01, THANG_DIEM) == 4          # MI1141 F rồi học lại qua: vẫn tính


def test_tc_bi_f_mot_mon_f_hai_lan_tinh_mot_lan():
    ds = [kq("ET2050", "20241", 2.0, 3), kq("ET2050", "20242", 3.0, 3)]
    assert tc_bi_f(ds, THANG_DIEM) == 3


def test_tc_bi_f_bo_mon_khong_tinh_cpa():
    assert tc_bi_f([kq("PE1014", "20241", 1.0, 0, tinh_cpa=False)], THANG_DIEM) == 0


@pytest.mark.parametrize("tc_f, ha", [(6, False), (6.3, False), (7, True)])
def test_bi_ha_bang_nguong(tc_f, ha):
    assert bi_ha_bang(tc_f, TONG_TC, NGUONG) is ha


# ---------- xep_loai ----------
@pytest.mark.parametrize("cpa, ten", [
    (3.6, "Xuất sắc"), (3.59, "Giỏi"), (3.2, "Giỏi"), (2.5, "Khá"),
    (2.0, "Trung bình"), (1.99, None), (None, None),
])
def test_xep_loai_khong_ha(cpa, ten):
    assert xep_loai(cpa, 0, TONG_TC, NGUONG, XEP_LOAI)["xep_loai"] == ten


def test_xep_loai_bi_ha_mot_bac():
    r = xep_loai(3.7, 7, TONG_TC, NGUONG, XEP_LOAI)
    assert r == {"xep_loai": "Giỏi", "bi_ha": True}


def test_xep_loai_trung_binh_khong_ha_them():
    assert xep_loai(2.1, 10, TONG_TC, NGUONG, XEP_LOAI)["xep_loai"] == "Trung bình"


# ---------- du_kien ----------
def test_du_kien_khong_gia_dinh_bang_hien_tai():
    r = du_kien(TEST01, [], THANG_DIEM, TONG_TC, NGUONG, XEP_LOAI)
    assert r["cpa_hien_tai"] == r["cpa_du_kien"] == 3.1
    assert r["tc_tich_luy_du_kien"] == 10


def test_du_kien_mon_moi():
    # (31 + 3.0×3) / 13 = 3.08
    r = du_kien(TEST01, [gd("ET3210", 7.5, 3)], THANG_DIEM, TONG_TC, NGUONG, XEP_LOAI)
    assert r["cpa_du_kien"] == 3.08 and r["tc_tich_luy_du_kien"] == 13


def test_du_kien_cai_thien_lay_diem_cao_hon():
    # PH1111 5.2 (D+ 1.5) → giả định 9.0 (A 4.0): (31 − 3 + 8) / 10 = 3.6
    r = du_kien(TEST01, [gd("PH1111", 9.0, 2)], THANG_DIEM, TONG_TC, NGUONG, XEP_LOAI)
    assert r["cpa_du_kien"] == 3.6


def test_du_kien_gia_dinh_thap_hon_khong_doi():
    r = du_kien(TEST01, [gd("MI1111", 5.0, 4)], THANG_DIEM, TONG_TC, NGUONG, XEP_LOAI)
    assert r["cpa_du_kien"] == 3.1


def test_du_kien_gia_dinh_f_tinh_vao_tc_bi_f():
    r = du_kien(TEST01, [gd("ET2050", 2.0, 3)], THANG_DIEM, TONG_TC, NGUONG, XEP_LOAI)
    assert r["tc_bi_f"] == 7 and r["bi_ha"] is True


def test_du_kien_khong_sua_danh_sach_goc():
    goc = list(TEST01)
    du_kien(TEST01, [gd("ET3210", 8.0, 3)], THANG_DIEM, TONG_TC, NGUONG, XEP_LOAI)
    assert TEST01 == goc


# ---------- muc_tieu ----------
def test_muc_tieu_test01():
    r = muc_tieu(TEST01, THANG_DIEM, TONG_TC, NGUONG, XEP_LOAI)
    assert (r["tc_da_qua"], r["tc_con_lai"], r["bi_ha"]) == (10, 116, False)
    can = {m["xep_loai"]: m["tb_can_dat"] for m in r["cac_muc"]}
    assert can == {"Xuất sắc": 3.64, "Giỏi": 3.21, "Khá": 2.45, "Trung bình": 1.91}
    assert all(m["kha_thi"] for m in r["cac_muc"])


def test_muc_tieu_diem_chu_tuong_ung():
    r = muc_tieu(TEST01, THANG_DIEM, TONG_TC, NGUONG, XEP_LOAI)
    chu = {m["xep_loai"]: m["diem_chu_tuong_ung"] for m in r["cac_muc"]}
    assert chu == {"Xuất sắc": "A", "Giỏi": "B+", "Khá": "C+", "Trung bình": "C"}


def test_muc_tieu_khong_the_dat():
    # 60 TC đã qua, toàn D (1.0): Xuất sắc cần (453.6 − 60) / 66 = 5.96 > 4
    ds = [kq(f"M{i}", "20241", 4.5, 3) for i in range(20)]
    r = muc_tieu(ds, THANG_DIEM, TONG_TC, NGUONG, XEP_LOAI)
    xs = r["cac_muc"][0]
    assert xs["tb_can_dat"] == 5.96 and xs["kha_thi"] is False
    assert xs["diem_chu_tuong_ung"] is None


def test_muc_tieu_bi_ha_phai_dat_bac_tren():
    ds = TEST01 + [kq("ET2050", "20241", 2.0, 3)]     # tc F = 7 > 6.3
    r = muc_tieu(ds, THANG_DIEM, TONG_TC, NGUONG, XEP_LOAI)
    assert r["bi_ha"] is True
    xs, gioi = r["cac_muc"][0], r["cac_muc"][1]
    assert xs["cpa_can_dat"] is None and xs["kha_thi"] is False
    assert gioi["cpa_can_dat"] == 3.6


def test_muc_tieu_chua_hoc_gi():
    r = muc_tieu([], THANG_DIEM, TONG_TC, NGUONG, XEP_LOAI)
    assert r["tc_con_lai"] == 126
    assert r["cac_muc"][1]["tb_can_dat"] == 3.2


# ---------- can_dat (hướng 1: học tiếp) ----------
def test_can_dat_cpa_bat_ky():
    # (3.4 × 126 − 31) / 116 = 3.426 → 3.43; mức thấp nhất có hệ 4 ≥ 3.43 là B+ (3.5)
    r = can_dat(TEST01, THANG_DIEM, TONG_TC, 3.4)
    assert r["tb_can_dat"] == 3.43 and r["kha_thi"] is True and r["diem_chu_tuong_ung"] == "B+"


def test_can_dat_khong_the():
    assert can_dat(TEST01, THANG_DIEM, 12, 4.0)["kha_thi"] is False   # 2 TC còn lại cần (48−31)/2 = 8.5


# ---------- cai_thien (hướng 2: học cải thiện) ----------
def test_cai_thien_chon_it_tin_chi_nhat_va_ha_muc_vua_du():
    # 3.2 × 10 − 31 = cần +1 điểm·TC. PH1111 (2 TC, D+ 1.5) lên C (2.0) được +1 → vừa đủ;
    # không cần MI1141 (4 TC), cũng không bắt lên B+
    r = cai_thien(TEST01, THANG_DIEM, 3.2, 3.5)
    assert r["kha_thi"] and r["tc_hoc_lai"] == 2
    assert [(m["ma_hp"], m["chu_hien_tai"], m["chu_can_dat"], m["diem_he_10_toi_thieu"])
            for m in r["cac_mon"]] == [("PH1111", "D+", "C", 5.5)]
    assert r["cpa_sau"] == 3.2


def test_cai_thien_muc_tieu_le_khong_bi_thieu():
    # 3.21 × 10 = 32.1 → cần +1.1, không phải +1: PH1111 lên C (+1) chưa đủ, phải lên C+ (+2)
    r = cai_thien(TEST01, THANG_DIEM, 3.21, 3.5)
    assert r["cpa_sau"] >= 3.21
    assert [m["chu_can_dat"] for m in r["cac_mon"]] == ["C+"]


def test_cai_thien_da_dat():
    r = cai_thien(TEST01, THANG_DIEM, 3.1, 3.5)
    assert r["da_dat"] is True and r["cac_mon"] == [] and r["tc_hoc_lai"] == 0


def test_cai_thien_khong_du_thi_hoc_lai_het():
    # Tối đa B+: PH1111 lên B+ (+4), MI1141 lên B+ (+2) → (31 + 6) / 10 = 3.7 < 3.9
    r = cai_thien(TEST01, THANG_DIEM, 3.9, 3.5)
    assert r["kha_thi"] is False and r["cpa_sau"] == 3.7
    assert {m["ma_hp"] for m in r["cac_mon"]} == {"PH1111", "MI1141"}
    assert all(m["chu_can_dat"] == "B+" for m in r["cac_mon"])


def test_cai_thien_quy_hoach_dong_hon_tham_lam():
    # Cần +6. X: 3 TC D (+9 khi lên A)  ·  Y: 2 TC D (+6)  ·  Z: 2 TC D (+6)
    # Ít TC nhất đủ +6 là Y (2 TC), không phải X (3 TC) dù X tăng nhiều nhất.
    ds = [kq("X", "20241", 4.5, 3), kq("Y", "20241", 4.5, 2), kq("Z", "20241", 4.5, 2),
          kq("W", "20241", 9.0, 10)]
    tong = 3 * 1 + 2 * 1 + 2 * 1 + 10 * 4                       # 47 / 17 = 2.76
    r = cai_thien(ds, THANG_DIEM, (tong + 6) / 17, 4.0)
    assert r["tc_hoc_lai"] == 2 and len(r["cac_mon"]) == 1


def test_cai_thien_xep_hang():
    r = cai_thien(TEST01, THANG_DIEM, 3.2, 4.0)
    # PH1111 lên A: +2.5×2 = 5 → +0.5;  MI1141 lên A: +1×4 = 4 → +0.4;  MI1111 đã A: không có
    assert [(x["ma_hp"], x["tang"], x["cpa_neu_hoc_lai"]) for x in r["xep_hang"]] == [
        ("PH1111", 0.5, 3.6), ("MI1141", 0.4, 3.5)]


def test_cai_thien_mon_f_duoc_tinh():
    ds = [kq("A1", "20241", 9.0, 4), kq("B1", "20241", 2.0, 2)]   # 16 / 6 = 2.67
    r = cai_thien(ds, THANG_DIEM, 3.0, 3.0)
    # Cần 3.0 × 6 − 16 = +2. B1 F (0) → D (1.0) được +2 → vừa đủ: 18 / 6 = 3.0
    assert [(m["ma_hp"], m["chu_hien_tai"], m["chu_can_dat"]) for m in r["cac_mon"]] == [("B1", "F", "D")]
    assert r["cpa_sau"] == 3.0


def test_cai_thien_chua_co_diem():
    assert cai_thien([], THANG_DIEM, 3.2, 3.5)["co_du_lieu"] is False


# ---------- ke_hoach_ky_toi (kết hợp học tiếp + cải thiện) ----------
def mon(ma, ky, tc, bat_buoc=True, tinh_cpa=True):
    return {"ma_hp": ma, "ten_hp": "Môn " + ma, "ky": ky, "so_tc": tc, "bat_buoc": bat_buoc, "tinh_cpa": tinh_cpa}


CTDT = [mon("MI1111", 1, 4), mon("MI1141", 1, 4), mon("PH1111", 1, 2), mon("ET2000", 1, 2),
        mon("FL1131", 1, 0, tinh_cpa=False), mon("MI1121", 2, 3), mon("PH1122", 2, 4),
        mon("ET2050", 3, 3), mon("ET3000", 5, 2, bat_buoc=False), mon("ET9999", None, 2)]
TQ = [{"ma_hp": "ET2050", "ma_hp_truoc": "PH1122", "loai": "tien_quyet"}]


def kh(ds=TEST01, cpa=3.2, toi_da=3.5, tc=24, ctdt=CTDT, tq=TQ, **kw):
    return ke_hoach_ky_toi(ds, THANG_DIEM, ctdt, tq, cpa, toi_da, tc, **kw)


def test_ke_hoach_chon_mon_moi_dung():
    # Bỏ: môn đã có điểm, FL1131 (không tính CPA), ET3000 (tự chọn), ET9999 (chưa có kỳ),
    # ET2050 (tiên quyết PH1122 chưa qua). Còn: ET2000, MI1121, PH1122
    r = kh()
    assert {m["ma_hp"] for m in r["cac_mon"] if m["loai"] == "moi"} == {"ET2000", "MI1121", "PH1122"}


def test_ke_hoach_dat_muc_tieu_va_kiem_lai_bang_tay():
    r = kh()
    assert r["kha_thi"] and r["cpa_sau"] >= 3.2
    he4 = {x["chu"]: x["he4"] for x in THANG_DIEM}
    tu, mau = 31, 10
    for m in r["cac_mon"]:
        if m["loai"] == "moi":
            tu, mau = tu + he4[m["chu_can_dat"]] * m["so_tc"], mau + m["so_tc"]
        else:
            tu += (he4[m["chu_can_dat"]] - he4[m["chu_hien_tai"]]) * m["so_tc"]
    assert tu / mau >= 3.2 and round(tu / mau, 2) == r["cpa_sau"]


def test_ke_hoach_gioi_han_tin_chi():
    r = kh(tc=5)
    assert r["tc_ke_hoach"] <= 5


def test_ke_hoach_song_hanh_cho_hoc_cung_ky():
    tq = [{"ma_hp": "ET2050", "ma_hp_truoc": "PH1122", "loai": "song_hanh"}]
    assert "ET2050" in {m["ma_hp"] for m in kh(tq=tq)["cac_mon"]}


def test_ke_hoach_hoc_truoc_chi_can_da_hoc():
    # MI1121 học trước MI1141: MI1141 đã học (từng F, nay B) → được
    tq = [{"ma_hp": "MI1121", "ma_hp_truoc": "MI1141", "loai": "hoc_truoc"},
          {"ma_hp": "PH1122", "ma_hp_truoc": "ET2000", "loai": "hoc_truoc"}]   # ET2000 chưa học → không
    moi = {m["ma_hp"] for m in kh(tq=tq)["cac_mon"] if m["loai"] == "moi"}
    assert "MI1121" in moi and "PH1122" not in moi


def test_ke_hoach_mon_dang_f_bat_buoc_hoc_lai():
    ds = TEST01 + [kq("ET2000", "20242", 2.0, 2)]
    r = kh(ds=ds)
    f = [m for m in r["cac_mon"] if m["ma_hp"] == "ET2000"]
    assert f and f[0]["loai"] == "hoc_lai_f" and f[0]["chu_hien_tai"] == "F"


def test_ke_hoach_cai_thien_chi_khi_diem_hien_tai_thap_hon_muc_chung():
    r = kh(cpa=2.5)
    muc = {x["chu"]: x["he4"] for x in THANG_DIEM}
    for m in r["cac_mon"]:
        if m["loai"] == "cai_thien":
            assert muc[m["chu_hien_tai"]] < muc[r["muc_chung"]]
    assert [p["so_mon_cai_thien"] for p in r["so_sanh"]] == [0, 1, 2]


def test_ke_hoach_khong_the_vi_toi_da_thap_hon_muc_tieu():
    r = kh(cpa=4.0, toi_da=3.5)
    assert r["kha_thi"] is False and r["so_ky_them"] is None and r["muc_chung"] is None


def test_ke_hoach_uoc_luong_so_ky_them():
    ds = [kq(f"X{i}", "20241", 4.5, 3) for i in range(10)]        # 30 TC toàn D → CPA 1.0
    r = kh(ds=ds, cpa=3.0, toi_da=4.0, tc=9)
    assert r["kha_thi"] is False and r["so_ky_them"] and r["so_ky_them"] >= 1


def test_ke_hoach_mon_kho_duoc_ha_truoc():
    ctdt = [mon("A1", 1, 3), mon("B1", 1, 3)]
    ds = [kq("C1", "20241", 7.0, 6)]                              # 6 TC B (3.0)
    r = kh(ds=ds, cpa=3.2, toi_da=4.0, ctdt=ctdt, tq=[], do_kho={"A1": "Khó"})
    muc = {x["chu"]: x["he4"] for x in THANG_DIEM}
    can = {m["ma_hp"]: muc[m["chu_can_dat"]] for m in r["cac_mon"]}
    assert can["A1"] <= can["B1"]
    assert {m["ma_hp"]: m["do_kho"] for m in r["cac_mon"]} == {"A1": "Khó", "B1": "Vừa"}


def test_ke_hoach_khong_con_gi_de_hoc():
    ctdt = [mon("MI1111", 1, 4)]
    r = kh(ds=[kq("MI1111", "20241", 9.0, 4)], ctdt=ctdt, cpa=3.5, toi_da=4.0)
    assert r["co_ke_hoach"] is False and r["cac_mon"] == []


def test_ke_hoach_ky_toi_bo_mon_dang_hoc():
    # ET2000 đang học kỳ này → không xếp lại; MI1121 "học trước" ET2000 vẫn được (coi như sắp học xong)
    tq = [{"ma_hp": "MI1121", "ma_hp_truoc": "ET2000", "loai": "hoc_truoc"}]
    moi = {m["ma_hp"] for m in kh(tq=tq, dang_hoc={"ET2000"})["cac_mon"]}
    assert "ET2000" not in moi and "MI1121" in moi


def test_ke_hoach_ky_toi_mon_dang_hoc_lai_khong_goi_y_cai_thien():
    r = kh(cpa=3.9, toi_da=4.0, dang_hoc={"PH1111"})
    assert "PH1111" not in {m["ma_hp"] for m in r["cac_mon"]}

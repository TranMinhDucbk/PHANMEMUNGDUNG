"""Unit test thuật toán xếp TKB (quay lui), dữ liệu lớp tự tạo, KHÔNG cần file thật.
Chạy: python -m pytest tests/test_xep_tkb.py -v"""
import pytest

from backend.services.doc_tkb import doc_gio, doc_tuan
from backend.services.xep_tkb import cac_goi, diem_phuong_an, gop_goi_trung_lich, xep


def buoi(thu, gio, tuan="25-32", phong="D9"):
    bd, kt = doc_gio(gio)
    return {"thu": thu, "bat_dau": bd, "ket_thuc": kt, "tuan": doc_tuan(tuan), "phong": phong}


def lop(ma_lop, ma_hp, loai, *cac_buoi, kem=None, can_tn=False, dk=10, toi_da=50):
    return {"ma_lop": ma_lop, "ma_hp": ma_hp, "ten_hp": "Môn " + ma_hp, "loai": loai, "ma_lop_kem": kem,
            "ghi_chu": "", "can_tn": can_tn, "sl_dk": dk, "sl_max": toi_da, "buoi": list(cac_buoi)}


def mon(*cac_lop):
    return {"ten_hp": "Môn " + cac_lop[0]["ma_hp"], "lop": list(cac_lop)}


SANG, CHIEU, TOI = "0645-0910", "1230-1455", "1745-2010"
MON = {
    # A: 2 lớp LT+BT (thứ 2 sáng / thứ 3 sáng)
    "A": mon(lop("A1", "A", "LT+BT", buoi(2, SANG)), lop("A2", "A", "LT+BT", buoi(3, SANG))),
    # B: LT thứ 2 sáng + BT con (thứ 4 sáng hoặc thứ 2 chiều); thêm 1 LT+BT thứ 3 sáng
    "B": mon(lop("B0", "B", "LT", buoi(2, SANG)),
             lop("B0a", "B", "BT", buoi(4, SANG), kem="B0"), lop("B0b", "B", "BT", buoi(2, CHIEU), kem="B0"),
             lop("B9", "B", "LT+BT", buoi(3, SANG))),
    # C: cần thí nghiệm; lớp TN học vài tuần
    "C": mon(lop("C1", "C", "LT+BT", buoi(2, CHIEU), can_tn=True), lop("C2", "C", "LT+BT", buoi(5, TOI), can_tn=True),
             lop("CT1", "C", "TN", buoi(3, SANG, "26,28")), lop("CT2", "C", "TN", buoi(4, SANG, "27,29"))),
    # D: đồ án, không có lịch
    "D": mon(lop("D1", "D", "ĐA")),
}


def lop_cua(pa):
    return {l["ma_lop"] for l in pa["lop"]}


def co_trung(pa):
    bs = [b for l in pa["lop"] for b in l["buoi"]]
    for i, a in enumerate(bs):
        for b in bs[i + 1:]:
            if a["thu"] == b["thu"] and a["bat_dau"] < b["ket_thuc"] and b["bat_dau"] < a["ket_thuc"] \
                    and set(a["tuan"]) & set(b["tuan"]):
                return True
    return False


# ---------- tạo gói ----------
def test_cac_goi_lt_di_cung_bt():
    chinh, tn = cac_goi(MON["B"]["lop"])
    assert sorted(tuple(l["ma_lop"] for l in g) for g in chinh) == [("B0", "B0a"), ("B0", "B0b"), ("B9",)]
    assert tn == []


def test_cac_goi_tn_tach_rieng():
    chinh, tn = cac_goi(MON["C"]["lop"])
    assert len(chinh) == 2 and [g[0]["ma_lop"] for g in tn] == ["CT1", "CT2"]


def test_gop_goi_cung_gio():
    goi = [[lop("X1", "X", "LT+BT", buoi(2, SANG, phong="P1"))], [lop("X2", "X", "LT+BT", buoi(2, SANG, phong="P2"))],
           [lop("X3", "X", "LT+BT", buoi(3, SANG))]]
    g = gop_goi_trung_lich(goi)
    assert len(g) == 2 and sum(len(x["thay_the"]) for x in g) == 1


def test_diem_ngay_trong_toi():
    d = diem_phuong_an([buoi(2, "0645-0815"), buoi(2, "1230-1400"), buoi(3, TOI)], {3})
    # (bỏ qua, ngày nghỉ phải học, lớp đầy, số ngày, buổi tối, phút trống: 12:30 − 08:15 = 255)
    assert d == (0, 1, 0, 2, 1, 255)


# ---------- xếp ----------
def test_xep_khong_trung_lich_va_du_mon():
    r = xep(MON, ["A", "B", "C", "D"])
    assert r["phuong_an"] and r["da_xet_het"] and r["khong_mo"] == []
    for pa in r["phuong_an"]:
        assert not co_trung(pa) and pa["bo_qua"] == []
        ma = lop_cua(pa)
        assert "D1" in ma and len(ma & {"CT1", "CT2"}) == 1           # có đồ án và đúng 1 lớp TN
        assert ("B0" in ma) == bool(ma & {"B0a", "B0b"})                # LT luôn đi cùng 1 BT


def test_xep_tot_nhat_it_ngay_nhat():
    r = xep(MON, ["A", "B", "C"])
    so_ngay = [pa["diem"]["so_ngay"] for pa in r["phuong_an"]]
    assert so_ngay == sorted(so_ngay)


def test_mon_khong_mo():
    assert xep(MON, ["A", "Z9"])["khong_mo"] == ["Z9"]


def test_gio_ban_bat_buoc_ne():
    r = xep(MON, ["A"], gio_ban=[{"thu": 2, "bat_dau": 400, "ket_thuc": 600}])
    assert all(lop_cua(pa) == {"A2"} for pa in r["phuong_an"])


def test_gio_ban_chan_het_thi_bao():
    r = xep(MON, ["A"], gio_ban=[{"thu": 2, "bat_dau": 0, "ket_thuc": 1440}, {"thu": 3, "bat_dau": 0, "ket_thuc": 1440}])
    assert r["khong_xep_duoc"][0]["ma_hp"] == "A" and r["phuong_an"] == []


def test_ngay_nghi_uu_tien_ne():
    tot = xep(MON, ["A"], ngay_nghi={2})["phuong_an"][0]
    assert lop_cua(tot) == {"A2"} and tot["diem"]["ngay_nghi_phai_hoc"] == 0


def test_ngay_nghi_khong_ne_duoc_van_xep_va_bao():
    r = xep({"A": mon(lop("A1", "A", "LT+BT", buoi(2, SANG)))}, ["A"], ngay_nghi={2})
    assert r["phuong_an"][0]["diem"]["ngay_nghi_phai_hoc"] == 1


def test_lop_tu_chon_duoc_giu():
    r = xep(MON, ["A", "B"], co_dinh={"B": ["B0b"]})
    for pa in r["phuong_an"]:
        assert {"B0", "B0b"} <= lop_cua(pa)
        assert next(l for l in pa["lop"] if l["ma_lop"] == "B0b")["co_dinh"] is True


def test_lop_tu_chon_trung_nhau_thi_bo_bot_mon():
    # A1 (thứ 2 sáng) và B0 (thứ 2 sáng) trùng → không có phương án đủ môn → xếp được nhiều môn nhất
    r = xep(MON, ["A", "B"], co_dinh={"A": ["A1"], "B": ["B0"]})
    assert r["phuong_an"] and all(len(pa["bo_qua"]) == 1 for pa in r["phuong_an"])


def test_uu_tien_lop_con_cho():
    m = {"E": mon(lop("E1", "E", "LT+BT", buoi(2, SANG), dk=50, toi_da=50), lop("E2", "E", "LT+BT", buoi(3, SANG)))}
    tot = xep(m, ["E"])["phuong_an"][0]
    assert lop_cua(tot) == {"E2"} and tot["diem"]["lop_day"] == 0


def test_khong_trung_phuong_an():
    r = xep(MON, ["A", "B", "C"], so_phuong_an=10)
    khoa = [tuple(sorted(lop_cua(pa))) for pa in r["phuong_an"]]
    assert len(khoa) == len(set(khoa))


# ---------- môn cần thí nghiệm: phải có ĐỦ lớp chính + lớp TN mới đăng ký được ----------
def test_moi_phuong_an_mon_can_tn_co_ca_lop_chinh_va_tn():
    kq = xep(MON, ["A", "C"])
    for pa in kq["phuong_an"]:
        loai_c = {l["loai"] for l in pa["lop"] if l["ma_hp"] == "C"}
        assert loai_c == {"LT+BT", "TN"}


def test_gio_ban_chan_het_tn_thi_bo_ca_mon():
    # Bận sáng thứ 3 và thứ 4 → cả 2 lớp TN của C đều trùng → C không đăng ký được, KHÔNG giữ lớp LT+BT
    ban = [{"thu": 3, "bat_dau": 0, "ket_thuc": 720}, {"thu": 4, "bat_dau": 0, "ket_thuc": 720}]
    kq = xep(MON, ["A", "C"], gio_ban=ban)
    assert kq["khong_xep_duoc"] == [{"ma_hp": "C", "phan": "thí nghiệm", "ly_do": "mọi lớp đều trùng giờ bận"}]
    assert all(l["ma_hp"] != "C" for pa in kq["phuong_an"] for l in pa["lop"])


def test_tn_trung_lich_mon_khac_thi_bo_ca_mon():
    # E chiếm sáng thứ 3 tuần 26–28 và sáng thứ 4 tuần 27–29 (cố định) → không chen được lớp TN nào của C
    mon_tkb = {**MON, "E": mon(lop("E1", "E", "LT+BT", buoi(3, SANG, "26-28"), buoi(4, SANG, "27-29")))}
    kq = xep(mon_tkb, ["C", "E"])
    pa = kq["phuong_an"][0]
    assert pa["bo_qua"] == ["C"]                                    # bỏ cả môn, ghi tên môn một lần
    assert all(l["ma_hp"] != "C" for l in pa["lop"])                # không còn lớp LT+BT lẻ loi của C
    assert lop_cua(pa) == {"E1"}

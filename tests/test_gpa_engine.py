"""Unit test cho GPA engine: dữ liệu tự tạo, KHÔNG cần database.
Chạy: python -m pytest tests -v"""
import pytest
from backend.services.gpa_engine import quy_doi, diem_tot_nhat, tinh_cpa, tinh_gpa

# Thang điểm HUST (giống bảng thang_diem)
THANG_DIEM = [
    {"chu": c, "tu": tu, "den": den, "he4": he4, "qua_mon": qua}
    for c, tu, den, he4, qua in [
        ("A+", 9.5, 10.0, 4.0, True), ("A", 8.5, 9.4, 4.0, True),
        ("B+", 8.0, 8.4, 3.5, True),  ("B", 7.0, 7.9, 3.0, True),
        ("C+", 6.5, 6.9, 2.5, True),  ("C", 5.5, 6.4, 2.0, True),
        ("D+", 5.0, 5.4, 1.5, True),  ("D", 4.0, 4.9, 1.0, True),
        ("F", 0.0, 3.9, 0.0, False),
    ]
]


def kq(ma_hp, ky, diem, so_tc, tinh_cpa=True):
    """Tạo nhanh một dòng kết quả."""
    return {"ma_hp": ma_hp, "ma_hoc_ky": ky, "diem": diem,
            "so_tc": so_tc, "tinh_cpa": tinh_cpa}


# Bảng điểm giống TEST01 trong tests/du_lieu_mau.sql
TEST01 = [
    kq("MI1111", "20241", 8.7, 4),
    kq("MI1141", "20241", 3.5, 4),
    kq("PE1014", "20241", 9.0, 0, tinh_cpa=False),
    kq("PH1111", "20241", 5.2, 2),
    kq("MI1141", "20242", 7.2, 4),
]


# ---------- quy_doi ----------
@pytest.mark.parametrize("diem, chu", [
    (10.0, "A+"), (9.5, "A+"), (9.4, "A"), (8.0, "B+"), (5.0, "D+"),
    (4.0, "D"), (3.9, "F"), (0.0, "F"),
])
def test_quy_doi_dung_bien(diem, chu):
    assert quy_doi(diem, THANG_DIEM)["chu"] == chu


def test_quy_doi_diem_ngoai_thang_bao_loi():
    with pytest.raises(ValueError):
        quy_doi(11.0, THANG_DIEM)


# ---------- diem_tot_nhat ----------
def test_hoc_lai_lay_diem_cao_nhat():
    ket_qua = diem_tot_nhat(TEST01)
    mi1141 = [x for x in ket_qua if x["ma_hp"] == "MI1141"]
    assert len(mi1141) == 1 and mi1141[0]["diem"] == 7.2


def test_hoc_cai_thien_bi_thap_hon_van_giu_diem_cu():
    ket_qua = diem_tot_nhat([kq("ET2100", "20241", 8.0, 3), kq("ET2100", "20242", 6.0, 3)])
    assert ket_qua[0]["diem"] == 8.0


# ---------- tinh_cpa ----------
def test_cpa_test01():
    assert tinh_cpa(TEST01, THANG_DIEM) == {"cpa": 3.1, "tc_tich_luy": 10}


def test_cpa_khong_tinh_the_chat():
    chi_the_chat = [kq("PE1014", "20241", 9.0, 0, tinh_cpa=False)]
    assert tinh_cpa(chi_the_chat, THANG_DIEM) == {"cpa": None, "tc_tich_luy": 0}


def test_cpa_chua_co_diem():
    assert tinh_cpa([], THANG_DIEM) == {"cpa": None, "tc_tich_luy": 0}


def test_mon_f_khong_cong_tin_chi_tich_luy():
    ket_qua = [kq("MI1111", "20241", 8.7, 4), kq("MI1141", "20241", 2.0, 4)]
    assert tinh_cpa(ket_qua, THANG_DIEM) == {"cpa": 2.0, "tc_tich_luy": 4}


# ---------- tinh_gpa ----------
def test_gpa_ky_co_mon_f_van_tinh_mon_f():
    assert tinh_gpa(TEST01, THANG_DIEM, "20241") == {"ma_hoc_ky": "20241", "gpa": 1.9, "tc_dat": 6}


def test_gpa_ky_hoc_lai():
    assert tinh_gpa(TEST01, THANG_DIEM, "20242") == {"ma_hoc_ky": "20242", "gpa": 3.0, "tc_dat": 4}

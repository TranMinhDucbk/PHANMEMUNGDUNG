"""Test API nhập điểm (form, thêm/sửa, xóa), KHÔNG cần database.
Dùng lại database giả của test_auth_api (tài khoản) và thêm phần giả cho bảng điểm.
Chạy: python -m pytest tests -v"""
from contextlib import nullcontext

import pytest

from backend.repositories import ctdt_repo, ket_qua_repo
from backend.services import ket_qua_service
from tests.test_auth_api import client, db, header  # noqa: F401  (db là fixture)
from tests.test_gpa_engine import THANG_DIEM

# CTĐT giả: (mã, tên, TC, kỳ khuyến nghị, bắt buộc, tính CPA)
MON = [
    ("MI1111", "Giải tích I", 4, 1, True, True),
    ("MI1141", "Đại số", 4, 1, True, True),
    ("ET2000", "Nhập môn ĐTVT", 2, 1, True, True),
    ("PH1111", "Vật lý I", 2, 2, True, True),
    ("PE1014", "Lý luận TDTT", 0, 2, True, False),
    ("ET3000", "Môn bổ trợ", 3, None, False, True),
]
HOC_KY = ["20241", "20242", "20243"]


@pytest.fixture
def bang_diem(db, monkeypatch):
    """Bảng điểm giả: {(mssv, ma_hp, ma_hoc_ky): diem}. TEST01 giống du_lieu_mau.sql."""
    diem = {("TEST01", "MI1111", "20241"): 8.7, ("TEST01", "MI1141", "20241"): 3.5,
            ("TEST01", "MI1141", "20242"): 7.2, ("TEST01", "PH1111", "20241"): 5.2,
            ("TEST01", "PE1014", "20241"): 9.0,
            ("KHAC01", "ET2000", "20241"): 6.0}              # điểm của sinh viên khác
    thong_tin = {m[0]: m for m in MON}

    monkeypatch.setattr(ket_qua_service, "get_connection", lambda: nullcontext())
    monkeypatch.setattr(ctdt_repo, "lay_mon_theo_ctdt", lambda c, mssv: [
        {"ky": k, "ma_hp": ma, "ten_hp": ten, "so_tc": tc, "bat_buoc": bb,
         "ma_nhom": "N", "ten_nhom": "Nhóm", "tinh_cpa": cpa}
        for ma, ten, tc, k, bb, cpa in sorted(MON, key=lambda m: (m[3] is None, m[3] or 0, not m[4], m[0]))])
    monkeypatch.setattr(ctdt_repo, "lay_ma_hp_trong_ctdt", lambda c, mssv: set(thong_tin))
    monkeypatch.setattr(ctdt_repo, "lay_cac_hoc_ky", lambda c: HOC_KY)
    monkeypatch.setattr(ket_qua_repo, "lay_cac_lan_hoc", lambda c, mssv: [
        {"ma_hp": hp, "ma_hoc_ky": ky, "diem": d}
        for (sv, hp, ky), d in sorted(diem.items()) if sv == mssv])
    monkeypatch.setattr(ket_qua_repo, "lay_ket_qua", lambda c, mssv: [
        {"ma_hp": hp, "ma_hoc_ky": ky, "diem": float(d),
         "so_tc": thong_tin[hp][2], "tinh_cpa": thong_tin[hp][5]}
        for (sv, hp, ky), d in diem.items() if sv == mssv and d is not None])
    monkeypatch.setattr(ket_qua_repo, "lay_thang_diem", lambda c, mssv: THANG_DIEM)

    def luu(c, mssv, hp, ky, d):
        diem[(mssv, hp, ky)] = d
    monkeypatch.setattr(ket_qua_repo, "luu_diem", luu)

    def xoa(c, mssv, hp, ky):
        return 1 if diem.pop((mssv, hp, ky), "khong_co") != "khong_co" else 0
    monkeypatch.setattr(ket_qua_repo, "xoa_lan_hoc", xoa)

    db.them("test01", "matkhau123", "user", "TEST01")
    db.them("admin", "admin12345", "admin", None)
    return diem


def sv():
    return header("test01", "matkhau123")


def put(ds, h=None):
    return client.put("/api/ket-qua", json={"diem": ds}, headers=sv() if h is None else h)


# ---------- GET /api/ket-qua/form ----------
def test_form_chia_theo_ky(bang_diem):
    r = client.get("/api/ket-qua/form", headers=sv())
    assert r.status_code == 200
    d = r.json()
    assert [k["ky"] for k in d["cac_ky"]] == [1, 2, None]      # môn chưa có kỳ để cuối
    assert d["cac_hoc_ky"] == HOC_KY
    mi1141 = [m for k in d["cac_ky"] for m in k["mon"] if m["ma_hp"] == "MI1141"][0]
    assert mi1141["cac_lan_hoc"] == [{"ma_hoc_ky": "20241", "diem": 3.5},
                                     {"ma_hoc_ky": "20242", "diem": 7.2}]


def test_form_khong_lo_diem_nguoi_khac(bang_diem):
    d = client.get("/api/ket-qua/form", headers=sv()).json()
    et2000 = [m for k in d["cac_ky"] for m in k["mon"] if m["ma_hp"] == "ET2000"][0]
    assert et2000["cac_lan_hoc"] == []                          # điểm của KHAC01 không hiện


@pytest.mark.parametrize("ai, ma", [("admin", 403), (None, 401)])
def test_form_quyen(bang_diem, ai, ma):
    h = {} if ai is None else header("admin", "admin12345")
    assert client.get("/api/ket-qua/form", headers=h).status_code == ma


# ---------- PUT /api/ket-qua ----------
def test_them_moi_va_tinh_lai_cpa(bang_diem):
    r = put([{"ma_hp": "ET2000", "ma_hoc_ky": "20241", "diem": 9.0}])
    assert r.status_code == 200
    assert r.json() == {"them_moi": 1, "cap_nhat": 0, "cpa": 3.25, "tc_tich_luy": 12}


def test_sua_diem_da_co(bang_diem):
    r = put([{"ma_hp": "PH1111", "ma_hoc_ky": "20241", "diem": 6.0}])
    assert r.json()["cap_nhat"] == 1 and r.json()["them_moi"] == 0
    assert bang_diem[("TEST01", "PH1111", "20241")] == 6.0


def test_gui_lai_y_het_van_nhu_nhau(bang_diem):
    du_lieu = [{"ma_hp": "ET2000", "ma_hoc_ky": "20241", "diem": 9.0}]
    put(du_lieu)
    r = put(du_lieu)                                            # PUT idempotent
    assert r.json()["cap_nhat"] == 1 and r.json()["cpa"] == 3.25


def test_hoc_lai_la_dong_moi(bang_diem):
    put([{"ma_hp": "MI1111", "ma_hoc_ky": "20242", "diem": 9.5}])
    assert ("TEST01", "MI1111", "20241") in bang_diem and ("TEST01", "MI1111", "20242") in bang_diem


def test_dang_hoc_diem_null(bang_diem):
    r = put([{"ma_hp": "ET3000", "ma_hoc_ky": "20243", "diem": None}])
    assert r.status_code == 200 and bang_diem[("TEST01", "ET3000", "20243")] is None
    assert r.json()["cpa"] == 3.1                               # môn chưa có điểm không tính


def test_mon_ngoai_ctdt_va_ky_sai_bao_het_loi_khong_luu_gi(bang_diem):
    r = put([{"ma_hp": "XX9999", "ma_hoc_ky": "20241", "diem": 5},
             {"ma_hp": "MI1111", "ma_hoc_ky": "20301", "diem": 5},
             {"ma_hp": "ET2000", "ma_hoc_ky": "20241", "diem": 8}])
    assert r.status_code == 400
    assert len(r.json()["detail"]) == 2                         # gom đủ 2 lỗi
    assert ("TEST01", "ET2000", "20241") not in bang_diem       # dòng đúng cũng không được lưu


@pytest.mark.parametrize("dong", [
    {"ma_hp": "MI1111", "ma_hoc_ky": "20241", "diem": 10.5},
    {"ma_hp": "MI1111", "ma_hoc_ky": "20241", "diem": -1},
    {"ma_hp": "MI1111", "ma_hoc_ky": "20241", "diem": 8.75},
    {"ma_hp": "MI1111", "ma_hoc_ky": "2024", "diem": 8},
    {"ma_hp": "MI1111", "ma_hoc_ky": "20244", "diem": 8},
    {"ma_hp": "", "ma_hoc_ky": "20241", "diem": 8},
])
def test_du_lieu_sai_422(bang_diem, dong):
    assert put([dong]).status_code == 422


def test_trung_mon_ky_trong_mot_lan_gui_422(bang_diem):
    d = {"ma_hp": "MI1111", "ma_hoc_ky": "20241", "diem": 8}
    assert put([d, {**d, "diem": 9}]).status_code == 422


def test_danh_sach_rong_422(bang_diem):
    assert put([]).status_code == 422


def test_khong_nhap_duoc_cho_nguoi_khac(bang_diem):
    """Gửi kèm mssv khác trong body: bị bỏ qua, điểm vẫn ghi cho mssv trong token."""
    client.put("/api/ket-qua", headers=sv(), json={"mssv": "KHAC01", "diem": [
        {"ma_hp": "MI1111", "ma_hoc_ky": "20243", "diem": 1.0}]})
    assert ("KHAC01", "MI1111", "20243") not in bang_diem
    assert ("TEST01", "MI1111", "20243") in bang_diem


def test_admin_khong_nhap_diem(bang_diem):
    r = put([{"ma_hp": "MI1111", "ma_hoc_ky": "20241", "diem": 8}], header("admin", "admin12345"))
    assert r.status_code == 403


# ---------- DELETE /api/ket-qua/{ma_hp}/{ma_hoc_ky} ----------
def test_xoa_va_tinh_lai_cpa(bang_diem):
    put([{"ma_hp": "ET2000", "ma_hoc_ky": "20241", "diem": 9.0}])
    r = client.delete("/api/ket-qua/ET2000/20241", headers=sv())
    assert r.status_code == 200 and r.json()["cpa"] == 3.1 and r.json()["tc_tich_luy"] == 10


def test_xoa_mot_lan_giu_lan_khac(bang_diem):
    client.delete("/api/ket-qua/MI1141/20241", headers=sv())
    assert ("TEST01", "MI1141", "20242") in bang_diem


def test_xoa_khong_co_404(bang_diem):
    assert client.delete("/api/ket-qua/ET2000/20241", headers=sv()).status_code == 404


def test_khong_xoa_duoc_diem_nguoi_khac(bang_diem):
    # KHAC01 có ET2000 kỳ 20241; test01 xóa cùng môn, cùng kỳ → chỉ tìm trong điểm của TEST01
    assert client.delete("/api/ket-qua/ET2000/20241", headers=sv()).status_code == 404
    assert ("KHAC01", "ET2000", "20241") in bang_diem


@pytest.mark.parametrize("ai, ma", [("admin", 403), (None, 401)])
def test_xoa_quyen(bang_diem, ai, ma):
    h = {} if ai is None else header("admin", "admin12345")
    assert client.delete("/api/ket-qua/MI1111/20241", headers=h).status_code == ma

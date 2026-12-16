"""Test API thời khóa biểu (/api/tkb), KHÔNG cần database: repository thay bằng dữ liệu giả.
File TKB tạo trong bộ nhớ (dùng lại tests/test_doc_tkb.py).
Chạy: python -m pytest tests/test_tkb_api.py -v"""
from contextlib import nullcontext

import pytest

from backend.repositories import ctdt_repo, ke_hoach_repo, ket_qua_repo, lich_ban_repo, tkb_da_luu_repo
from backend.services import tkb_service
from tests.test_auth_api import client, db, header  # noqa: F401  (fixture)
from tests.test_doc_tkb import CTDT, dong, tao_csv, tao_xlsx

MON_CTDT = [{"ma_hp": m, "ten_hp": "Môn " + m, "so_tc": 3} for m in sorted(CTDT)]


@pytest.fixture
def tk(db, monkeypatch):
    gio_ban = {}                                            # mssv → [giờ bận]
    monkeypatch.setattr(tkb_service, "get_connection", lambda: nullcontext())
    monkeypatch.setattr(ctdt_repo, "lay_mon_theo_ctdt", lambda c, mssv: MON_CTDT)
    # TEST01 đang học ET2021 ở kỳ 20252 (chưa có điểm); MI1111 đã có điểm
    monkeypatch.setattr(ket_qua_repo, "lay_cac_lan_hoc", lambda c, mssv: [
        {"ma_hp": "ET2021", "ma_hoc_ky": "20252", "diem": None},
        {"ma_hp": "MI1111", "ma_hoc_ky": "20251", "diem": 8.0}] if mssv == "TEST01" else [])
    # Kế hoạch của TEST01 có ET3210 và PH1111 ở kỳ 20252 (PH1111 không có lớp trong file)
    monkeypatch.setattr(ke_hoach_repo, "lay_mon_cua_ky",
                        lambda c, mssv, ky: ["ET3210", "PH1111"] if (mssv, ky) == ("TEST01", "20252") else [])
    monkeypatch.setattr(lich_ban_repo, "lay", lambda c, mssv: list(gio_ban.get(mssv, [])))
    monkeypatch.setattr(lich_ban_repo, "thay_the", lambda c, mssv, ds: gio_ban.__setitem__(mssv, ds))
    # TKB đã lưu: {(mssv, ky): [lop]}
    da_luu = {}
    gio_ban["_tkb"] = da_luu
    monkeypatch.setattr(tkb_da_luu_repo, "lay", lambda c, mssv: [
        {"ma_hoc_ky": ky, "ngay_luu": "2026-12-06T10:00:00", "lop": [{**l, "ten_hp": "Môn " + l["ma_hp"]} for l in ds]}
        for (sv_, ky), ds in sorted(da_luu.items(), reverse=True) if sv_ == mssv])
    monkeypatch.setattr(tkb_da_luu_repo, "thay_the", lambda c, mssv, ky, ds: da_luu.__setitem__((mssv, ky), ds))
    monkeypatch.setattr(tkb_da_luu_repo, "xoa", lambda c, mssv, ky: 1 if da_luu.pop((mssv, ky), None) else 0)
    monkeypatch.setattr(ctdt_repo, "lay_ma_hp_trong_ctdt", lambda c, mssv: set(CTDT))
    monkeypatch.setattr(ke_hoach_repo, "them_hoc_ky_neu_chua_co", lambda c, ky: None)
    db.sinh_vien["KHAC01"] = {"mssv": "KHAC01"}
    db.them("test01", "matkhau123", "user", "TEST01")
    db.them("khac01", "matkhau123", "user", "KHAC01")
    db.them("admin", "admin12345", "admin", None)
    return gio_ban


def sv(ten="test01"):
    return header(ten, "matkhau123")


def tai_len(noi_dung, ten="tkb.xlsx", h=None):
    return client.post("/api/tkb/doc-file", files={"file": (ten, noi_dung)}, headers=h or sv())


# ---------- quyền ----------
def test_chua_dang_nhap_401(tk):
    assert client.get("/api/tkb/gio-ban").status_code == 401
    assert client.post("/api/tkb/xep", json={}).status_code == 401


def test_admin_403(tk):
    h = header("admin", "admin12345")
    assert client.get("/api/tkb/gio-ban", headers=h).status_code == 403
    assert tai_len(tao_xlsx(), h=h).status_code == 403


# ---------- đọc file ----------
def test_doc_file_xlsx(tk):
    r = tai_len(tao_xlsx())
    assert r.status_code == 200
    d = r.json()
    assert d["ky"] == "20252"
    assert set(d["mon"]) == {"ET3210", "MI1111", "ET2021", "ET4900"}
    assert d["bo_qua"] == {"huy": 1, "khac_chuong_trinh": 1, "ngoai_ctdt": 1}
    assert d["mon"]["ET3210"]["so_tc"] == 3
    buoi = d["mon"]["ET2021"]["lop"][0]["buoi"]
    assert buoi[0]["tuan"] == "25-26"                        # tập tuần → chữ gọn để gửi JSON


def test_doc_file_goi_y_dang_hoc_va_ke_hoach(tk):
    d = tai_len(tao_xlsx()).json()
    assert d["goi_y"] == ["ET2021", "ET3210"]                # đang học trước, rồi môn trong kế hoạch
    assert d["goi_y_khong_mo"] == ["PH1111"]                 # có trong kế hoạch nhưng file không có lớp


def test_doc_file_nguoi_khac_khong_co_goi_y(tk):
    d = tai_len(tao_xlsx(), h=sv("khac01")).json()
    assert d["goi_y"] == [] and d["goi_y_khong_mo"] == []


def test_doc_file_csv(tk):
    r = tai_len(tao_csv(), "tkb.csv")
    assert r.status_code == 200 and "MI1111" in r.json()["mon"]


@pytest.mark.parametrize("ten", ["tkb.pdf", "tkb", "tkb.xls"])
def test_doc_file_sai_duoi_400(tk, ten):
    assert tai_len(tao_xlsx(), ten).status_code == 400


def test_doc_file_hong_400(tk):
    r = tai_len(b"khong phai excel", "tkb.xlsx")
    assert r.status_code == 400 and "Excel" in r.json()["detail"]


def test_doc_file_rong_400(tk):
    assert tai_len(b"", "tkb.csv").status_code == 400


def test_doc_file_khong_co_mon_ctdt_400(tk):
    r = tai_len(tao_xlsx([dong("902", "902", "XX9999", "2", "0645-0910")]))
    assert r.status_code == 400 and "CTĐT" in r.json()["detail"]


def test_doc_file_qua_lon_413(tk, monkeypatch):
    monkeypatch.setattr(tkb_service, "KICH_THUOC_TOI_DA", 100)
    assert tai_len(tao_xlsx()).status_code == 413


# ---------- giờ bận ----------
def test_gio_ban_luu_va_lay(tk):
    assert client.get("/api/tkb/gio-ban", headers=sv()).json() == []
    ds = [{"thu": 3, "gio_bat_dau": "13:00", "gio_ket_thuc": "17:00", "ghi_chu": "đi làm"}]
    r = client.put("/api/tkb/gio-ban", json={"gio_ban": ds}, headers=sv())
    assert r.status_code == 200 and r.json() == ds
    assert client.get("/api/tkb/gio-ban", headers=sv()).json() == ds
    assert client.get("/api/tkb/gio-ban", headers=sv("khac01")).json() == []   # không lẫn người khác
    client.put("/api/tkb/gio-ban", json={"gio_ban": []}, headers=sv())         # rỗng = xóa hết
    assert client.get("/api/tkb/gio-ban", headers=sv()).json() == []


@pytest.mark.parametrize("g", [
    {"thu": 1, "gio_bat_dau": "07:00", "gio_ket_thuc": "09:00"},     # thứ sai
    {"thu": 9, "gio_bat_dau": "07:00", "gio_ket_thuc": "09:00"},
    {"thu": 3, "gio_bat_dau": "7:00", "gio_ket_thuc": "09:00"},      # sai dạng HH:MM
    {"thu": 3, "gio_bat_dau": "24:00", "gio_ket_thuc": "09:00"},
    {"thu": 3, "gio_bat_dau": "09:00", "gio_ket_thuc": "09:00"},     # bắt đầu = kết thúc
    {"thu": 3, "gio_bat_dau": "10:00", "gio_ket_thuc": "09:00"},
])
def test_gio_ban_sai_422(tk, g):
    assert client.put("/api/tkb/gio-ban", json={"gio_ban": [g]}, headers=sv()).status_code == 422


def test_gio_ban_qua_nhieu_422(tk):
    ds = [{"thu": 2, "gio_bat_dau": "07:00", "gio_ket_thuc": "08:00"}] * 31
    assert client.put("/api/tkb/gio-ban", json={"gio_ban": ds}, headers=sv()).status_code == 422


# ---------- xếp ----------
def _mon(d, *ma):
    return {m: d["mon"][m] for m in ma}


def test_xep_co_ban(tk):
    d = tai_len(tao_xlsx()).json()
    r = client.post("/api/tkb/xep", json={"mon_tkb": _mon(d, "ET3210", "MI1111", "ET2021"),
                                          "danh_sach_mon": ["ET3210", "MI1111", "ET2021"]}, headers=sv())
    assert r.status_code == 200
    kq = r.json()
    pa = kq["phuong_an"][0]
    assert pa["bo_qua"] == []
    assert {l["ma_hp"] for l in pa["lop"]} == {"ET3210", "MI1111", "ET2021"}
    assert {l["ma_lop"] for l in pa["lop"] if l["ma_hp"] == "MI1111"} == {"200", "201"}   # LT đi kèm BT
    assert kq["gio_ban"] == [] and kq["da_xet_het"]


def test_xep_ne_gio_ban_da_luu(tk):
    d = tai_len(tao_xlsx()).json()
    # Bận chiều thứ 6 → ET3210 phải lấy lớp 101 (thứ 3), không lấy lớp 100 (thứ 6 12:30)
    client.put("/api/tkb/gio-ban", json={"gio_ban": [{"thu": 6, "gio_bat_dau": "12:00", "gio_ket_thuc": "18:00"}]},
               headers=sv())
    kq = client.post("/api/tkb/xep", json={"mon_tkb": _mon(d, "ET3210"), "danh_sach_mon": ["ET3210"]},
                     headers=sv()).json()
    assert kq["gio_ban"][0]["thu"] == 6
    assert all(l["ma_lop"] == "101" for pa in kq["phuong_an"] for l in pa["lop"])


def test_xep_lop_tu_chon(tk):
    d = tai_len(tao_xlsx()).json()
    kq = client.post("/api/tkb/xep", json={"mon_tkb": _mon(d, "ET3210"), "danh_sach_mon": ["ET3210"],
                                           "co_dinh": {"ET3210": ["100"]}}, headers=sv()).json()
    lop = kq["phuong_an"][0]["lop"][0]
    assert lop["ma_lop"] == "100" and lop["co_dinh"]


def test_xep_ngay_nghi(tk):
    d = tai_len(tao_xlsx()).json()
    kq = client.post("/api/tkb/xep", json={"mon_tkb": _mon(d, "ET3210"), "danh_sach_mon": ["ET3210"],
                                           "ngay_nghi": [6, 6]}, headers=sv()).json()
    assert kq["ngay_nghi"] == [6]                             # bỏ trùng
    assert kq["phuong_an"][0]["lop"][0]["ma_lop"] == "101"    # tránh thứ 6


def test_xep_mon_khong_mo(tk):
    d = tai_len(tao_xlsx()).json()
    kq = client.post("/api/tkb/xep", json={"mon_tkb": _mon(d, "ET3210"), "danh_sach_mon": ["ET3210", "PH1111"]},
                     headers=sv()).json()
    assert kq["khong_mo"] == ["PH1111"]


def test_xep_khong_gui_lop_400(tk):
    r = client.post("/api/tkb/xep", json={"mon_tkb": {}, "danh_sach_mon": ["ET3210"]}, headers=sv())
    assert r.status_code == 400


@pytest.mark.parametrize("sua", [
    {"danh_sach_mon": []},                                          # không có môn
    {"danh_sach_mon": [f"M{i}" for i in range(16)]},                # quá 15 môn
    {"ngay_nghi": [1]},                                             # ngày sai
])
def test_xep_du_lieu_sai_422(tk, sua):
    d = tai_len(tao_xlsx()).json()
    vao = {"mon_tkb": _mon(d, "ET3210"), "danh_sach_mon": ["ET3210"], **sua}
    assert client.post("/api/tkb/xep", json=vao, headers=sv()).status_code == 422


def test_xep_tra_tuan_dang_chu(tk):
    d = tai_len(tao_xlsx()).json()
    kq = client.post("/api/tkb/xep", json={"mon_tkb": _mon(d, "ET2021"), "danh_sach_mon": ["ET2021"]}, headers=sv()).json()
    assert kq["phuong_an"][0]["lop"][0]["buoi"][0]["tuan"] == "25-26"


@pytest.mark.parametrize("tuan", ["abc", "25-60"])
def test_xep_tuan_sai_422(tk, tuan):
    d = tai_len(tao_xlsx()).json()
    mon = _mon(d, "ET3210")
    mon["ET3210"]["lop"][0]["buoi"][0]["tuan"] = tuan
    r = client.post("/api/tkb/xep", json={"mon_tkb": mon, "danh_sach_mon": ["ET3210"]}, headers=sv())
    assert r.status_code == 422


def test_phan_hoi_lon_duoc_nen_gzip(tk):
    r = tai_len(tao_xlsx())
    assert r.headers.get("content-encoding") == "gzip"


def test_xep_buoi_sai_422(tk):
    d = tai_len(tao_xlsx()).json()
    mon = _mon(d, "ET3210")
    mon["ET3210"]["lop"][0]["buoi"][0]["ket_thuc"] = 0        # kết thúc trước bắt đầu
    r = client.post("/api/tkb/xep", json={"mon_tkb": mon, "danh_sach_mon": ["ET3210"]}, headers=sv())
    assert r.status_code == 422



# ---------- TKB đã lưu ----------
def _pa_dau(d, *ma):
    kq = client.post("/api/tkb/xep", json={"mon_tkb": _mon(d, *ma), "danh_sach_mon": list(ma)}, headers=sv()).json()
    return [{k: l[k] for k in ("ma_hp", "ma_lop", "loai", "buoi")} for l in kq["phuong_an"][0]["lop"]]


def test_luu_va_lay_tkb(tk):
    d = tai_len(tao_xlsx()).json()
    lop = _pa_dau(d, "ET3210", "MI1111")
    r = client.put("/api/tkb/da-luu/20252", json={"lop": lop}, headers=sv())
    assert r.status_code == 200 and {l["ma_lop"] for l in r.json()["lop"]} == {l["ma_lop"] for l in lop}
    ds = client.get("/api/tkb/da-luu", headers=sv()).json()
    assert [t["ma_hoc_ky"] for t in ds] == ["20252"]
    assert client.get("/api/tkb/da-luu", headers=sv("khac01")).json() == []        # không lẫn người khác


def test_luu_de(tk):
    d = tai_len(tao_xlsx()).json()
    client.put("/api/tkb/da-luu/20252", json={"lop": _pa_dau(d, "ET3210", "MI1111")}, headers=sv())
    client.put("/api/tkb/da-luu/20252", json={"lop": _pa_dau(d, "ET2021")}, headers=sv())
    ds = client.get("/api/tkb/da-luu", headers=sv()).json()
    assert len(ds) == 1 and {l["ma_hp"] for l in ds[0]["lop"]} == {"ET2021"}


def test_luu_mon_ngoai_ctdt_400(tk):
    lop = [{"ma_hp": "XX9999", "ma_lop": "1", "loai": "LT", "buoi": []}]
    r = client.put("/api/tkb/da-luu/20252", json={"lop": lop}, headers=sv())
    assert r.status_code == 400 and "XX9999" in r.json()["detail"]


@pytest.mark.parametrize("ky, lop", [
    ("2025", [{"ma_hp": "ET3210", "ma_lop": "100", "buoi": []}]),                 # mã kỳ sai
    ("20252", []),                                                               # không có lớp
    ("20252", [{"ma_hp": "ET3210", "ma_lop": "100", "buoi": []}] * 2),           # trùng lớp
])
def test_luu_du_lieu_sai_422(tk, ky, lop):
    assert client.put(f"/api/tkb/da-luu/{ky}", json={"lop": lop}, headers=sv()).status_code == 422


def test_xoa_tkb(tk):
    client.put("/api/tkb/da-luu/20252", json={"lop": [{"ma_hp": "ET4900", "ma_lop": "400", "buoi": []}]}, headers=sv())
    assert client.delete("/api/tkb/da-luu/20252", headers=sv()).status_code == 204
    assert client.delete("/api/tkb/da-luu/20252", headers=sv()).status_code == 404
    assert client.get("/api/tkb/da-luu", headers=sv()).json() == []


def test_da_luu_admin_403(tk):
    assert client.get("/api/tkb/da-luu", headers=header("admin", "admin12345")).status_code == 403


def test_doc_file_doi_chieu_tkb_da_luu(tk):
    d = tai_len(tao_xlsx()).json()
    assert d["da_luu"] is None                                      # chưa lưu gì
    lop = _pa_dau(d, "ET3210", "MI1111")                            # ET3210 lớp 100 (T6) hoặc 101; MI1111 200 + 201
    et = next(l for l in lop if l["ma_hp"] == "ET3210")
    et["buoi"][0]["bat_dau"] -= 60                                  # giả vờ lúc lưu lớp này học sớm hơn 1 tiếng
    lop.append({"ma_hp": "ET2021", "ma_lop": "999", "loai": "TT", "buoi": []})   # lớp không còn trong file mới
    client.put("/api/tkb/da-luu/20252", json={"lop": lop}, headers=sv())

    d = tai_len(tao_xlsx()).json()
    dc = {x["ma_lop"]: x["trang_thai"] for x in d["da_luu"]["doi_chieu"]}
    assert dc == {"200": "con", "201": "con", et["ma_lop"]: "doi_lich", "999": "khong_con"}
    assert d["da_luu"]["lop_giu"] == {"ET3210": [et["ma_lop"]], "MI1111": ["200", "201"]}
    assert d["goi_y"][:3] == ["ET3210", "MI1111", "ET2021"]          # môn đã lưu lên đầu gợi ý


def test_doc_file_tkb_ky_khac_khong_doi_chieu(tk):
    client.put("/api/tkb/da-luu/20251", json={"lop": [{"ma_hp": "ET4900", "ma_lop": "400", "buoi": []}]}, headers=sv())
    assert tai_len(tao_xlsx()).json()["da_luu"] is None


def test_xep_lop_tn_mon_khac_422(tk):
    # Lớp TN phải cùng mã môn: nhét lớp TN của ET3210 vào môn MI1111 → 422
    d = tai_len(tao_xlsx()).json()
    mon = _mon(d, "MI1111")
    tn_khac = next(l for l in d["mon"]["ET3210"]["lop"] if l["ma_lop"] == "100")
    mon["MI1111"]["lop"].append({**tn_khac, "loai": "TN"})
    r = client.post("/api/tkb/xep", json={"mon_tkb": mon, "danh_sach_mon": ["MI1111"]}, headers=sv())
    assert r.status_code == 422 and "không phải lớp của môn này" in r.text


# ---------- Bước B: TKB kỳ đang học (tự chọn lớp, không xếp) ----------
@pytest.fixture
def dh(tk, monkeypatch):
    """Bảng ket_qua giả: {(mssv, ma_hp, ky): điểm}. TEST01 đã có MI1111 20252 = 8,0 và ET2021 20252 đang học."""
    kq = {("TEST01", "MI1111", "20252"): 8.0, ("TEST01", "ET2021", "20252"): None}
    monkeypatch.setattr(ket_qua_repo, "them_dang_hoc", lambda c, mssv, ma, ky: kq.setdefault((mssv, ma, ky), None))

    def bo(c, mssv, ma, ky):
        if (mssv, ma, ky) in kq and kq[(mssv, ma, ky)] is None:
            del kq[(mssv, ma, ky)]
            return 1
        return 0
    monkeypatch.setattr(ket_qua_repo, "bo_dang_hoc", bo)
    return kq


def _lop(*ma):
    return [{"ma_hp": m, "ma_lop": f"L{m}", "loai": "LT", "buoi": [{"thu": 2, "bat_dau": 405, "ket_thuc": 525}]} for m in ma]


def test_dang_hoc_luu_tkb_va_them_mon_dang_hoc(dh):
    r = client.put("/api/tkb/dang-hoc/20252", json={"lop": _lop("ET3210", "MI1111")}, headers=sv())
    assert r.status_code == 200
    d = r.json()
    assert d["dang_hoc"] == ["ET3210", "MI1111"] and d["bo_dang_hoc"] == []
    assert dh[("TEST01", "ET3210", "20252")] is None                # thành môn đang học
    assert dh[("TEST01", "MI1111", "20252")] == 8.0                 # đã có điểm: giữ nguyên, không xóa điểm
    assert dh[("TEST01", "ET2021", "20252")] is None                # đang học thêm tay (không trong TKB cũ): giữ
    assert [t["ma_hoc_ky"] for t in client.get("/api/tkb/da-luu", headers=sv()).json()] == ["20252"]


def test_dang_hoc_luu_lai_bo_mon_khong_con(dh):
    client.put("/api/tkb/dang-hoc/20252", json={"lop": _lop("ET3210", "ET2021")}, headers=sv())
    d = client.put("/api/tkb/dang-hoc/20252", json={"lop": _lop("ET3210")}, headers=sv()).json()
    assert d["bo_dang_hoc"] == ["ET2021"] and ("TEST01", "ET2021", "20252") not in dh
    assert ("TEST01", "ET3210", "20252") in dh


def test_dang_hoc_mon_ngoai_ctdt_400_khong_doi_gi(dh):
    truoc = dict(dh)
    r = client.put("/api/tkb/dang-hoc/20252", json={"lop": _lop("XX9999")}, headers=sv())
    assert r.status_code == 400 and dh == truoc


def test_dang_hoc_quyen(dh):
    assert client.put("/api/tkb/dang-hoc/20252", json={"lop": _lop("ET3210")}).status_code == 401
    assert client.put("/api/tkb/dang-hoc/20252", json={"lop": _lop("ET3210")},
                      headers=header("admin", "admin12345")).status_code == 403
    assert client.put("/api/tkb/dang-hoc/2025", json={"lop": _lop("ET3210")}, headers=sv()).status_code == 422

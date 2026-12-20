"""Test API kế hoạch học tập (Planner), KHÔNG cần database: repository thay bằng dữ liệu giả trong bộ nhớ.
Chạy: python -m pytest tests/test_ke_hoach_api.py -v"""
from contextlib import nullcontext
from datetime import datetime

import pytest

from backend.repositories import ctdt_repo, dieu_kien_repo, ke_hoach_repo, ket_qua_repo, mo_hinh_repo
from backend.services import du_bao_service, ke_hoach_service
from tests.test_auth_api import client, db, header  # noqa: F401  (fixture)
from tests.test_gpa_engine import THANG_DIEM
from tests.test_planner import CTDT, DA_HOC, MO_DUN

# Độ khó giả (chặng 6): mọi môn CTĐT thử mức 3 Vừa, môn đầu tiên mức 5 Rất khó
DO_KHO = {m["ma_hp"]: {"muc": 3, "do_tin_cay": "cao"} for m in CTDT}
DO_KHO[CTDT[0]["ma_hp"]] = {"muc": 5, "do_tin_cay": "cao"}


class KeHoachGia:
    """Giả lập bảng ke_hoach, ke_hoach_hoc_phan, sinh_vien.ma_mo_dun, hoc_ky."""

    def __init__(self):
        self.ke_hoach = {}          # ma → {mssv, kich_ban, da_chot, ngay_tao, mon: [(ky, ma_hp)]}
        self.ma_tiep = 1
        self.mo_dun_sv = {"TEST01": None, "KHAC01": None}
        self.hoc_ky = set()
        self.da_tick, self.chung_chi = set(), False

    def tao(self, c, mssv, kich_ban):
        ma = self.ma_tiep
        self.ma_tiep += 1
        self.ke_hoach[ma] = {"mssv": mssv, "kich_ban": kich_ban, "da_chot": False,
                             "ngay_tao": datetime(2026, 12, 1), "mon": []}
        return ma

    def lay(self, c, ma, mssv):
        k = self.ke_hoach.get(ma)
        if k is None or k["mssv"] != mssv:
            return None
        ten = {m["ma_hp"]: m for m in CTDT}
        return {"ma_ke_hoach": ma, "kich_ban": k["kich_ban"], "da_chot": k["da_chot"], "ngay_tao": k["ngay_tao"],
                "mon": [{"ma_hoc_ky": ky, "ma_hp": hp, "ten_hp": ten[hp]["ten_hp"], "so_tc": ten[hp]["so_tc"]}
                        for ky, hp in sorted(k["mon"])]}

    def danh_sach(self, c, mssv):
        return [{"ma_ke_hoach": ma, "kich_ban": k["kich_ban"], "da_chot": k["da_chot"], "ngay_tao": k["ngay_tao"],
                 "so_mon": len(k["mon"]), "tong_tc": 0, "ky_cuoi": max((x[0] for x in k["mon"]), default=None)}
                for ma, k in sorted(self.ke_hoach.items(), reverse=True) if k["mssv"] == mssv]

    def chot(self, c, ma, mssv):
        for m, k in self.ke_hoach.items():
            if k["mssv"] == mssv:
                k["da_chot"] = m == ma

    def xoa(self, c, ma, mssv):
        if self.lay(c, ma, mssv) is None:
            return 0
        del self.ke_hoach[ma]
        return 1


@pytest.fixture
def kh(db, monkeypatch):
    g = KeHoachGia()
    monkeypatch.setattr(ke_hoach_service, "get_connection", lambda: nullcontext())
    monkeypatch.setattr(ctdt_repo, "lay_mon_theo_ctdt", lambda c, mssv: CTDT)
    monkeypatch.setattr(ctdt_repo, "lay_tien_quyet", lambda c, mssv: [])
    monkeypatch.setattr(mo_hinh_repo, "lay_do_kho", lambda c: DO_KHO)
    # Học phần điều kiện (migration 010): mặc định chưa tick gì
    monkeypatch.setattr(dieu_kien_repo, "lay_danh_dau", lambda c, mssv: g.da_tick)
    monkeypatch.setattr(dieu_kien_repo, "lay_chung_chi", lambda c, mssv: g.chung_chi)
    monkeypatch.setattr(dieu_kien_repo, "lay_so_hp_yeu_cau", lambda c, mssv, nhom: None)
    monkeypatch.setattr(ctdt_repo, "lay_quy_che", lambda c, mssv: {"tong_tc": 126, "nguong_pct": 5.0, "bang_xep_loai": []})
    monkeypatch.setattr(du_bao_service, "kha_nang_dat", lambda c, mssv, cpa, ma_mo_dun=None: {"xac_suat": 37, "ma_mo_dun": ma_mo_dun})
    monkeypatch.setattr(ket_qua_repo, "lay_ket_qua", lambda c, mssv: DA_HOC if mssv == "TEST01" else [])
    monkeypatch.setattr(ket_qua_repo, "lay_thang_diem", lambda c, mssv: THANG_DIEM)
    monkeypatch.setattr(ket_qua_repo, "lay_cac_lan_hoc", lambda c, mssv: [
        {"ma_hp": k["ma_hp"], "ma_hoc_ky": k["ma_hoc_ky"], "diem": k["diem"]} for k in DA_HOC] if mssv == "TEST01" else [])
    monkeypatch.setattr(ke_hoach_repo, "lay_mo_dun", lambda c, mssv: [
        {"ma_mo_dun": ma, "ten_mo_dun": "Mô đun " + ma, "mon": mon} for ma, mon in MO_DUN.items()])
    monkeypatch.setattr(ke_hoach_repo, "lay_thong_tin", lambda c, mssv: {"khoa": 69, "ma_mo_dun": g.mo_dun_sv[mssv]})
    monkeypatch.setattr(ke_hoach_repo, "dat_mo_dun", lambda c, mssv, ma: g.mo_dun_sv.__setitem__(mssv, ma))
    monkeypatch.setattr(ke_hoach_repo, "them_hoc_ky_neu_chua_co", lambda c, ma: g.hoc_ky.add(ma))
    monkeypatch.setattr(ke_hoach_repo, "dem_ke_hoach", lambda c, mssv: sum(k["mssv"] == mssv for k in g.ke_hoach.values()))
    monkeypatch.setattr(ke_hoach_repo, "tao_ke_hoach", g.tao)
    monkeypatch.setattr(ke_hoach_repo, "them_mon", lambda c, ma, ky, hp: g.ke_hoach[ma]["mon"].append((ky, hp)))
    monkeypatch.setattr(ke_hoach_repo, "lay_danh_sach", g.danh_sach)
    monkeypatch.setattr(ke_hoach_repo, "lay_ke_hoach", g.lay)
    monkeypatch.setattr(ke_hoach_repo, "chot", g.chot)
    monkeypatch.setattr(ke_hoach_repo, "xoa", g.xoa)
    db.sinh_vien["KHAC01"] = {"mssv": "KHAC01"}
    db.them("test01", "matkhau123", "user", "TEST01")
    db.them("khac01", "matkhau123", "user", "KHAC01")
    db.them("admin", "admin12345", "admin", None)
    return g


def sv(ten="test01"):
    return header(ten, "matkhau123")


# ky_hien_tai cố định để test không phụ thuộc ngày chạy: kỳ hiện tại 20242 → lộ trình bắt đầu 20251
VAO = {"kich_ban": "tuy_chinh", "tc_moi_ky": 12, "tc_ky_he": 0,
       "ma_mo_dun": "MD1", "bo_tro": ["BT1", "BT2", "BT3"], "ky_hien_tai": "20242"}


# ---------- quyền ----------
def test_chua_dang_nhap_401(kh):
    assert client.get("/api/ke-hoach").status_code == 401
    assert client.post("/api/ke-hoach/xem", json=VAO).status_code == 401


def test_admin_403(kh):
    h = header("admin", "admin12345")
    for r in (client.get("/api/ke-hoach", headers=h), client.get("/api/ke-hoach/lua-chon", headers=h),
              client.post("/api/ke-hoach", json=VAO, headers=h)):
        assert r.status_code == 403


# ---------- lựa chọn ----------
def test_lua_chon(kh):
    d = client.get("/api/ke-hoach/lua-chon", headers=sv()).json()
    assert [m["ma_mo_dun"] for m in d["mo_dun"]] == ["MD1", "MD2"]
    assert {b["ma_hp"] for b in d["bo_tro"]} == {"BT1", "BT2", "BT3"}
    assert d["ky_bat_dau_goi_y"] == "20251"                  # TEST01 có điểm tới 20242 → kỳ chính sau đó
    assert (d["tc_toi_thieu_ky_chinh"], d["tc_toi_da_ky_chinh"], d["tc_toi_da_ky_he"]) == (12, 24, 8)
    assert (d["tc_toi_thieu_canh_cao"], d["tc_toi_da_canh_cao"]) == (8, 14)


def test_lua_chon_chua_hoc_gi_bat_dau_sau_ky_hien_tai(kh):
    d = client.get("/api/ke-hoach/lua-chon", params={"ky_hien_tai": "20231"}, headers=sv("khac01")).json()
    assert d["ky_bat_dau_goi_y"] == "20241"                 # không sớm hơn kỳ 1 của khóa 69


def test_lua_chon_chua_hoc_gi_theo_ky_hien_tai(kh):
    """Chưa nhập lần học nào: chỉ khi đó mới tạm theo kỳ hiện tại."""
    d = client.get("/api/ke-hoach/lua-chon", params={"ky_hien_tai": "20261"}, headers=sv("khac01")).json()
    assert d["ky_bat_dau_goi_y"] == "20262"


@pytest.mark.parametrize("hien_tai", ["20261", "20262", "20263", "20241"])
def test_lua_chon_sau_ky_co_diem_gan_nhat(kh, hien_tai):
    """Bước C: có điểm → bắt đầu sau kỳ có điểm gần nhất (20242 → 20251), KHÔNG phụ thuộc kỳ hiện tại / ngày."""
    d = client.get("/api/ke-hoach/lua-chon", params={"ky_hien_tai": hien_tai}, headers=sv()).json()
    assert d["ky_hien_tai"] == hien_tai and d["ky_bat_dau_goi_y"] == "20251"


@pytest.mark.parametrize("ky_cuoi, goi_y", [("20253", "20261"), ("20252", "20261"), ("20261", "20262")])
def test_ky_goi_y_tinh_ca_ky_he(ky_cuoi, goi_y):
    lan = [{"ma_hp": "A1", "ma_hoc_ky": "20241", "diem": 8.0}, {"ma_hp": "A2", "ma_hoc_ky": ky_cuoi, "diem": None}]
    assert ke_hoach_service._ky_goi_y(lan, 69, "20291") == goi_y        # kỳ hiện tại xa hơn cũng không ảnh hưởng


def test_lua_chon_ky_hien_tai_sai_422(kh):
    assert client.get("/api/ke-hoach/lua-chon", params={"ky_hien_tai": "2026"}, headers=sv()).status_code == 422


def test_xem_bat_dau_sau_ky_co_diem_khong_theo_ky_hien_tai(kh):
    """Bước C: TEST01 có điểm tới 20242 → lộ trình từ 20251 dù kỳ hiện tại là 20261."""
    d = client.post("/api/ke-hoach/xem", json={**VAO, "ky_hien_tai": "20261"}, headers=sv()).json()
    assert d["cac_ky"][0]["ma_hoc_ky"] == "20251"


# ---------- xem trước ----------
def test_xem_khong_luu(kh):
    r = client.post("/api/ke-hoach/xem", json=VAO, headers=sv())
    assert r.status_code == 200
    d = r.json()
    assert d["chua_xep"] == [] and d["cho_chon"] == [] and d["cac_ky"][0]["ma_hoc_ky"] == "20251"
    assert kh.ke_hoach == {} and kh.mo_dun_sv["TEST01"] is None


def test_xem_co_do_kho_va_nhan_xet_ky(kh):
    d = client.post("/api/ke-hoach/xem", json=VAO, headers=sv()).json()
    mon = [m for k in d["cac_ky"] for m in k["mon"] if m["so_tc"] > 0]
    assert mon and all(m["do_kho"]["ten"] in ("Vừa", "Rất khó") for m in mon)
    assert all(k["nhan_xet"]["loai"] in ("an_toan", "qua_suc", "qua_de") for k in d["cac_ky"] if "nhan_xet" in k)
    assert "GIẢ LẬP" in d["do_kho"]["ghi_chu"]


def test_chua_train_khong_co_do_kho(kh, monkeypatch):
    monkeypatch.setattr(mo_hinh_repo, "lay_do_kho", lambda c: {})
    d = client.post("/api/ke-hoach/xem", json=VAO, headers=sv()).json()
    assert "do_kho" not in d and all("nhan_xet" not in k for k in d["cac_ky"])


def test_xem_chua_chon_mo_dun_thi_nhac(kh):
    d = client.post("/api/ke-hoach/xem", json={"tc_moi_ky": 12}, headers=sv()).json()
    assert len(d["cho_chon"]) == 2


def test_xem_tu_chon_ky_bat_dau(kh):
    d = client.post("/api/ke-hoach/xem", json={**VAO, "ky_bat_dau": "20262"}, headers=sv()).json()
    assert d["cac_ky"][0]["ma_hoc_ky"] == "20262"


def test_lua_chon_sai_400(kh):
    r = client.post("/api/ke-hoach/xem", json={**VAO, "ma_mo_dun": "MD9", "bo_tro": ["A1"]}, headers=sv())
    assert r.status_code == 400
    assert "MD9" in r.json()["detail"] and "A1" in r.json()["detail"]


@pytest.mark.parametrize("thay", [
    {"tc_moi_ky": 25}, {"tc_moi_ky": 0}, {"tc_moi_ky": 11}, {"tc_ky_he": 9}, {"tc_theo_ky": {"20251": 25}},
    {"tc_theo_ky": {"20253": 9}}, {"tc_theo_ky": {"abc": 3}}, {"kich_ban": "abc"},
    {"bo_tro": ["BT1", "BT1"]}, {"bo_tro": ["BT1", "BT2", "BT3", "BT4"]}, {"ky_bat_dau": "20253"},
    {"tot_nghiep": "khac"},
])
def test_du_lieu_sai_422(kh, thay):
    assert client.post("/api/ke-hoach/xem", json={**VAO, **thay}, headers=sv()).status_code == 422


@pytest.mark.parametrize("thay, ma", [
    ({"canh_cao": True}, 200),
    ({"canh_cao": True, "tc_theo_ky": {"20251": 8}}, 200),
    ({"canh_cao": True, "tc_theo_ky": {"20251": 15}}, 400),       # cảnh cáo: kỳ đầu tối đa 14
    ({"tc_theo_ky": {"20251": 8}}, 400),                          # không cảnh cáo: tối thiểu 12
])
def test_canh_cao_hoc_vu(kh, thay, ma):
    r = client.post("/api/ke-hoach/xem", json={**VAO, "tc_moi_ky": 24, **thay}, headers=sv())
    assert r.status_code == ma
    if ma == 200 and thay.get("canh_cao"):
        dau = r.json()["cac_ky"][0]
        assert dau["toi_da"] <= 14 and dau["tong_tc"] <= 14


# ---------- gợi ý theo số năm ----------
def test_goi_y_so_nam(kh):
    r = client.post("/api/ke-hoach/goi-y-so-nam", json={**VAO, "so_nam": 4}, headers=sv())
    assert r.status_code == 200
    d = r.json()
    assert d["han"] == "20272" and (d["ky_tot_nghiep"] <= d["han"]) is d["kha_thi"]
    assert 12 <= d["tc_moi_ky"] <= 24


def test_goi_y_so_nam_khong_dat_cpa_thi_khong_co_phan_cpa(kh):
    d = client.post("/api/ke-hoach/goi-y-so-nam", json={**VAO, "so_nam": 4}, headers=sv()).json()
    t = d["kha_thi_tong"]
    assert t["cpa"] is None and t["kha_thi"] is d["kha_thi"]


def test_goi_y_so_nam_co_cpa_muc_tieu(kh):
    """TEST01 đã qua A1 8,0 (B+) + A2 7,0 (B): CPA 3,0 cần ≤ toàn A → khả thi về CPA, kèm xác suất ML."""
    d = client.post("/api/ke-hoach/goi-y-so-nam", json={**VAO, "so_nam": 6, "cpa_muc_tieu": 3.0}, headers=sv()).json()
    c = d["kha_thi_tong"]["cpa"]
    assert c["dat_duoc"] and not c["can_hoc_lai"]
    assert c["ml"] == {"xac_suat": 37, "ma_mo_dun": "MD1"}          # truyền mô đun đang chọn trên form
    assert d["kha_thi_tong"]["kha_thi"] is d["kha_thi"]


def test_goi_y_so_nam_cpa_qua_cao_bat_kha_thi(kh):
    """Tổng 126 TC, 8 TC đã qua: muốn CPA 4,0 phải học cải thiện cả 2 môn (8 TC); 4,0 vẫn đạt được (tối đa 4,0)."""
    d = client.post("/api/ke-hoach/goi-y-so-nam", json={**VAO, "so_nam": 6, "cpa_muc_tieu": 4.0}, headers=sv()).json()
    c = d["kha_thi_tong"]["cpa"]
    assert c["tc_hoc_lai"] == 8 and c["dat_duoc"] and c["cpa_toi_da"] == 4.0


def test_goi_y_so_nam_cpa_sai_422(kh):
    r = client.post("/api/ke-hoach/goi-y-so-nam", json={**VAO, "so_nam": 4, "cpa_muc_tieu": 4.5}, headers=sv())
    assert r.status_code == 422


@pytest.mark.parametrize("so_nam", [4.3, 1.5, 9])
def test_goi_y_so_nam_sai_422(kh, so_nam):
    r = client.post("/api/ke-hoach/goi-y-so-nam", json={**VAO, "so_nam": so_nam}, headers=sv())
    assert r.status_code == 422


def test_goi_y_so_nam_admin_403(kh):
    r = client.post("/api/ke-hoach/goi-y-so-nam", json={**VAO, "so_nam": 4}, headers=header("admin", "admin12345"))
    assert r.status_code == 403


# ---------- lưu, xem lại, chốt, xóa ----------
def test_luu_va_xem_lai(kh):
    r = client.post("/api/ke-hoach", json=VAO, headers=sv())
    assert r.status_code == 201
    ma = r.json()["ma_ke_hoach"]
    assert kh.mo_dun_sv["TEST01"] == "MD1"                   # lưu luôn mô đun đã chọn
    assert kh.hoc_ky >= {k["ma_hoc_ky"] for k in r.json()["cac_ky"]}
    ct = client.get(f"/api/ke-hoach/{ma}", headers=sv()).json()
    assert [k["ma_hoc_ky"] for k in ct["cac_ky"]] == [k["ma_hoc_ky"] for k in r.json()["cac_ky"]]
    assert client.get("/api/ke-hoach", headers=sv()).json()[0]["ma_ke_hoach"] == ma


def test_chi_tiet_co_doi_chieu_diem(kh):
    ma = client.post("/api/ke-hoach", json=VAO, headers=sv()).json()["ma_ke_hoach"]
    ct = client.get(f"/api/ke-hoach/{ma}", headers=sv()).json()
    assert ct["tom_tat"]["chua_hoc"] == ct["tom_tat"]["tong"] > 0       # chưa nhập điểm mới nào
    assert all(m["trang_thai"] == "chua_hoc" for k in ct["cac_ky"] for m in k["mon"])
    assert any("do_kho" in m for k in ct["cac_ky"] for m in k["mon"])      # kế hoạch đã lưu cũng có độ khó


def test_khong_xem_duoc_ke_hoach_nguoi_khac(kh):
    ma = client.post("/api/ke-hoach", json=VAO, headers=sv()).json()["ma_ke_hoach"]
    h = sv("khac01")
    assert client.get(f"/api/ke-hoach/{ma}", headers=h).status_code == 404
    assert client.patch(f"/api/ke-hoach/{ma}/chot", headers=h).status_code == 404
    assert client.delete(f"/api/ke-hoach/{ma}", headers=h).status_code == 404
    assert client.get("/api/ke-hoach", headers=h).json() == []


def test_chot_chi_mot_ke_hoach(kh):
    a = client.post("/api/ke-hoach", json=VAO, headers=sv()).json()["ma_ke_hoach"]
    b = client.post("/api/ke-hoach", json={**VAO, "kich_ban": "gian_tai"}, headers=sv()).json()["ma_ke_hoach"]
    client.patch(f"/api/ke-hoach/{a}/chot", headers=sv())
    client.patch(f"/api/ke-hoach/{b}/chot", headers=sv())
    assert {k["ma_ke_hoach"]: k["da_chot"] for k in client.get("/api/ke-hoach", headers=sv()).json()} == {a: False, b: True}


def test_xoa(kh):
    ma = client.post("/api/ke-hoach", json=VAO, headers=sv()).json()["ma_ke_hoach"]
    assert client.delete(f"/api/ke-hoach/{ma}", headers=sv()).status_code == 204
    assert client.delete(f"/api/ke-hoach/{ma}", headers=sv()).status_code == 404


def test_toi_da_10_ke_hoach(kh):
    for _ in range(10):
        assert client.post("/api/ke-hoach", json=VAO, headers=sv()).status_code == 201
    assert client.post("/api/ke-hoach", json=VAO, headers=sv()).status_code == 409

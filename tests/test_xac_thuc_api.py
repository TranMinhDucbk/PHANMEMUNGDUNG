"""Test xác thực email (gửi mã), KHÔNG cần database, KHÔNG gửi mail thật.
Chạy: python -m pytest tests -v"""
import time
from contextlib import nullcontext

import pytest

from backend.core.security import kiem_tra_mat_khau
from backend.repositories import ma_xac_thuc_repo, tai_khoan_repo
from backend.services import auth_service, xac_thuc_service
from backend.services.xac_thuc_service import kiem_tra_ma as KIEM_TRA_MA_THAT
from tests.test_auth_api import DANG_KY, client, db, dang_nhap  # noqa: F401  (db là fixture)

EMAIL = "minh.nn2414250@sis.hust.edu.vn"


class KetNoiGia:
    """Kết nối giả: chỉ đếm số lần commit."""
    def __init__(self):
        self.so_lan_commit = 0

    def commit(self):
        self.so_lan_commit += 1


@pytest.fixture
def hop_thu(db, monkeypatch):
    """Giả lập bảng ma_xac_thuc + hộp thư. Trả về dict để test xem bên trong."""
    ket_noi = KetNoiGia()
    trang_thai = {"ma": [], "thu": [], "ket_noi": ket_noi}

    for module in (xac_thuc_service, auth_service):
        monkeypatch.setattr(module, "get_connection", lambda: nullcontext(ket_noi))
    # File test_auth_api thay kiem_tra_ma bằng hàm giả; ở đây dùng lại hàm THẬT
    monkeypatch.setattr(xac_thuc_service, "kiem_tra_ma", KIEM_TRA_MA_THAT)
    monkeypatch.setattr(tai_khoan_repo, "tim_theo_email", lambda c, e: db.tim(email=e))

    def gan_day(c, email, muc_dich, so_giay):
        return any(m["email"] == email and m["muc_dich"] == muc_dich
                   and time.time() - m["ngay_tao"] < so_giay for m in trang_thai["ma"])
    monkeypatch.setattr(ma_xac_thuc_repo, "co_ma_gui_gan_day", gan_day)

    def tao(c, email, muc_dich, ma_hash, so_phut):
        trang_thai["ma"].append({"ma_id": len(trang_thai["ma"]) + 1, "email": email,
                                 "muc_dich": muc_dich, "ma_hash": ma_hash, "ngay_tao": time.time(),
                                 "het_han": time.time() + so_phut * 60, "so_lan_sai": 0,
                                 "da_dung": False})
        return len(trang_thai["ma"])
    monkeypatch.setattr(ma_xac_thuc_repo, "tao_ma", tao)

    def moi_nhat(c, email, muc_dich):
        cung_loai = [m for m in trang_thai["ma"] if m["email"] == email and m["muc_dich"] == muc_dich]
        if not cung_loai:
            return None
        m = cung_loai[-1]
        return {"ma_id": m["ma_id"], "ma_hash": m["ma_hash"], "con_han": m["het_han"] > time.time(),
                "so_lan_sai": m["so_lan_sai"], "da_dung": m["da_dung"]}
    monkeypatch.setattr(ma_xac_thuc_repo, "lay_ma_moi_nhat", moi_nhat)

    def tang(c, ma_id):
        trang_thai["ma"][ma_id - 1]["so_lan_sai"] += 1
        return trang_thai["ma"][ma_id - 1]["so_lan_sai"]
    monkeypatch.setattr(ma_xac_thuc_repo, "tang_so_lan_sai", tang)
    monkeypatch.setattr(ma_xac_thuc_repo, "danh_dau_da_dung",
                        lambda c, ma_id: trang_thai["ma"][ma_id - 1].__setitem__("da_dung", True))

    def doi(c, ma_tk, chuoi_bam):
        db.tai_khoan[ma_tk]["mat_khau_hash"] = chuoi_bam
    monkeypatch.setattr(tai_khoan_repo, "doi_mat_khau", doi)

    monkeypatch.setattr(xac_thuc_service, "gui_mail",
                        lambda den, tieu_de, noi_dung: trang_thai["thu"].append(
                            {"den": den, "tieu_de": tieu_de, "noi_dung": noi_dung}))
    return trang_thai


def gui(email=EMAIL, muc_dich="dang_ky"):
    return client.post("/api/auth/gui-ma", json={"email": email, "muc_dich": muc_dich})


def lay_ma_trong_thu(thu):
    """Mã nằm ở cuối tiêu đề: '[KTPMUD] Mã xác thực 012345'."""
    return thu["tieu_de"].split()[-1]


# ---------- Gửi mã thành công ----------
def test_gui_ma_dang_ky(hop_thu):
    r = gui()
    assert r.status_code == 200
    assert len(hop_thu["thu"]) == 1 and hop_thu["thu"][0]["den"] == EMAIL
    ma = lay_ma_trong_thu(hop_thu["thu"][0])
    assert len(ma) == 6 and ma.isdigit()
    assert ma in hop_thu["thu"][0]["noi_dung"]


def test_ma_luu_dang_bam(hop_thu):
    gui()
    ma = lay_ma_trong_thu(hop_thu["thu"][0])
    da_luu = hop_thu["ma"][0]["ma_hash"]
    assert da_luu != ma and da_luu.startswith("$2b$")
    assert kiem_tra_mat_khau(ma, da_luu)


def test_ma_6_so_giu_so_0_o_dau(monkeypatch):
    monkeypatch.setattr(xac_thuc_service.secrets, "randbelow", lambda n: 42)
    assert xac_thuc_service.tao_ma_6_so() == "000042"


def test_email_chu_hoa_va_dau_cach_duoc_chuan_hoa(hop_thu):
    gui("  Minh.NN2414250@SIS.HUST.edu.vn ")
    assert hop_thu["thu"][0]["den"] == EMAIL


# ---------- Chặn ----------
@pytest.mark.parametrize("email", ["ai@gmail.com", "a@sis.hust.edu.vn.gia.com"])
def test_sai_duoi_email_400(hop_thu, email):
    assert gui(email).status_code == 400 and hop_thu["thu"] == []


@pytest.mark.parametrize("email", ["khong-co-a-cong", "a b@sis.hust.edu.vn", ""])
def test_email_sai_dinh_dang_422(hop_thu, email):
    assert gui(email).status_code == 422


def test_muc_dich_la_422(hop_thu):
    assert gui(muc_dich="doi_ten").status_code == 422


def test_gui_mail_loi_503(hop_thu, monkeypatch):
    def loi(den, tieu_de, noi_dung):
        raise xac_thuc_service.LoiGuiMail("Mailjet từ chối (401)")
    monkeypatch.setattr(xac_thuc_service, "gui_mail", loi)
    r = gui()
    assert r.status_code == 503 and "Chưa gửi được mail" in r.json()["detail"]
    assert "401" not in r.json()["detail"]                 # lý do kỹ thuật không lộ ra ngoài


def test_gui_lien_tuc_429(hop_thu):
    gui()
    r = gui()
    assert r.status_code == 429 and len(hop_thu["thu"]) == 1


def test_qua_60_giay_gui_lai_duoc(hop_thu):
    gui()
    hop_thu["ma"][0]["ngay_tao"] -= 61          # giả như đã 61 giây trôi qua
    assert gui().status_code == 200 and len(hop_thu["thu"]) == 2


def test_dang_ky_va_quen_mat_khau_tinh_rieng(hop_thu, db):
    db.them("minhnn", "matkhau123", "user", "20241425")
    db.tai_khoan[1]["email"] = "khac@sis.hust.edu.vn"
    gui("khac@sis.hust.edu.vn", "quen_mat_khau")
    assert gui(EMAIL, "dang_ky").status_code == 200      # email khác, mục đích khác: không bị chặn


# ---------- Theo tình trạng tài khoản ----------
def test_dang_ky_email_da_co_tai_khoan_409(hop_thu, db):
    db.them("minhnn", "matkhau123", "user", "20241425")
    db.tai_khoan[1]["email"] = EMAIL
    assert gui().status_code == 409 and hop_thu["thu"] == []


def test_quen_mat_khau_email_co_tai_khoan_gui_ma(hop_thu, db):
    db.them("minhnn", "matkhau123", "user", "20241425")
    db.tai_khoan[1]["email"] = EMAIL
    r = gui(muc_dich="quen_mat_khau")
    assert r.status_code == 200 and len(hop_thu["thu"]) == 1
    assert "đặt lại mật khẩu" in hop_thu["thu"][0]["noi_dung"]


def test_quen_mat_khau_email_khong_co_tai_khoan_khong_lo(hop_thu, db):
    """Email chưa đăng ký: không gửi gì, nhưng trả lời y hệt trường hợp có tài khoản."""
    db.them("minhnn", "matkhau123", "user", "20241425")
    db.tai_khoan[1]["email"] = "co@sis.hust.edu.vn"
    co = gui("co@sis.hust.edu.vn", "quen_mat_khau")
    khong = gui("khong@sis.hust.edu.vn", "quen_mat_khau")
    assert co.status_code == khong.status_code == 200
    assert co.json()["thong_bao"].replace("co@", "X@") == khong.json()["thong_bao"].replace("khong@", "X@")
    assert [t["den"] for t in hop_thu["thu"]] == ["co@sis.hust.edu.vn"]



# ======================================================================
# Bước 4: kiểm tra mã khi đăng ký, đặt lại mật khẩu
# ======================================================================
def dang_ky(ma, email=EMAIL):
    return client.post("/api/auth/dang-ky", json={**DANG_KY, "email": email, "ma": ma})


def ma_vua_gui(hop_thu):
    return lay_ma_trong_thu(hop_thu["thu"][-1])


def ma_sai(ma_dung):
    return f"{(int(ma_dung) + 1) % 1_000_000:06d}"


def test_dang_ky_dung_ma(hop_thu, db):
    gui()
    r = dang_ky(ma_vua_gui(hop_thu))
    assert r.status_code == 201 and r.json()["email"] == EMAIL
    assert dang_nhap("minhnn", "matkhau123").status_code == 200


def test_ma_chi_dung_duoc_mot_lan(hop_thu, db):
    gui()
    ma = ma_vua_gui(hop_thu)
    dang_ky(ma)
    db.tai_khoan.clear()                          # giả như tài khoản bị xóa, thử đăng ký lại
    assert dang_ky(ma).status_code == 400


def test_sai_ma_bao_so_lan_con_lai_va_commit(hop_thu, db):
    gui()
    r = dang_ky(ma_sai(ma_vua_gui(hop_thu)))
    assert r.status_code == 400 and "Còn 4 lần" in r.json()["detail"]
    assert hop_thu["ma"][0]["so_lan_sai"] == 1
    assert hop_thu["ket_noi"].so_lan_commit == 1  # đã commit trước khi báo lỗi
    assert db.tai_khoan == {}


def test_sai_5_lan_ma_bi_huy(hop_thu, db):
    gui()
    ma = ma_vua_gui(hop_thu)
    for _ in range(4):
        dang_ky(ma_sai(ma))
    r5 = dang_ky(ma_sai(ma))
    assert "đã bị hủy" in r5.json()["detail"]
    assert dang_ky(ma).status_code == 400        # mã đúng cũng không dùng được nữa


def test_ma_het_han(hop_thu, db):
    gui()
    hop_thu["ma"][0]["het_han"] = time.time() - 1
    assert dang_ky(ma_vua_gui(hop_thu)).status_code == 400


def test_chua_gui_ma_ma_doan_bua(hop_thu, db):
    assert dang_ky("123456").status_code == 400


def test_chi_ma_moi_nhat_co_hieu_luc(hop_thu, db):
    gui()
    ma_cu = ma_vua_gui(hop_thu)
    hop_thu["ma"][0]["ngay_tao"] -= 61
    gui()
    if ma_vua_gui(hop_thu) != ma_cu:
        assert dang_ky(ma_cu).status_code == 400


def test_dang_ky_email_da_co_tai_khoan_chan_truoc_khi_xet_ma(hop_thu, db):
    db.them("cu", "matkhau123", "user", "TEST01")
    db.tai_khoan[1]["email"] = "khac@sis.hust.edu.vn"
    gui("khac@sis.hust.edu.vn", "quen_mat_khau")
    ma = ma_vua_gui(hop_thu)
    assert dang_ky(ma, "khac@sis.hust.edu.vn").status_code == 409   # email đã có tài khoản


def test_dat_lai_mat_khau(hop_thu, db):
    db.them("minhnn", "matkhau_cu1", "user", "20241425")
    db.tai_khoan[1]["email"] = EMAIL
    gui(muc_dich="quen_mat_khau")
    r = client.post("/api/auth/dat-lai-mat-khau",
                    json={"email": EMAIL, "ma": ma_vua_gui(hop_thu), "mat_khau_moi": "matkhau_moi1"})
    assert r.status_code == 200
    assert dang_nhap("minhnn", "matkhau_moi1").status_code == 200
    assert dang_nhap("minhnn", "matkhau_cu1").status_code == 401


def test_dat_lai_mat_khau_bang_ma_dang_ky_khong_duoc(hop_thu, db):
    gui()                                          # mã mục đích đăng ký
    db.them("minhnn", "matkhau_cu1", "user", "20241425")
    db.tai_khoan[1]["email"] = EMAIL
    r = client.post("/api/auth/dat-lai-mat-khau",
                    json={"email": EMAIL, "ma": ma_vua_gui(hop_thu), "mat_khau_moi": "matkhau_moi1"})
    assert r.status_code == 400
    assert dang_nhap("minhnn", "matkhau_cu1").status_code == 200


def test_dat_lai_mat_khau_ngan_qua_422(hop_thu):
    r = client.post("/api/auth/dat-lai-mat-khau", json={"email": EMAIL, "ma": "123456", "mat_khau_moi": "123"})
    assert r.status_code == 422

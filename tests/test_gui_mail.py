"""Test gửi mail: console in ra màn hình; smtp/api không gửi thật (thay hàm gửi / urlopen bằng hàm giả)."""
import io
import json
import urllib.error

import pytest

from backend.core import config, gui_mail


def test_che_do_console_in_ra_man_hinh(monkeypatch, capsys):
    monkeypatch.setattr(config, "EMAIL_CHE_DO", "console")
    gui_mail.gui_mail("a@sis.hust.edu.vn", "Tiêu đề thử", "Mã của bạn: 654321")
    ra = capsys.readouterr().out          # capsys: bắt những gì print ra màn hình
    assert "a@sis.hust.edu.vn" in ra and "654321" in ra and "KHÔNG gửi thật" in ra


def test_che_do_smtp_goi_ham_gui_that(monkeypatch):
    goi = []
    monkeypatch.setattr(config, "EMAIL_CHE_DO", "smtp")
    monkeypatch.setattr(gui_mail, "_gui_smtp", lambda *a: goi.append(a))
    gui_mail.gui_mail("a@sis.hust.edu.vn", "T", "N")
    assert goi == [("a@sis.hust.edu.vn", "T", "N")]


def test_che_do_api_goi_brevo(monkeypatch):
    goi = []
    monkeypatch.setattr(config, "EMAIL_CHE_DO", "api")
    monkeypatch.setattr(gui_mail, "_gui_brevo", lambda *a: goi.append(a))
    gui_mail.gui_mail("a@sis.hust.edu.vn", "T", "N")
    assert goi == [("a@sis.hust.edu.vn", "T", "N")]


class PhanHoiGia:
    status = 201
    def __enter__(self): return self
    def __exit__(self, *a): return False


@pytest.fixture
def brevo(monkeypatch):
    monkeypatch.setattr(config, "BREVO_API_KEY", "xkeysib-thu")
    monkeypatch.setattr(config, "EMAIL_GUI_TU", "ktpmud.gui@gmail.com")
    monkeypatch.setattr(config, "EMAIL_TEN_GUI", "KTPMUD")
    da_gui = []
    def urlopen_gia(yeu_cau, timeout):
        da_gui.append(yeu_cau)
        return PhanHoiGia()
    monkeypatch.setattr(gui_mail.urllib.request, "urlopen", urlopen_gia)
    return da_gui


def test_brevo_goi_dung_api(brevo):
    gui_mail._gui_brevo("a@sis.hust.edu.vn", "[KTPMUD] Mã xác thực 012345", "Dòng 1\nMã: 012345 <b>")
    yc = brevo[0]
    assert yc.full_url == "https://api.brevo.com/v3/smtp/email" and yc.get_method() == "POST"
    assert yc.get_header("Api-key") == "xkeysib-thu"
    body = json.loads(yc.data)
    assert body["sender"] == {"name": "KTPMUD", "email": "ktpmud.gui@gmail.com"}
    assert body["to"] == [{"email": "a@sis.hust.edu.vn"}] and body["subject"].endswith("012345")
    assert body["textContent"] == "Dòng 1\nMã: 012345 <b>"
    assert body["htmlContent"] == "<p>Dòng 1<br>Mã: 012345 &lt;b&gt;</p>"


def test_brevo_thieu_cau_hinh(brevo, monkeypatch):
    monkeypatch.setattr(config, "BREVO_API_KEY", "")
    with pytest.raises(gui_mail.LoiGuiMail, match="Thiếu"):
        gui_mail._gui_brevo("a@sis.hust.edu.vn", "T", "N")
    assert brevo == []


def test_brevo_tu_choi(brevo, monkeypatch):
    def tu_choi(yeu_cau, timeout):
        raise urllib.error.HTTPError(yeu_cau.full_url, 401, "Unauthorized", {},
                                     io.BytesIO(b'{"message":"Key not found"}'))
    monkeypatch.setattr(gui_mail.urllib.request, "urlopen", tu_choi)
    with pytest.raises(gui_mail.LoiGuiMail, match="401.*Key not found"):
        gui_mail._gui_brevo("a@sis.hust.edu.vn", "T", "N")


def test_brevo_mat_mang(brevo, monkeypatch):
    def mat_mang(yeu_cau, timeout):
        raise urllib.error.URLError("timed out")
    monkeypatch.setattr(gui_mail.urllib.request, "urlopen", mat_mang)
    with pytest.raises(gui_mail.LoiGuiMail, match="Không kết nối"):
        gui_mail._gui_brevo("a@sis.hust.edu.vn", "T", "N")

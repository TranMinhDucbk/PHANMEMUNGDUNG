"""Test gửi mail: console in ra màn hình; smtp/api không gửi thật (thay hàm gửi / urlopen bằng hàm giả)."""
import base64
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


def test_che_do_api_goi_mailjet(monkeypatch):
    goi = []
    monkeypatch.setattr(config, "EMAIL_CHE_DO", "api")
    monkeypatch.setattr(gui_mail, "_gui_mailjet", lambda *a: goi.append(a))
    gui_mail.gui_mail("a@sis.hust.edu.vn", "T", "N")
    assert goi == [("a@sis.hust.edu.vn", "T", "N")]


class PhanHoiGia:
    def __init__(self, body=b'{"Messages":[{"Status":"success"}]}'):
        self.body = body
    def read(self): return self.body
    def __enter__(self): return self
    def __exit__(self, *a): return False


@pytest.fixture
def mailjet(monkeypatch):
    monkeypatch.setattr(config, "MAILJET_API_KEY", "khoa")
    monkeypatch.setattr(config, "MAILJET_SECRET_KEY", "bimat")
    monkeypatch.setattr(config, "EMAIL_GUI_TU", "ktpmud.gui@gmail.com")
    monkeypatch.setattr(config, "EMAIL_TEN_GUI", "KTPMUD")
    da_gui = []
    def urlopen_gia(yeu_cau, timeout):
        da_gui.append(yeu_cau)
        return PhanHoiGia()
    monkeypatch.setattr(gui_mail.urllib.request, "urlopen", urlopen_gia)
    return da_gui


def test_mailjet_goi_dung_api(mailjet):
    gui_mail._gui_mailjet("a@sis.hust.edu.vn", "[KTPMUD] Mã xác thực 012345", "Dòng 1\nMã: 012345 <b>")
    yc = mailjet[0]
    assert yc.full_url == "https://api.mailjet.com/v3.1/send" and yc.get_method() == "POST"
    assert yc.get_header("Authorization") == "Basic " + base64.b64encode(b"khoa:bimat").decode()
    m = json.loads(yc.data)["Messages"][0]
    assert m["From"] == {"Email": "ktpmud.gui@gmail.com", "Name": "KTPMUD"}
    assert m["To"] == [{"Email": "a@sis.hust.edu.vn"}] and m["Subject"].endswith("012345")
    assert m["TextPart"] == "Dòng 1\nMã: 012345 <b>"
    assert m["HTMLPart"] == "<p>Dòng 1<br>Mã: 012345 &lt;b&gt;</p>"


def test_mailjet_thieu_cau_hinh(mailjet, monkeypatch):
    monkeypatch.setattr(config, "MAILJET_SECRET_KEY", "")
    with pytest.raises(gui_mail.LoiGuiMail, match="Thiếu"):
        gui_mail._gui_mailjet("a@sis.hust.edu.vn", "T", "N")
    assert mailjet == []


def test_mailjet_tu_choi(mailjet, monkeypatch):
    def tu_choi(yeu_cau, timeout):
        raise urllib.error.HTTPError(yeu_cau.full_url, 401, "Unauthorized", {},
                                     io.BytesIO(b'{"ErrorMessage":"API key authentication failure"}'))
    monkeypatch.setattr(gui_mail.urllib.request, "urlopen", tu_choi)
    with pytest.raises(gui_mail.LoiGuiMail, match="401.*authentication"):
        gui_mail._gui_mailjet("a@sis.hust.edu.vn", "T", "N")


def test_mailjet_status_loi(mailjet, monkeypatch):
    monkeypatch.setattr(gui_mail.urllib.request, "urlopen",
                        lambda yc, timeout: PhanHoiGia(b'{"Messages":[{"Status":"error"}]}'))
    with pytest.raises(gui_mail.LoiGuiMail, match="không gửi"):
        gui_mail._gui_mailjet("a@sis.hust.edu.vn", "T", "N")


def test_mailjet_mat_mang(mailjet, monkeypatch):
    def mat_mang(yeu_cau, timeout):
        raise urllib.error.URLError("timed out")
    monkeypatch.setattr(gui_mail.urllib.request, "urlopen", mat_mang)
    with pytest.raises(gui_mail.LoiGuiMail, match="Không kết nối"):
        gui_mail._gui_mailjet("a@sis.hust.edu.vn", "T", "N")

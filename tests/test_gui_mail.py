"""Test gửi mail ở chế độ console (không gửi thật)."""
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

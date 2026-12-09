"""Gửi email. Tầng service chỉ gọi gui_mail(...), không cần biết đang in ra màn hình hay gửi thật.

EMAIL_CHE_DO=console (mặc định): in nội dung mail ra cửa sổ chạy uvicorn. Dùng khi phát triển:
    không cần tài khoản mail, không phụ thuộc mạng, xem mã ngay trên cmd.
EMAIL_CHE_DO=smtp: gửi thật qua máy chủ SMTP (cấu hình SMTP_* trong .env).
EMAIL_CHE_DO=api: gửi thật qua API HTTPS của Brevo (BREVO_API_KEY, EMAIL_GUI_TU). Dùng khi deploy trên
    Render gói Free: Render chặn các cổng SMTP (25, 465, 587) nhưng không chặn HTTPS (443).
Gửi thất bại → LoiGuiMail (service đổi thành 503, mã vừa tạo bị ROLLBACK để người dùng gửi lại được ngay).
"""
import html
import json
import smtplib
import urllib.error
import urllib.request
from email.message import EmailMessage

from backend.core import config


BREVO_URL = "https://api.brevo.com/v3/smtp/email"


class LoiGuiMail(Exception):
    """Không gửi được mail (thiếu cấu hình, mạng lỗi, nhà cung cấp từ chối)."""


def gui_mail(den: str, tieu_de: str, noi_dung: str) -> None:
    if config.EMAIL_CHE_DO == "api":
        _gui_brevo(den, tieu_de, noi_dung)
    elif config.EMAIL_CHE_DO == "smtp":
        _gui_smtp(den, tieu_de, noi_dung)
    else:
        _in_ra_man_hinh(den, tieu_de, noi_dung)


def _in_ra_man_hinh(den, tieu_de, noi_dung):
    vach = "=" * 60
    print(f"\n{vach}\n[EMAIL - chế độ console, KHÔNG gửi thật]\nĐến     : {den}\n"
          f"Tiêu đề : {tieu_de}\n{'-' * 60}\n{noi_dung}\n{vach}\n", flush=True)


def _gui_smtp(den, tieu_de, noi_dung):
    thu = EmailMessage()
    thu["From"] = config.EMAIL_GUI_TU
    thu["To"] = den
    thu["Subject"] = tieu_de
    thu.set_content(noi_dung)            # tự mã hóa UTF-8, tiếng Việt hiển thị đúng
    with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=15) as may_chu:
        may_chu.starttls()               # mã hóa đường truyền trước khi gửi mật khẩu
        may_chu.login(config.SMTP_USER, config.SMTP_PASSWORD)
        may_chu.send_message(thu)


def _gui_brevo(den, tieu_de, noi_dung):
    """POST JSON tới Brevo; header api-key; thành công trả 201 + messageId.
    Brevo bắt buộc htmlContent → đổi xuống dòng thành <br> (html.escape để ký tự < > & hiện đúng)."""
    if not config.BREVO_API_KEY or not config.EMAIL_GUI_TU:
        raise LoiGuiMail("Thiếu BREVO_API_KEY hoặc EMAIL_GUI_TU")
    du_lieu = {
        "sender": {"name": config.EMAIL_TEN_GUI, "email": config.EMAIL_GUI_TU},
        "to": [{"email": den}],
        "subject": tieu_de,
        "textContent": noi_dung,
        "htmlContent": "<p>" + html.escape(noi_dung).replace("\n", "<br>") + "</p>",
    }
    yeu_cau = urllib.request.Request(
        BREVO_URL, data=json.dumps(du_lieu).encode("utf-8"), method="POST",
        headers={"api-key": config.BREVO_API_KEY, "content-type": "application/json",
                 "accept": "application/json"})
    try:
        with urllib.request.urlopen(yeu_cau, timeout=15) as phan_hoi:
            if phan_hoi.status not in (200, 201, 202):
                raise LoiGuiMail(f"Brevo trả mã {phan_hoi.status}")
    except urllib.error.HTTPError as loi:      # 400/401/403…: in lý do (không in api-key) để xem trong Logs
        raise LoiGuiMail(f"Brevo từ chối ({loi.code}): {loi.read()[:300].decode('utf-8', 'replace')}")
    except (urllib.error.URLError, TimeoutError) as loi:
        raise LoiGuiMail(f"Không kết nối được Brevo: {loi}")


# Chạy thử: python -m backend.core.gui_mail ban@sis.hust.edu.vn
if __name__ == "__main__":
    import sys
    den = sys.argv[1] if len(sys.argv) > 1 else "thu@sis.hust.edu.vn"
    gui_mail(den, "[KTPMUD] Thử gửi mail",
             "Xin chào,\n\nĐây là mail thử của hệ thống KTPMUD.\nMã xác thực mẫu: 123456")
    print(f"Chế độ hiện tại: {config.EMAIL_CHE_DO}")

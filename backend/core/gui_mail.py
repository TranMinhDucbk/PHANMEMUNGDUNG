"""Gửi email. Tầng service chỉ gọi gui_mail(...), không cần biết đang in ra màn hình hay gửi thật.

EMAIL_CHE_DO=console (mặc định): in nội dung mail ra cửa sổ chạy uvicorn. Dùng khi phát triển:
    không cần tài khoản mail, không phụ thuộc mạng, xem mã ngay trên cmd.
EMAIL_CHE_DO=smtp: gửi thật qua máy chủ SMTP (cấu hình SMTP_* trong .env). Dùng khi deploy.
"""
import smtplib
from email.message import EmailMessage

from backend.core import config


def gui_mail(den: str, tieu_de: str, noi_dung: str) -> None:
    if config.EMAIL_CHE_DO == "smtp":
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


# Chạy thử: python -m backend.core.gui_mail ban@sis.hust.edu.vn
if __name__ == "__main__":
    import sys
    den = sys.argv[1] if len(sys.argv) > 1 else "thu@sis.hust.edu.vn"
    gui_mail(den, "[KTPMUD] Thử gửi mail",
             "Xin chào,\n\nĐây là mail thử của hệ thống KTPMUD.\nMã xác thực mẫu: 123456")
    print(f"Chế độ hiện tại: {config.EMAIL_CHE_DO}")

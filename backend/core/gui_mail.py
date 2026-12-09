"""Gửi email. Tầng service chỉ gọi gui_mail(...), không cần biết đang in ra màn hình hay gửi thật.

EMAIL_CHE_DO=console (mặc định): in nội dung mail ra cửa sổ chạy uvicorn. Dùng khi phát triển:
    không cần tài khoản mail, không phụ thuộc mạng, xem mã ngay trên cmd.
EMAIL_CHE_DO=smtp: gửi thật qua máy chủ SMTP (cấu hình SMTP_* trong .env).
EMAIL_CHE_DO=api: gửi thật qua API HTTPS của Mailjet (MAILJET_API_KEY, MAILJET_SECRET_KEY, EMAIL_GUI_TU). Dùng khi deploy trên
    Render gói Free: Render chặn các cổng SMTP (25, 465, 587) nhưng không chặn HTTPS (443).
Gửi thất bại → LoiGuiMail (service đổi thành 503, mã vừa tạo bị ROLLBACK để người dùng gửi lại được ngay).
"""
import base64
import html
import json
import smtplib
import urllib.error
import urllib.request
from email.message import EmailMessage

from backend.core import config


MAILJET_URL = "https://api.mailjet.com/v3.1/send"


class LoiGuiMail(Exception):
    """Không gửi được mail (thiếu cấu hình, mạng lỗi, nhà cung cấp từ chối)."""


def gui_mail(den: str, tieu_de: str, noi_dung: str) -> None:
    if config.EMAIL_CHE_DO == "api":
        _gui_mailjet(den, tieu_de, noi_dung)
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


def _gui_mailjet(den, tieu_de, noi_dung):
    """POST JSON tới Mailjet Send API v3.1, xác thực Basic (API key : Secret key).
    Thành công: 200 và mọi Messages[].Status == "success". Địa chỉ From phải đã xác thực trên Mailjet."""
    if not config.MAILJET_API_KEY or not config.MAILJET_SECRET_KEY or not config.EMAIL_GUI_TU:
        raise LoiGuiMail("Thiếu MAILJET_API_KEY, MAILJET_SECRET_KEY hoặc EMAIL_GUI_TU")
    du_lieu = {"Messages": [{
        "From": {"Email": config.EMAIL_GUI_TU, "Name": config.EMAIL_TEN_GUI},
        "To": [{"Email": den}],
        "Subject": tieu_de,
        "TextPart": noi_dung,
        "HTMLPart": "<p>" + html.escape(noi_dung).replace("\n", "<br>") + "</p>",
    }]}
    khoa = base64.b64encode(f"{config.MAILJET_API_KEY}:{config.MAILJET_SECRET_KEY}".encode()).decode()
    yeu_cau = urllib.request.Request(
        MAILJET_URL, data=json.dumps(du_lieu).encode("utf-8"), method="POST",
        headers={"Authorization": "Basic " + khoa, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(yeu_cau, timeout=15) as phan_hoi:
            ket_qua = json.loads(phan_hoi.read() or b"{}")
    except urllib.error.HTTPError as loi:      # 400/401…: in lý do (không in khóa) để xem trong Logs
        raise LoiGuiMail(f"Mailjet từ chối ({loi.code}): {loi.read()[:300].decode('utf-8', 'replace')}")
    except (urllib.error.URLError, TimeoutError) as loi:
        raise LoiGuiMail(f"Không kết nối được Mailjet: {loi}")
    trang_thai = [m.get("Status") for m in ket_qua.get("Messages", [])]
    if not trang_thai or any(t != "success" for t in trang_thai):
        raise LoiGuiMail(f"Mailjet không gửi: {json.dumps(ket_qua, ensure_ascii=False)[:300]}")


# Chạy thử: python -m backend.core.gui_mail ban@sis.hust.edu.vn
if __name__ == "__main__":
    import sys
    den = sys.argv[1] if len(sys.argv) > 1 else "thu@sis.hust.edu.vn"
    gui_mail(den, "[KTPMUD] Thử gửi mail",
             "Xin chào,\n\nĐây là mail thử của hệ thống KTPMUD.\nMã xác thực mẫu: 123456")
    print(f"Chế độ hiện tại: {config.EMAIL_CHE_DO}")

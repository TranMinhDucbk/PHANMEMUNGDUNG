"""Đọc cấu hình từ file .env, để mật khẩu không nằm trong code."""
import os
from dotenv import load_dotenv

load_dotenv()  # đọc file .env ở thư mục đang chạy lệnh

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "ktpmud")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
# Khi deploy (Neon, Render…): nhà cung cấp cho MỘT chuỗi kết nối, ví dụ
#   postgresql://user:matkhau@ep-xxx.neon.tech/ktpmud?sslmode=require
# Có DATABASE_URL thì dùng nó và bỏ qua các DB_* ở trên; không có thì dùng DB_* (máy cá nhân).
DATABASE_URL = os.getenv("DATABASE_URL", "")

# Đăng nhập
SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    raise RuntimeError("Thiếu SECRET_KEY trong file .env")
TOKEN_HET_HAN_PHUT = int(os.getenv("TOKEN_HET_HAN_PHUT", "60"))
JWT_THUAT_TOAN = "HS256"


# Email
# console: in mail ra cửa sổ cmd (khi phát triển); smtp: gửi thật (khi deploy)
EMAIL_CHE_DO = os.getenv("EMAIL_CHE_DO", "console")
SMTP_HOST = os.getenv("SMTP_HOST", "")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
EMAIL_GUI_TU = os.getenv("EMAIL_GUI_TU", SMTP_USER)
# api: gửi qua API HTTPS của Mailjet (Render gói Free chặn cổng SMTP 25/465/587 nên không dùng smtp được)
MAILJET_API_KEY = os.getenv("MAILJET_API_KEY", "")
MAILJET_SECRET_KEY = os.getenv("MAILJET_SECRET_KEY", "")
EMAIL_TEN_GUI = os.getenv("EMAIL_TEN_GUI", "KTPMUD")
EMAIL_DUOI_HOP_LE = os.getenv("EMAIL_DUOI_HOP_LE", "@sis.hust.edu.vn")

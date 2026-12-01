"""Tạo tài khoản admin từ dòng lệnh. Không có API đăng ký admin: chỉ ai có quyền
truy cập máy chủ (chạy được lệnh này) mới tạo được admin.

Chạy: python -m backend.scripts.tao_admin <ten_dang_nhap>
"""
import getpass
import re
import sys

from backend.core.database import get_connection
from backend.core.security import bam_mat_khau
from backend.repositories import tai_khoan_repo


def main():
    if len(sys.argv) != 2:
        print("Cách dùng: python -m backend.scripts.tao_admin <ten_dang_nhap>")
        sys.exit(1)
    ten = sys.argv[1]
    if not re.fullmatch(r"[A-Za-z0-9_.]{3,50}", ten):
        print("Tên đăng nhập: 3-50 ký tự, chỉ gồm chữ, số, _ và .")
        sys.exit(1)

    # getpass: gõ mật khẩu không hiện lên màn hình, không lưu vào lịch sử lệnh
    mat_khau = getpass.getpass("Mật khẩu (ít nhất 8 ký tự, gõ sẽ không hiện): ")
    if len(mat_khau) < 8:
        print("Mật khẩu quá ngắn.")
        sys.exit(1)
    if getpass.getpass("Nhập lại mật khẩu: ") != mat_khau:
        print("Hai lần nhập không khớp.")
        sys.exit(1)

    with get_connection() as conn:
        if tai_khoan_repo.tim_theo_ten_dang_nhap(conn, ten):
            print(f"Tên đăng nhập '{ten}' đã tồn tại.")
            sys.exit(1)
        ma = tai_khoan_repo.tao_tai_khoan(conn, ten, bam_mat_khau(mat_khau), "admin", None)
    print(f"Đã tạo admin '{ten}' (ma_tai_khoan = {ma}).")


if __name__ == "__main__":
    main()

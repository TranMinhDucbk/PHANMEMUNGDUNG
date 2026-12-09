"""Service xác thực email: gửi mã 6 số (bước 3), kiểm tra mã (bước 4)."""
import secrets

from backend.core import config
from backend.core.database import get_connection
from backend.core.gui_mail import LoiGuiMail, gui_mail
from backend.core.security import bam_mat_khau, kiem_tra_mat_khau
from backend.repositories import ma_xac_thuc_repo, tai_khoan_repo

SO_PHUT_HIEU_LUC = 10
SO_GIAY_GIUA_HAI_LAN_GUI = 60
SO_LAN_SAI_TOI_DA = 5


class EmailKhongHopLe(Exception):
    """Email không đúng đuôi trường."""


class GuiQuaNhanh(Exception):
    """Gửi mã liên tục, phải chờ."""


class GuiMailThatBai(Exception):
    """Nhà cung cấp mail lỗi (→ 503)."""


class EmailDaCoTaiKhoan(Exception):
    """Đăng ký bằng email đã có tài khoản."""


class MaKhongHopLe(Exception):
    """Mã sai, hết hạn, đã dùng hoặc bị hủy do sai quá nhiều."""


def chuan_hoa_email(email):
    """' Minh.NN@SIS.hust.edu.vn ' → 'minh.nn@sis.hust.edu.vn'."""
    return email.strip().lower()


def tao_ma_6_so():
    """secrets (không phải random): sinh số ngẫu nhiên an toàn, không đoán trước được."""
    return f"{secrets.randbelow(1_000_000):06d}"     # 000000–999999, giữ số 0 ở đầu


def gui_ma(email, muc_dich):
    email = chuan_hoa_email(email)
    if not email.endswith(config.EMAIL_DUOI_HOP_LE):
        raise EmailKhongHopLe(f"Chỉ nhận email có đuôi {config.EMAIL_DUOI_HOP_LE}")

    thong_bao = f"Nếu email hợp lệ, mã xác thực đã được gửi tới {email}. Mã có hiệu lực {SO_PHUT_HIEU_LUC} phút."

    with get_connection() as conn:
        if ma_xac_thuc_repo.co_ma_gui_gan_day(conn, email, muc_dich, SO_GIAY_GIUA_HAI_LAN_GUI):
            raise GuiQuaNhanh(f"Vui lòng chờ {SO_GIAY_GIUA_HAI_LAN_GUI} giây rồi gửi lại")

        tk = tai_khoan_repo.tim_theo_email(conn, email)
        if muc_dich == "dang_ky" and tk is not None:
            raise EmailDaCoTaiKhoan("Email này đã có tài khoản. Dùng chức năng quên mật khẩu nếu cần")
        if muc_dich == "quen_mat_khau" and tk is None:
            # Không gửi gì, nhưng trả lời GIỐNG HỆT trường hợp có tài khoản,
            # để không ai dò được email nào đã đăng ký.
            return {"thong_bao": thong_bao}

        ma = tao_ma_6_so()
        ma_xac_thuc_repo.tao_ma(conn, email, muc_dich, bam_mat_khau(ma), SO_PHUT_HIEU_LUC)

        # Gửi mail TRONG transaction: gửi lỗi → exception → ROLLBACK mã vừa tạo,
        # nên không bị chặn "chờ 60 giây" và bấm gửi lại được ngay.
        viec = "đăng ký tài khoản" if muc_dich == "dang_ky" else "đặt lại mật khẩu"
        try:
            gui_mail(email, f"[KTPMUD] Mã xác thực {ma}",
                     f"Xin chào,\n\nMã xác thực để {viec} KTPMUD của bạn là: {ma}\n"
                     f"Mã có hiệu lực {SO_PHUT_HIEU_LUC} phút và chỉ dùng được một lần.\n\n"
                     f"Nếu bạn không yêu cầu, hãy bỏ qua email này.")
        except LoiGuiMail as loi:
            print(f"[gui_mail] {loi}", flush=True)          # lý do chi tiết chỉ nằm trong Logs
            raise GuiMailThatBai("Chưa gửi được mail. Vui lòng thử lại sau ít phút")
    return {"thong_bao": thong_bao}


def kiem_tra_ma(conn, email, muc_dich, ma):
    """Mã đúng → đánh dấu đã dùng (không dùng lại được). Sai → tăng số lần sai rồi báo lỗi.

    Chú ý: khi sai, phải COMMIT việc tăng số lần sai TRƯỚC khi báo lỗi. Nếu không,
    exception làm khối `with get_connection()` ROLLBACK, số lần sai không bao giờ tăng,
    và kẻ gian đoán mò được vô hạn lần.
    """
    ban_ghi = ma_xac_thuc_repo.lay_ma_moi_nhat(conn, email, muc_dich)
    if (ban_ghi is None or ban_ghi["da_dung"] or not ban_ghi["con_han"]
            or ban_ghi["so_lan_sai"] >= SO_LAN_SAI_TOI_DA):
        raise MaKhongHopLe("Mã không hợp lệ hoặc đã hết hạn. Hãy gửi mã mới")

    if not kiem_tra_mat_khau(ma, ban_ghi["ma_hash"]):
        so_lan_sai = ma_xac_thuc_repo.tang_so_lan_sai(conn, ban_ghi["ma_id"])
        conn.commit()
        con_lai = SO_LAN_SAI_TOI_DA - so_lan_sai
        if con_lai <= 0:
            raise MaKhongHopLe("Nhập sai quá nhiều lần, mã đã bị hủy. Hãy gửi mã mới")
        raise MaKhongHopLe(f"Mã không đúng. Còn {con_lai} lần thử")

    ma_xac_thuc_repo.danh_dau_da_dung(conn, ban_ghi["ma_id"])


def dat_lai_mat_khau(email, ma, mat_khau_moi):
    """Quên mật khẩu: mã đúng → đổi mật khẩu."""
    email = chuan_hoa_email(email)
    with get_connection() as conn:
        kiem_tra_ma(conn, email, "quen_mat_khau", ma)
        tk = tai_khoan_repo.tim_theo_email(conn, email)
        if tk is None:          # hiếm: tài khoản bị xóa sau khi gửi mã
            raise MaKhongHopLe("Mã không hợp lệ hoặc đã hết hạn. Hãy gửi mã mới")
        tai_khoan_repo.doi_mat_khau(conn, tk["ma_tai_khoan"], bam_mat_khau(mat_khau_moi))
    return {"thong_bao": "Đã đặt lại mật khẩu. Hãy đăng nhập bằng mật khẩu mới"}

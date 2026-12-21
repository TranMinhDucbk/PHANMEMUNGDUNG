"""Quản trị mô hình ML (chặng 6 bước 6d): xem chỉ số + nút "Train lại" trên web.

Train lại = `python -m ml.pipeline --khong-sinh` (K-Means độ khó + hồi quy dự đoán điểm) trên dữ liệu ĐANG CÓ
trong database (600 sinh viên GIẢ LẬP + điểm thật người dùng đã nhập). KHÔNG sinh lại dữ liệu giả lập.
Chạy ở LUỒNG NỀN: Render Free chỉ 0,1 CPU, train mất cỡ vài chục giây – vài phút; trả lời ngay (202) rồi trang
quản trị hỏi lại trạng thái mỗi vài giây. Cả 2 mô hình ghi trong MỘT transaction: lỗi giữa chừng thì giữ mô hình cũ.
Trạng thái nằm trong bộ nhớ tiến trình (Render chạy 1 tiến trình); khởi động lại thì mất nhật ký, mô hình vẫn còn.
"""
import threading
import time
from datetime import datetime

from backend.core.database import get_connection
from backend.repositories import mo_hinh_repo

_khoa = threading.Lock()
_trang_thai = {"dang_chay": False, "bat_dau": None, "ket_thuc": None, "giay": None, "loi": None, "nhat_ky": []}


class DangChay(Exception):
    """Đang train rồi (→ 409)."""


def _tom_tat(mh):
    """Chỉ số dễ đọc của một mô hình (bỏ tâm cụm, hệ số dài)."""
    ts = mh["tham_so"]
    kq = {k: mh[k] for k in ("ma_mo_hinh", "loai", "thuat_toan", "ngay_huan_luyen", "chi_so_danh_gia")}
    if mh["loai"] == "du_doan_diem":
        cs = ts.get("chi_so", {})
        kq["chi_so"] = {k: cs.get(k) for k in ("mae", "rmse", "do_lech_sv", "do_lech_mon")}
        kq["he_so"] = {k: round(ts[k], 3) for k in ["chan"] + ts.get("dac_trung", []) if k in ts}
    else:
        kq["chi_so"] = {"silhouette": ts.get("silhouette"),
                        "spearman_khao_sat": (ts.get("khao_sat") or {}).get("spearman")}
        kq["cum"] = [{k: c.get(k) for k in ("muc", "so_mon", "diem_tb", "ti_le_a", "ti_le_kem")}
                     for c in ts.get("cum", [])]
    return kq


def thong_tin():
    with get_connection() as conn:
        cac = mo_hinh_repo.lay_cac_mo_hinh(conn)
        du_lieu = mo_hinh_repo.dem_du_lieu(conn)
    return {"mo_hinh": [_tom_tat(m) for m in cac], "du_lieu": du_lieu,
            "trang_thai": {**_trang_thai, "nhat_ky": list(_trang_thai["nhat_ky"])}}


def _chay():
    from ml import do_kho, du_doan_diem          # nhập muộn: scikit-learn chỉ nạp khi train
    from ml.doc_khao_sat import FILE_RA
    import os
    log = _trang_thai["nhat_ky"]
    bat_dau = time.time()
    try:
        with get_connection() as conn:          # một transaction cho cả 2 mô hình
            log.append("Bước 4: K-Means độ khó…")
            kq = do_kho.chay(conn, FILE_RA if os.path.exists(FILE_RA) else None, in_ra=log.append)
            do_kho.luu(conn, kq)
            log.append("Bước 5: hồi quy dự đoán điểm…")
            _, kq_dd, ts = du_doan_diem.chay(conn, in_ra=log.append)
            du_doan_diem.luu(conn, kq_dd["Linear Regression"], ts)
        log.append("Xong: đã lưu 2 mô hình.")
    except Exception as e:                       # noqa: BLE001 — báo lỗi lên trang quản trị, giữ mô hình cũ
        _trang_thai["loi"] = f"{type(e).__name__}: {e}"
        log.append("Lỗi, giữ nguyên mô hình cũ: " + _trang_thai["loi"])
    finally:
        _trang_thai.update(dang_chay=False, ket_thuc=datetime.now(), giay=round(time.time() - bat_dau, 1))
        _khoa.release()


def train_lai(chay_nen=True):
    """Bắt đầu train lại. chay_nen=False: chạy luôn trong luồng gọi (dùng cho test)."""
    if not _khoa.acquire(blocking=False):
        raise DangChay("Đang train lại, chờ xong rồi thử lại")
    _trang_thai.update(dang_chay=True, bat_dau=datetime.now(), ket_thuc=None, giay=None, loi=None, nhat_ky=[])
    if chay_nen:
        try:
            threading.Thread(target=_chay, daemon=True).start()
        except Exception:
            _trang_thai.update(dang_chay=False, ket_thuc=datetime.now(), loi="Không khởi tạo được luồng huấn luyện")
            _khoa.release()
            raise
    else:
        _chay()
    return {**_trang_thai, "nhat_ky": list(_trang_thai["nhat_ky"])}

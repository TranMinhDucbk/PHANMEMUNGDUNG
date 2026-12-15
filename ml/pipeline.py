"""Một lệnh chạy cả chặng 6: khảo sát → hiệu chỉnh → sinh dữ liệu GIẢ LẬP → K-Means độ khó → hồi quy dự đoán điểm.

    python -m ml.pipeline                 đủ 5 bước
    python -m ml.pipeline --khong-sinh    chỉ train lại (K-Means + hồi quy) trên dữ liệu đang có trong database
                                          — dùng khi đã có thêm điểm thật, hoặc thêm CTĐT mới

Trỏ vào database nào thì chạy trên database đó: máy cá nhân dùng .env; web thật thì đặt DATABASE_URL = chuỗi Neon
(kết quả lưu trong bảng, Render đọc được ngay, không cần deploy lại).

| Bước | Module | Ghi gì |
|---|---|---|
| 1 Đọc khảo sát | ml.doc_khao_sat | ml/tham_so_khao_sat.json (bỏ qua nếu không có CSV: dùng file JSON đã commit) |
| 2 Hiệu chỉnh | ml.hieu_chinh | ghi đè ml/tham_so_khao_sat.json |
| 3 Sinh dữ liệu | ml.sinh_du_lieu | xóa sinh viên giả cũ, ghi 600 sinh viên GIẢ LẬP (một transaction) |
| 4 Độ khó | ml.do_kho | mo_hinh_ml + do_kho_hoc_phan |
| 5 Dự đoán điểm | ml.du_doan_diem | mo_hinh_ml.tham_so (hệ số) |
"""
import argparse
import glob
import json
import os
import time

from ml import do_kho, du_doan_diem
from ml.doc_khao_sat import FILE_RA, THU_MUC_KHAO_SAT, doc_csv, tao_tham_so, tinh
from ml.sinh_du_lieu import (FILE_THAM_SO, doc_ctdt, doc_tham_so, ghi_vao_db, in_tom_tat, sinh_bang_diem, tom_tat,
                             xoa_du_lieu_gia)


def _tieu_de(so, ten):
    print(f"\n========== Bước {so}: {ten} ==========")


def buoc_khao_sat():
    """Bước 1–2: có CSV → tính lại tham số + hiệu chỉnh; không có → dùng tham_so_khao_sat.json sẵn có."""
    from backend.core.database import get_connection
    from ml.hieu_chinh import hieu_chinh, in_so_sanh
    ds = glob.glob(os.path.join(THU_MUC_KHAO_SAT, "*.csv"))
    if not ds:
        if not os.path.exists(FILE_RA):
            raise SystemExit("Không có CSV khảo sát lẫn ml/tham_so_khao_sat.json")
        print(f"Không có CSV trong {THU_MUC_KHAO_SAT}: dùng {FILE_RA} đã có")
        return doc_tham_so(FILE_RA)
    tieu_de, _, dong = doc_csv(max(ds, key=os.path.getmtime))
    ts = tao_tham_so(tinh(tieu_de, dong), doc_tham_so(FILE_THAM_SO))
    print(f"Đọc khảo sát: {ts['khao_sat']['so_nguoi']} người")
    with get_connection() as conn:
        ctdt = doc_ctdt(conn, ts["ma_ctdt"])
    ts = hieu_chinh(ctdt, ts)
    in_so_sanh(ts["hieu_chinh"])
    with open(FILE_RA, "w", encoding="utf-8") as f:
        json.dump(ts, f, ensure_ascii=False, indent=2)
    return ts


def main():
    p = argparse.ArgumentParser(description="Pipeline ML: khảo sát → giả lập → K-Means → hồi quy")
    p.add_argument("--khong-sinh", action="store_true", help="không đọc khảo sát / sinh lại dữ liệu, chỉ train lại")
    a = p.parse_args()
    from backend.core.database import get_connection
    bat_dau = time.time()

    if not a.khong_sinh:
        _tieu_de("1–2", "Đọc khảo sát + hiệu chỉnh")
        ts = buoc_khao_sat()
        _tieu_de(3, "Sinh dữ liệu GIẢ LẬP")
        with get_connection() as conn:                    # một transaction: lỗi thì không đổi gì
            mon, tq, md, td = doc_ctdt(conn, ts["ma_ctdt"])
            sv, lh = sinh_bang_diem(mon, tq, md, ts)
            in_tom_tat(tom_tat(sv, lh, mon, td), ts)
            da_xoa = xoa_du_lieu_gia(conn)
            ghi_vao_db(conn, sv, lh, ts["ma_ctdt"])
        print(f"Đã xóa {da_xoa} sinh viên giả cũ, ghi {len(sv)} sinh viên / {len(lh)} lần học GIẢ LẬP")

    _tieu_de(4, "K-Means độ khó")
    with get_connection() as conn:
        kq = do_kho.chay(conn, FILE_RA if os.path.exists(FILE_RA) else None)
        do_kho.luu(conn, kq)

    _tieu_de(5, "Hồi quy dự đoán điểm")
    with get_connection() as conn:
        _, kq_dd, ts_dd = du_doan_diem.chay(conn)
        du_doan_diem.luu(conn, kq_dd["Linear Regression"], ts_dd)

    print(f"\nXong pipeline trong {time.time() - bat_dau:.0f} giây. Mô hình: {do_kho.MA_MO_HINH}, "
          f"{du_doan_diem.MA_MO_HINH} (bảng mo_hinh_ml). Mọi số liệu từ dữ liệu GIẢ LẬP.")


if __name__ == "__main__":
    main()

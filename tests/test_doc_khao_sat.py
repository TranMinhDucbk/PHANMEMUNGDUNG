"""Test đọc CSV khảo sát (ml/doc_khao_sat.py) bằng file CSV NHỎ TỰ TẠO (không dùng câu trả lời thật).
Chạy: python -m pytest tests/test_doc_khao_sat.py -v"""
import csv
import io

import pytest

from ml.doc_khao_sat import LoiKhaoSat, doc_csv, tao_tham_so, tinh
from ml.sinh_du_lieu import doc_tham_so, ma_tran_tuong_quan

KHOI = ["Toán (Giải tích…)", "Vật lý (…)", "Lập trình & phần mềm (…)", "Mạch & điện tử (…)", "Tín hiệu & thông tin (…)",
        "Trường - sóng - vô tuyến (…)", "Máy tính - nhúng - mạng (…)", "Lý luận chính trị - pháp luật (…)",
        "Kỹ năng - bổ trợ (…)", "Thực hành - đồ án (…)"]
TIEU_DE = (["Dấu thời gian", "A1. Bạn học ngành nào?", "A4. CPA hiện tại của bạn khoảng bao nhiêu?"]
           + [f"Câu B1. Độ khó? [{k}]" for k in KHOI]
           + [f"Câu C1. Mức của bạn? [{k}]" for k in KHOI]
           + ["Câu D1. Đánh giá độ khó các môn Năm 1–2 [MI1111 Giải tích I]",
              "Câu D2. Đánh giá độ khó các môn Năm 2–3 [ET2050 Lý thuyết mạch]",
              "Câu E1 (Nhóm môn Năm 1–2). Điểm chữ lần học đầu tiên của bạn ở môn này? [MI1111 Giải tích I]",
              "F1. Bạn đã phải học lại (do trượt F) bao nhiêu môn?",
              "F2. Bạn đã học cải thiện bao nhiêu môn?",
              "F3. Học tốt môn trước có giúp bạn học môn sau không?"])


def _dong(i, nganh="ET1 (Điện tử - Viễn thông)"):
    """Người thứ i: khối Trường - sóng khó nhất (5), Kỹ năng dễ nhất (1); tự đánh giá tăng đều theo i
    (mọi khối cùng chiều → tương quan dương)."""
    b1 = ["3 Vừa"] * 10
    b1[5], b1[8] = "5 Rất khó", "1 Rất dễ"
    b1[4] = "Chưa học" if i == 0 else "4 Khó"
    muc = ["1 Yếu", "2 Dưới trung bình", "3 Trung bình", "4 Khá", "5 Giỏi"][i % 5]
    return (["1/1/2026", nganh, ["3.2–3.59", "2.5–3.19"][i % 2]] + b1 + [muc] * 10
            + ["4 Khó", "5 Rất khó", ["A+ / A", "B", "F"][i % 3], ["0", "1"][i % 2], "2", str(1 + i % 5)])


def _csv(dong, tieu_de=TIEU_DE):
    s = io.StringIO()
    w = csv.writer(s)
    w.writerow(tieu_de)
    w.writerows(dong)
    return s.getvalue()


@pytest.fixture
def file_ks(tmp_path):
    p = tmp_path / "ks.csv"
    p.write_text(_csv([_dong(i) for i in range(20)] + [_dong(99, "Ngành khác")]), encoding="utf-8-sig")
    return str(p)


def test_loc_nganh_khac(file_ks):
    _, tat_ca, dong = doc_csv(file_ks)
    assert len(tat_ca) == 21 and len(dong) == 20


def test_tinh_do_kho_va_tuong_quan(file_ks):
    kq = tinh(*doc_csv(file_ks)[::2])
    assert kq["do_kho_khoi"]["TRUONG_SONG"] == {"tb": 5.0, "n": 20}
    assert kq["do_kho_khoi"]["KY_NANG"]["tb"] == 1.0
    assert kq["do_kho_khoi"]["TIN_HIEU"]["n"] == 19                 # "Chưa học" không tính
    assert len(kq["tuong_quan"]) == 45 and all(x["r"] == 1.0 for x in kq["tuong_quan"])
    assert kq["do_kho_mon"]["ET2050"]["tb"] == 5.0
    e1 = kq["diem_lan_dau"]["MI1111"]
    assert e1["n"] == 20 and e1["phan_bo"]["F"] == 6 and e1["ti_le_f"] == 30.0
    assert kq["phan_bo_cpa"]["Giỏi"] == 10 and kq["so_mon_f"]["ti_le_co"] == 50.0
    assert kq["f3"]["tb"] == 3.0


def test_tao_tham_so(file_ks):
    kq = tinh(*doc_csv(file_ks)[::2])
    goc = doc_tham_so()
    ts = tao_tham_so(kq, goc)
    assert ts["nguon"] == "khao_sat" and "GIẢ LẬP" in ts["ghi_chu"]
    assert ts["do_kho_khoi"]["TRUONG_SONG"] == 5.0
    assert ts["do_kho_mon"]["ET2050"] == round(5.0 - ts["do_kho_khoi"]["MACH_DIEN_TU"], 2)
    assert ts["do_kho_mon"]["MI1111"] == 1.0                         # 4 − 3
    assert ts["he_so_mon_truoc"] == 0.3                              # F3 = 3 → 0,1 + 2/4 × 0,4
    # Tương quan = 1 ở mọi cặp → ma trận suy biến → tự co về hợp lệ
    assert ts["khao_sat"]["tuong_quan_he_so_co"] < 1
    ma_tran_tuong_quan(list(ts["do_kho_khoi"]), ts)                  # không báo lỗi
    for k in ("trung_binh_goc", "so_sinh_vien_theo_khoa", "hat_giong"):
        assert ts[k] == goc[k]                                       # phần không có trong khảo sát giữ nguyên


def test_sai_file(tmp_path):
    p = tmp_path / "x.csv"
    p.write_text("a,b\n1,2\n", encoding="utf-8")
    with pytest.raises(LoiKhaoSat):
        doc_csv(str(p))


# ---------- Hiệu chỉnh (ml/hieu_chinh.py) ----------
def test_hoi_quy_tim_lai_dung_tham_so():
    """Điểm TB môn tạo đúng theo công thức 7,5 − 0,8 × (độ khó − 3) → hồi quy phải tìm lại 7,5 và 0,8."""
    from ml.hieu_chinh import do_kho_mon, hoi_quy
    ts = doc_tham_so()
    ma = ["MI1111", "ET2050", "IT1110", "ET3210", "PH1122"]
    mt = {"diem_mon": {m: 7.5 - 0.8 * (do_kho_mon(ts, m) - 3) for m in ma}, "n_mon": {m: 20 for m in ma}}
    goc, hs = hoi_quy(ts, mt)
    assert abs(goc - 7.5) < 1e-6 and abs(hs - 0.8) < 1e-6


def test_truot_dot_xuat_tao_them_f():
    """ti_le_truot_dot_xuat = 0 giữ nguyên kết quả cũ; > 0 làm tăng tỷ lệ F."""
    from tests.test_sinh_du_lieu import MD, MON, TQ
    from ml.sinh_du_lieu import sinh_bang_diem
    ts = doc_tham_so()
    a = sinh_bang_diem(MON, TQ, MD, ts, so_luong=40)[1]
    b = sinh_bang_diem(MON, TQ, MD, {**ts, "ti_le_truot_dot_xuat": 0.0}, so_luong=40)[1]
    c = sinh_bang_diem(MON, TQ, MD, {**ts, "ti_le_truot_dot_xuat": 0.2}, so_luong=40)[1]
    f = lambda lh: sum(x["diem"] < 4 for x in lh) / len(lh)
    assert a == b and f(c) > f(a) + 0.1

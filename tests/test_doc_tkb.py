"""Test đọc file TKB của trường. Tạo file Excel/CSV nhỏ ngay trong bộ nhớ (không cần file thật).
Chạy: python -m pytest tests/test_doc_tkb.py -v"""
import csv
import io

import pytest
from openpyxl import Workbook

from backend.services.doc_tkb import LoiDocTkb, TAT_CA_TUAN, chu_tuan, doc_gio, doc_tkb, doc_tuan, trung_lich

COT = ["Kỳ", "Trường_Viện_Khoa", "Mã_lớp", "Mã_lớp_kèm", "Mã_HP", "Tên_HP", "Ghi_chú", "Thứ", "Thời_gian",
       "BĐ", "KT", "Tuần", "Phòng", "Cần_TN", "SLĐK", "SL_Max", "Trạng_thái", "Loại_lớp", "Mã_QL"]


def dong(ma_lop, kem, ma_hp, thu, gio, tuan="25-32,34-42", loai="LT+BT", tt="Điều chỉnh ĐK",
         ql="CT CHUẨN", can_tn="NULL", phong="D9-105"):
    return ["20252", "TDDT", ma_lop, kem, ma_hp, "Môn " + ma_hp, "ĐTVT-K69C", thu, gio,
            "1", "3", tuan, phong, can_tn, "36", "50", tt, loai, ql]


DONG = [
    dong("100", "100", "ET3210", "6", "1230-1455", can_tn="TN"),
    dong("100", "100", "ET3210", "6", "1230-1455", can_tn="TN"),            # dòng trùng y hệt
    dong("101", "101", "ET3210", "3", "1505-1730", can_tn="TN"),
    dong("200", "NULL", "MI1111", "6", "0645-0910", loai="LT"),
    dong("201", "200", "MI1111", "6", "0920-1100", loai="BT"),
    dong("300", "300", "ET2021", "2", "0645-0910", tuan="25,26", loai="TT"),
    dong("300", "300", "ET2021", "5", "0645-0910", tuan="25,26", loai="TT"),  # lớp 2 buổi
    dong("400", "400", "ET4900", None, None, loai="ĐATN"),                   # không có lịch
    dong("900", "900", "ET3210", "2", "0645-0910", tt="Huỷ lớp"),
    dong("901", "901", "ET3210", "2", "0645-0910", ql="ELITECH"),
    dong("902", "902", "XX9999", "2", "0645-0910"),
]
CTDT = {"ET3210", "MI1111", "ET2021", "ET4900", "PH1111"}


def tao_xlsx(cac_dong=DONG, cot=COT):
    wb = Workbook()
    ws = wb.active
    ws.append(["THỜI KHÓA BIỂU DỰ KIẾN KỲ 20252"])
    ws.append([])
    ws.append(cot)
    for d in cac_dong:
        ws.append(d)
    b = io.BytesIO()
    wb.save(b)
    return b.getvalue()


def tao_csv(cac_dong=DONG):
    s = io.StringIO()
    w = csv.writer(s)
    w.writerow(COT)
    for d in cac_dong:
        w.writerow(["" if x is None else x for x in d])
    return s.getvalue().encode("utf-8-sig")


# ---------- hàm nhỏ ----------
@pytest.mark.parametrize("chu, kq", [("0645-0910", (405, 550)), ("1505-1730", (905, 1050)),
                                     ("0910-0645", None), ("abc", None), ("", None), (None, None)])
def test_doc_gio(chu, kq):
    assert doc_gio(chu) == kq


def test_doc_tuan():
    assert doc_tuan("25-27,30") == {25, 26, 27, 30}
    assert doc_tuan("26,28") == {26, 28}
    assert doc_tuan("") == TAT_CA_TUAN and doc_tuan("NULL") == TAT_CA_TUAN


def b(thu, gio, tuan="25-32"):
    bd, kt = doc_gio(gio)
    return {"thu": thu, "bat_dau": bd, "ket_thuc": kt, "tuan": doc_tuan(tuan)}


@pytest.mark.parametrize("x, y, trung", [
    (b(2, "0645-0910"), b(2, "0900-1100"), True),          # giao giờ
    (b(2, "0645-0910"), b(2, "0910-1100"), False),         # nối tiếp, không giao
    (b(2, "0645-0910"), b(3, "0645-0910"), False),         # khác thứ
    (b(2, "0645-0910", "25-28"), b(2, "0645-0910", "29-32"), False),   # khác tuần
    (b(2, "0645-0910", "25,27"), b(2, "0700-0800", "27"), True),
])
def test_trung_lich(x, y, trung):
    assert trung_lich(x, y) is trung and trung_lich(y, x) is trung


# ---------- đọc cả file ----------
@pytest.mark.parametrize("tao, ten", [(tao_xlsx, "TKB20252.xlsx"), (tao_csv, "tkb.CSV")])
def test_doc_file(tao, ten):
    r = doc_tkb(tao(), ten, CTDT)
    assert r["ky"] == "20252" and r["so_dong"] == 11
    assert r["bo_qua"] == {"huy": 1, "khac_chuong_trinh": 1, "ngoai_ctdt": 1}
    assert r["so_lop"] == 6 and set(r["mon"]) == {"ET3210", "MI1111", "ET2021", "ET4900"}
    assert r["mon_khong_co_lop"] == ["PH1111"]
    lop = {l["ma_lop"]: l for m in r["mon"].values() for l in m["lop"]}
    assert len(lop["100"]["buoi"]) == 1                    # dòng trùng chỉ giữ 1
    assert lop["100"]["can_tn"] is True and lop["100"]["ma_lop_kem"] is None
    assert lop["201"]["ma_lop_kem"] == "200" and lop["200"]["ma_lop_kem"] is None
    assert len(lop["300"]["buoi"]) == 2 and lop["300"]["buoi"][0]["tuan"] == {25, 26}
    assert lop["400"]["buoi"] == []                        # đồ án: không có lịch
    assert lop["100"]["buoi"][0] == {"thu": 6, "bat_dau": 750, "ket_thuc": 895,
                                     "tuan": doc_tuan("25-32,34-42"), "phong": "D9-105"}


def test_ma_ql_khong_phan_biet_hoa_thuong():
    """File kỳ 20262 (cập nhật 04/12/2026) ghi Mã_QL = "CT Chuẩn", dòng tên cột ở dòng 5, có thêm cột lạ."""
    wb = Workbook()
    ws = wb.active
    ws.append(["THỜI KHÓA BIỂU DỰ KIẾN KỲ 20262"])
    ws.append(["Thông tin kỳ 20262"])
    ws.append([])
    ws.append([])
    ws.append(COT + ["Tuần QS", "Khóa"])
    ws.append(dong("500", "500", "MI1111", "2", "0645-0910", ql="CT Chuẩn") + ["39,40", "K71"])
    ws.append(dong("501", "501", "MI1111", "3", "0645-0910", ql="Elitech") + ["", "K70"])
    b = io.BytesIO()
    wb.save(b)
    r = doc_tkb(b.getvalue(), "TKB_ky_20262.xlsx", CTDT)
    assert r["so_lop"] == 1 and r["bo_qua"]["khac_chuong_trinh"] == 1
    assert [l["ma_lop"] for l in r["mon"]["MI1111"]["lop"]] == ["500"]


def test_thieu_cot():
    with pytest.raises(LoiDocTkb, match="thiếu cột: Thời_gian"):
        doc_tkb(tao_xlsx([], [c for c in COT if c != "Thời_gian"]), "a.xlsx", CTDT)


def test_khong_co_dong_ten_cot():
    with pytest.raises(LoiDocTkb, match="dòng tên cột"):
        doc_tkb("a,b,c\n1,2,3\n".encode(), "a.csv", CTDT)


@pytest.mark.parametrize("noi_dung, ten, chu", [
    (b"abc", "a.pdf", "Chỉ nhận"), (b"khong phai excel", "a.xlsx", "Không mở được"),
])
def test_file_sai(noi_dung, ten, chu):
    with pytest.raises(LoiDocTkb, match=chu):
        doc_tkb(noi_dung, ten, CTDT)


@pytest.mark.parametrize("chu", ["25-32,34-42", "26,28,30", "1", "25-26,40", ""])
def test_chu_tuan_nguoc_lai_doc_tuan(chu):
    assert chu_tuan(doc_tuan(chu)) == chu


def test_dong_file_excel_sau_khi_doc(monkeypatch):
    """Đọc hết, hoặc dừng giữa chừng vì lỗi, đều phải đóng workbook."""
    import openpyxl
    from backend.services import doc_tkb as m

    class SachGia:
        def __init__(self): self.dong = False; self.worksheets = [self]
        def iter_rows(self, values_only): return iter([("a",), ("b",)])
        def close(self): self.dong = True
    het, giua = SachGia(), SachGia()
    monkeypatch.setattr(openpyxl, "load_workbook", lambda *a, **k: het)
    assert list(m._cac_dong(b"", "x.xlsx")) == [("a",), ("b",)] and het.dong
    monkeypatch.setattr(openpyxl, "load_workbook", lambda *a, **k: giua)
    g = m._cac_dong(b"", "x.xlsx"); next(g); g.close()
    assert giua.dong

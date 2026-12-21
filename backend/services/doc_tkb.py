"""Đọc file thời khóa biểu (TKB) của trường (.xlsx hoặc .csv) → danh sách lớp của các môn trong CTĐT.
Python thuần: nhận NỘI DUNG file (bytes), không đọc/ghi ổ đĩa, không SQL. Không lưu cả file.

Cấu trúc file mẫu TKB20252-FULL.xlsx: 2 dòng tiêu đề chung, dòng 3 là tên cột, mỗi dòng là MỘT BUỔI học
(một lớp nhiều buổi = nhiều dòng). Cột dùng tới:
  Kỳ, Mã_lớp, Mã_lớp_kèm, Mã_HP, Tên_HP, Loại_lớp, Thứ, Thời_gian ("0645-0910"), Tuần ("25-32,34-42"),
  Phòng, Trạng_thái, Mã_QL, Ghi_chú, Cần_TN, SLĐK, SL_Max
Không dùng BĐ/KT (ghi lẫn tiết và giờ)."""
import csv
import io
import re
import unicodedata

COT_CAN = ["Mã_lớp", "Mã_lớp_kèm", "Mã_HP", "Loại_lớp", "Thứ", "Thời_gian", "Tuần", "Trạng_thái", "Mã_QL"]
COT_THEM = ["Kỳ", "Tên_HP", "Phòng", "Ghi_chú", "Cần_TN", "SLĐK", "SL_Max"]
MA_QL_NHAN = "CT CHUẨN"          # chỉ lấy lớp chương trình chuẩn (bỏ ELITECH, VLVH, ...); so sánh không phân biệt hoa thường
TAT_CA_TUAN = frozenset(range(1, 53))


class LoiDocTkb(Exception):
    """File không đọc được hoặc thiếu cột (→ 400)."""


def _chuan(x):
    """Chuẩn hóa chữ để so sánh: bỏ khoảng trắng thừa, gộp dấu tiếng Việt về một dạng (NFC).
    ('Huỷ lớp' và 'Hủy lớp' gõ dấu khác nhau vẫn bằng nhau sau khi bỏ dấu thanh ở chữ 'uy'.)"""
    if x is None:
        return ""
    s = unicodedata.normalize("NFC", str(x)).strip()
    return "" if s.upper() in ("NULL", "NAN") else s


def doc_gio(chu):
    """'0645-0910' → (405, 550) = số phút tính từ 0h. Sai dạng → None."""
    m = re.fullmatch(r"(\d{2})(\d{2})-(\d{2})(\d{2})", _chuan(chu))
    if not m:
        return None
    h1, p1, h2, p2 = map(int, m.groups())
    bd, kt = h1 * 60 + p1, h2 * 60 + p2
    return (bd, kt) if bd < kt else None


def doc_tuan(chu):
    """'25-32,34-42' → {25..32, 34..42};  '26,28,30' → {26, 28, 30};  trống → mọi tuần."""
    chu = _chuan(chu)
    if not chu:
        return TAT_CA_TUAN
    tuan = set()
    for phan in chu.replace(" ", "").split(","):
        if not phan:
            continue
        if "-" in phan:
            a, b = phan.split("-", 1)
            if a.isdigit() and b.isdigit():
                tuan |= set(range(int(a), int(b) + 1))
        elif phan.isdigit():
            tuan.add(int(phan))
    return frozenset(tuan) or TAT_CA_TUAN


def chu_tuan(tuan):
    """Ngược lại của doc_tuan: {25..32, 34..42} → "25-32,34-42". Mọi tuần → "" (gửi JSON gọn hơn danh sách số)."""
    tuan = sorted(tuan)
    if not tuan or frozenset(tuan) == TAT_CA_TUAN:
        return ""
    doan, dau = [], tuan[0]
    for truoc, sau in zip(tuan, tuan[1:] + [None]):
        if sau != truoc + 1:
            doan.append(str(dau) if dau == truoc else f"{dau}-{truoc}")
            dau = sau
    return ",".join(doan)


def _cac_dong(noi_dung, ten_file):
    """Trả iterator các dòng (tuple giá trị) của file."""
    ten = (ten_file or "").strip().lower()
    if "." not in ten:
        raise LoiDocTkb("Chỉ nhận file .xlsx hoặc .csv")
    duoi = ten.rsplit(".", 1)[-1]
    if duoi == "xlsx":
        try:
            from openpyxl import load_workbook
            wb = load_workbook(io.BytesIO(noi_dung), read_only=True, data_only=True)
        except Exception:
            raise LoiDocTkb("Không mở được file Excel (.xlsx). File có bị hỏng không?")
        def _doc_excel():
            try:
                yield from wb.worksheets[0].iter_rows(values_only=True)
            finally:
                wb.close()
        return _doc_excel()
    if duoi == "csv":
        for ma_hoa in ("utf-8-sig", "cp1258"):
            try:
                van_ban = noi_dung.decode(ma_hoa)
                break
            except UnicodeDecodeError:
                continue
        else:
            raise LoiDocTkb("Không đọc được bảng mã của file CSV (hãy lưu lại dạng UTF-8)")
        return csv.reader(io.StringIO(van_ban))
    raise LoiDocTkb("Chỉ nhận file .xlsx hoặc .csv")


def doc_tkb(noi_dung, ten_file, ma_hp_ctdt):
    """Đọc file TKB, chỉ giữ lớp (1) không bị hủy, (2) Mã_QL = CT CHUẨN, (3) môn thuộc CTĐT.

    Trả: {"ky": "20252" | None, "so_dong": tổng dòng dữ liệu, "so_lop": số lớp giữ lại,
          "bo_qua": {"huy": n, "khac_chuong_trinh": n, "ngoai_ctdt": n},
          "mon": {ma_hp: {"ten_hp", "lop": [lop...]}}, "mon_khong_co_lop": [...]}
    Mỗi lop: {ma_lop, ma_hp, loai, ma_lop_kem (None nếu không kèm), ghi_chu, can_tn, sl_dk, sl_max,
              buoi: [{thu, bat_dau, ket_thuc (phút), tuan (tập tuần), phong}]}  — buoi rỗng = không có lịch."""
    dong = _cac_dong(noi_dung, ten_file)

    # 1. Tìm dòng tên cột (trong 10 dòng đầu)
    vi_tri = None
    for i, d in zip(range(10), dong):
        ten = [_chuan(x) for x in d]
        if "Mã_lớp" in ten and "Mã_HP" in ten:
            vi_tri = {t: k for k, t in enumerate(ten) if t}
            break
    if vi_tri is None:
        raise LoiDocTkb("Không tìm thấy dòng tên cột (cần có cột Mã_lớp và Mã_HP) trong 10 dòng đầu")
    thieu = [c for c in COT_CAN if c not in vi_tri]
    if thieu:
        raise LoiDocTkb("File thiếu cột: " + ", ".join(thieu))

    def lay(d, cot):
        k = vi_tri.get(cot)
        return _chuan(d[k]) if k is not None and k < len(d) else ""

    # 2. Duyệt từng dòng (mỗi dòng một buổi), gom theo Mã_lớp
    so_dong, bo_qua, lop, ky = 0, {"huy": 0, "khac_chuong_trinh": 0, "ngoai_ctdt": 0}, {}, None
    for d in dong:
        ma_lop = lay(d, "Mã_lớp")
        if not ma_lop:
            continue
        so_dong += 1
        if "huy" in unicodedata.normalize("NFD", lay(d, "Trạng_thái").lower()).encode("ascii", "ignore").decode():
            bo_qua["huy"] += 1
            continue
        if lay(d, "Mã_QL").upper() != MA_QL_NHAN:   # file 20262 ghi "CT Chuẩn", file 20252 ghi "CT CHUẨN"
            bo_qua["khac_chuong_trinh"] += 1
            continue
        ma_hp = lay(d, "Mã_HP")
        if ma_hp not in ma_hp_ctdt:
            bo_qua["ngoai_ctdt"] += 1
            continue
        ky = ky or lay(d, "Kỳ") or None
        kem = lay(d, "Mã_lớp_kèm")
        l = lop.setdefault(ma_lop, {
            "ma_lop": ma_lop, "ma_hp": ma_hp, "ten_hp": lay(d, "Tên_HP"), "loai": lay(d, "Loại_lớp"),
            "ma_lop_kem": kem if kem and kem != ma_lop else None,
            "ghi_chu": lay(d, "Ghi_chú"), "can_tn": lay(d, "Cần_TN") == "TN",
            "sl_dk": int(lay(d, "SLĐK")) if lay(d, "SLĐK").isdigit() else None,
            "sl_max": int(lay(d, "SL_Max")) if lay(d, "SL_Max").isdigit() else None,
            "buoi": []})
        thu, gio = lay(d, "Thứ"), doc_gio(lay(d, "Thời_gian"))
        if thu.isdigit() and 2 <= int(thu) <= 8 and gio:
            buoi = {"thu": int(thu), "bat_dau": gio[0], "ket_thuc": gio[1],
                    "tuan": doc_tuan(lay(d, "Tuần")), "phong": lay(d, "Phòng")}
            if buoi not in l["buoi"]:                 # file có dòng trùng y hệt
                l["buoi"].append(buoi)

    # 3. Gom theo môn
    mon = {}
    for l in lop.values():
        mon.setdefault(l["ma_hp"], {"ten_hp": l["ten_hp"], "lop": []})["lop"].append(l)
    return {"ky": ky, "so_dong": so_dong, "so_lop": len(lop), "bo_qua": bo_qua, "mon": mon,
            "mon_khong_co_lop": sorted(set(ma_hp_ctdt) - set(mon))}


def trung_lich(a, b):
    """Hai buổi trùng nhau khi: cùng thứ, khoảng giờ giao nhau, và có ít nhất một tuần chung."""
    return (a["thu"] == b["thu"] and a["bat_dau"] < b["ket_thuc"] and b["bat_dau"] < a["ket_thuc"]
            and not a["tuan"].isdisjoint(b["tuan"]))

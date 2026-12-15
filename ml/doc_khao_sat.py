"""Đọc CSV khảo sát độ khó môn học ET1 (Google Forms) → tham số cho sinh dữ liệu GIẢ LẬP.

Không ghi database. Ghi file ml/tham_so_khao_sat.json = tham số tạm (tham_so_gia_dinh.json) với các phần
lấy được từ khảo sát được THAY bằng số khảo sát, kèm khối "khao_sat" (thống kê + mục tiêu hiệu chỉnh).

| Câu | Dùng làm |
|---|---|
| A1 | Lọc: chỉ ET1 và ET khác (bỏ "Ngành khác") |
| B1 | do_kho_khoi = điểm độ khó trung bình mỗi khối (thang 1–5) |
| C1 | tuong_quan = hệ số tương quan Pearson giữa mức tự đánh giá các khối (cặp có ≥ 15 người trả lời cả hai) |
| D1–D2 | do_kho_mon = độ khó TB của môn − độ khó TB của khối chứa môn (môn có ≥ 10 người trả lời) |
| F3 | he_so_mon_truoc = 0,1 + (TB F3 − 1) / 4 × 0,4  (F3 = 1 → 0,1; F3 = 5 → 0,5). Quy ước của nhóm |
| E1, A4, F1, F2 | KHÔNG phải tham số trực tiếp: là MỤC TIÊU để hiệu chỉnh (điểm TB từng môn, phân bố CPA, số môn F / cải thiện) |

Chạy: python -m ml.doc_khao_sat                      (tự lấy file .csv mới nhất trong ml/khao_sat/)
      python -m ml.doc_khao_sat <file.csv> --ra <file.json>
"""
import argparse
import csv
import glob
import json
import os
import re
from statistics import mean, median

import numpy as np

from ml.sinh_du_lieu import FILE_THAM_SO, THU_MUC, LoiThamSo, doc_tham_so, ma_tran_tuong_quan

FILE_RA = os.path.join(THU_MUC, "tham_so_khao_sat.json")
THU_MUC_KHAO_SAT = os.path.join(THU_MUC, "khao_sat")

# Tên khối trong câu hỏi → mã khối (bảng khoi_kien_thuc)
KHOI_THEO_TEN = [("Toán", "TOAN"), ("Vật lý", "VAT_LY"), ("Lập trình", "LAP_TRINH"), ("Mạch", "MACH_DIEN_TU"),
                 ("Tín hiệu", "TIN_HIEU"), ("Trường", "TRUONG_SONG"), ("Máy tính", "MAY_TINH"),
                 ("Lý luận", "CHINH_TRI"), ("Kỹ năng", "KY_NANG"), ("Thực hành", "THUC_HANH")]
# Môn trong khảo sát → khối (khảo sát hỏi 20 môn năm 1–3 của CTĐT K69)
KHOI_CUA_MON = {
    "MI1111": "TOAN", "MI1141": "TOAN", "MI1121": "TOAN", "MI1131": "TOAN", "MI2020": "TOAN",
    "PH1111": "VAT_LY", "PH1122": "VAT_LY", "IT1110": "LAP_TRINH", "ET2031": "LAP_TRINH", "ET2100": "LAP_TRINH",
    "ET2040": "MACH_DIEN_TU", "ET2050": "MACH_DIEN_TU", "ET3220": "MACH_DIEN_TU", "ET3230": "MACH_DIEN_TU",
    "ET2060": "TIN_HIEU", "ET4020": "TIN_HIEU", "ET3250": "TIN_HIEU", "ET3210": "TRUONG_SONG",
    "ET3280": "TRUONG_SONG", "ET3300": "MAY_TINH",
}
# Môn đổi mã ở CTĐT K70: nhận cùng độ khó với môn K69 tương ứng
MA_K70 = {"MI2020": "MI2036", "ET3230": "ET3231"}

# Điểm chữ → điểm hệ 10 giữa khoảng (thang HUST) và hệ 4
DIEM_CHU = {"A+ / A": (9.0, 4.0), "B+": (8.2, 3.5), "B": (7.45, 3.0), "C+": (6.7, 2.5), "C": (5.95, 2.0),
            "D+ / D": (4.7, 1.25), "F": (2.0, 0.0)}
CPA_KHOANG = {"Dưới 2.0": "Dưới 2.0", "2.0–2.49": "Trung bình", "2.5–3.19": "Khá", "3.2–3.59": "Giỏi",
              "3.6–4.0": "Xuất sắc"}
SO_MON = {"0": 0, "1": 1, "2": 2, "3–4": 3.5, "5 trở lên": 5}

N_TOI_THIEU_KHOI = 15        # số người tối thiểu để tính tương quan một cặp khối
N_TOI_THIEU_MON = 10         # số người tối thiểu để tính độ khó riêng của một môn


class LoiKhaoSat(Exception):
    """File khảo sát không đúng mẫu câu hỏi."""


def _so(chu):
    """'4 Khó' → 4; 'Chưa học' / trống → None."""
    m = re.match(r"\s*([1-5])\b", chu or "")
    return int(m.group(1)) if m else None


def _khoi_trong(tieu_de):
    """'... [Toán (Giải tích, ...)]' → 'TOAN'."""
    m = re.search(r"\[(.*)\]\s*$", tieu_de)
    if not m:
        return None
    ten = m.group(1)
    return next((ma for chu, ma in KHOI_THEO_TEN if ten.startswith(chu)), None)


def _mon_trong(tieu_de):
    """'... [MI1111 Giải tích I]' → 'MI1111'."""
    m = re.search(r"\[([A-Z]{2,3}\d{4})\b", tieu_de)
    return m.group(1) if m else None


def doc_csv(duong_dan):
    """Trả (tiêu đề, các dòng) đã lọc ngành: giữ ET1 và ET khác."""
    with open(duong_dan, encoding="utf-8-sig", newline="") as f:
        dong = list(csv.reader(f))
    if not dong or not any(t.startswith("A1.") for t in dong[0]):
        raise LoiKhaoSat("Không thấy câu A1 — có đúng file câu trả lời của khảo sát độ khó môn học không?")
    tieu_de, du_lieu = dong[0], [d + [""] * (len(dong[0]) - len(d)) for d in dong[1:] if any(x.strip() for x in d)]
    a1 = next(i for i, t in enumerate(tieu_de) if t.startswith("A1."))
    return tieu_de, du_lieu, [d for d in du_lieu if not d[a1].startswith("Ngành khác")]


def _cot(tieu_de, bat_dau):
    return [i for i, t in enumerate(tieu_de) if t.startswith(bat_dau)]


def tinh(tieu_de, dong):
    """Tính mọi số từ các dòng đã lọc. Trả dict thống kê (chưa phải file tham số)."""
    kq = {"so_nguoi": len(dong)}

    # B1: độ khó khối
    b1 = {_khoi_trong(tieu_de[i]): [_so(d[i]) for d in dong] for i in _cot(tieu_de, "Câu B1")}
    b1.pop(None, None)
    if len(b1) < 10:
        raise LoiKhaoSat(f"Câu B1 chỉ nhận ra {len(b1)}/10 khối")
    kq["do_kho_khoi"] = {k: {"tb": round(mean(v2), 2), "n": len(v2)}
                         for k, v in b1.items() for v2 in [[x for x in v if x is not None]] if v2}

    # C1: tự đánh giá năng lực → tương quan giữa khối
    c1 = {_khoi_trong(tieu_de[i]): [_so(d[i]) for d in dong] for i in _cot(tieu_de, "Câu C1")}
    c1.pop(None, None)
    cac_khoi = list(c1)
    tq = []
    for a_i, a in enumerate(cac_khoi):
        for b in cac_khoi[a_i + 1:]:
            cap = [(x, y) for x, y in zip(c1[a], c1[b]) if x is not None and y is not None]
            if len(cap) >= N_TOI_THIEU_KHOI:
                xs, ys = np.array(cap, dtype=float).T
                r = float(np.corrcoef(xs, ys)[0, 1]) if xs.std() > 0 and ys.std() > 0 else 0.0
                tq.append({"a": a, "b": b, "r": round(r, 2), "n": len(cap)})
    kq["tuong_quan"] = tq

    # D1–D2: độ khó từng môn
    mon = {}
    for i in _cot(tieu_de, "Câu D"):
        ma = _mon_trong(tieu_de[i])
        v = [x for x in (_so(d[i]) for d in dong) if x is not None]
        if ma and v:
            mon[ma] = {"tb": round(mean(v), 2), "n": len(v)}
    kq["do_kho_mon"] = mon

    # E1: điểm chữ lần học đầu (mục tiêu hiệu chỉnh)
    diem = {}
    for i in _cot(tieu_de, "Câu E1"):
        ma = _mon_trong(tieu_de[i])
        v = [d[i] for d in dong if d[i] in DIEM_CHU]
        if ma and v:
            diem[ma] = {"n": len(v), "diem_tb": round(mean(DIEM_CHU[x][0] for x in v), 2),
                        "he4_tb": round(mean(DIEM_CHU[x][1] for x in v), 2),
                        "ti_le_f": round(100 * sum(x == "F" for x in v) / len(v), 1),
                        "phan_bo": {c: sum(x == c for x in v) for c in DIEM_CHU}}
    kq["diem_lan_dau"] = diem

    def _mot(bat_dau):
        i = _cot(tieu_de, bat_dau)
        return [d[i[0]] for d in dong] if i else []

    a4 = _mot("A4.")
    kq["phan_bo_cpa"] = {muc: sum(CPA_KHOANG.get(x) == muc for x in a4) for muc in CPA_KHOANG.values()}
    for ten, cau in (("so_mon_f", "F1."), ("so_mon_cai_thien", "F2.")):
        v = [SO_MON[x] for x in _mot(cau) if x in SO_MON]
        kq[ten] = {"tb": round(mean(v), 2) if v else None, "n": len(v),
                   "ti_le_co": round(100 * sum(x > 0 for x in v) / len(v), 1) if v else None}
    f3 = [x for x in (_so(x) for x in _mot("F3.")) if x is not None]
    kq["f3"] = {"tb": round(mean(f3), 2) if f3 else None, "n": len(f3)}
    return kq


def _ma_tran_hop_le(cac_khoi, tq, mac_dinh):
    """Ghép tương quan khảo sát; nếu ma trận không xác định dương (tự đánh giá thường "đều tay" → tương quan
    rất cao) thì nhân mọi hệ số với cùng một hệ số co < 1 (giữ thứ tự cặp nào liên quan hơn) cho tới khi hợp lệ.
    Trả (mặc định, danh sách [a, b, r], hệ số co)."""
    for co in np.linspace(1.0, 0.0, 21):
        md = round(float(co * mac_dinh), 2)
        ds = [[x["a"], x["b"], round(float(co * x["r"]), 2)] for x in tq]
        try:
            ma_tran_tuong_quan(cac_khoi, {"tuong_quan_mac_dinh": md, "tuong_quan": ds})
            return md, ds, round(float(co), 2)
        except LoiThamSo:
            continue
    return 0.0, [], 0.0


def tao_tham_so(kq, goc):
    """Tham số mới = tham số tạm `goc`, thay các phần đo được từ khảo sát."""
    ts = json.loads(json.dumps(goc))
    ts["nguon"] = "khao_sat"
    ts["ghi_chu"] = (f"Tham số lấy từ khảo sát Google Forms ({kq['so_nguoi']} người ET1/ET khác, ẩn danh). "
                     "Phần không có trong khảo sát giữ như tham_so_gia_dinh.json. Mọi dữ liệu sinh ra là GIẢ LẬP.")

    ts["do_kho_khoi"] = {k: v["tb"] for k, v in kq["do_kho_khoi"].items()}
    for k in goc["do_kho_khoi"]:                       # khối không ai trả lời → giữ giá trị tạm
        ts["do_kho_khoi"].setdefault(k, goc["do_kho_khoi"][k])

    do_kho_mon = dict(goc.get("do_kho_mon", {}))
    for ma, v in kq["do_kho_mon"].items():
        khoi = KHOI_CUA_MON.get(ma)
        if khoi and v["n"] >= N_TOI_THIEU_MON:
            do_kho_mon[ma] = round(v["tb"] - ts["do_kho_khoi"][khoi], 2)
            if ma in MA_K70:
                do_kho_mon[MA_K70[ma]] = do_kho_mon[ma]
    ts["do_kho_mon"] = do_kho_mon

    if kq["tuong_quan"]:
        mac_dinh = float(median(x["r"] for x in kq["tuong_quan"]))
        md, ds, co = _ma_tran_hop_le(list(goc["do_kho_khoi"]), kq["tuong_quan"], mac_dinh)
        ts["tuong_quan_mac_dinh"], ts["tuong_quan"] = md, ds
        kq["tuong_quan_he_so_co"] = co

    if kq["f3"]["tb"] is not None:
        ts["he_so_mon_truoc"] = round(0.1 + (kq["f3"]["tb"] - 1) / 4 * 0.4, 2)

    ts["khao_sat"] = {
        "_ghi_chu": "Thống kê khảo sát + MỤC TIÊU hiệu chỉnh (bước sau: chỉnh trung_binh_goc, he_so_do_kho, "
                    "độ lệch để dữ liệu giả lập khớp các số này). Mẫu tự nguyện → có thể lệch về phía sinh viên khá.",
        **{k: kq[k] for k in ("so_nguoi", "phan_bo_cpa", "so_mon_f", "so_mon_cai_thien", "f3", "diem_lan_dau")},
        "do_kho_khoi_n": {k: v["n"] for k, v in kq["do_kho_khoi"].items()},
        "do_kho_mon_khao_sat": kq["do_kho_mon"],
        "tuong_quan_khao_sat": kq["tuong_quan"],
        "tuong_quan_he_so_co": kq.get("tuong_quan_he_so_co"),
    }
    return ts


def tom_tat(kq, ts):
    """In tóm tắt để người dùng xem trước."""
    print(f"Số người dùng được: {kq['so_nguoi']} (ET1 + ET khác)")
    print("\nĐộ khó khối (B1, 1–5):")
    for k, v in sorted(kq["do_kho_khoi"].items(), key=lambda x: -x[1]["tb"]):
        print(f"  {k:13s} {v['tb']:.2f}  (n={v['n']})")
    print(f"\nTương quan năng lực (C1): {len(kq['tuong_quan'])} cặp, trung vị {ts['tuong_quan_mac_dinh']}, "
          f"hệ số co {kq.get('tuong_quan_he_so_co')}")
    for x in sorted(kq["tuong_quan"], key=lambda x: -x["r"])[:5]:
        print(f"  cao: {x['a']}–{x['b']} r={x['r']} (n={x['n']})")
    print("\nMôn khó nhất / dễ nhất (D, 1–5):")
    xep = sorted(kq["do_kho_mon"].items(), key=lambda x: -x[1]["tb"])
    for ma, v in xep[:4] + xep[-3:]:
        print(f"  {ma} {v['tb']:.2f} (n={v['n']})")
    print("\nĐiểm lần đầu (E1) — môn điểm TB thấp nhất:")
    for ma, v in sorted(kq["diem_lan_dau"].items(), key=lambda x: x[1]["diem_tb"])[:5]:
        print(f"  {ma} hệ 10 ≈ {v['diem_tb']}, hệ 4 ≈ {v['he4_tb']}, F {v['ti_le_f']}% (n={v['n']})")
    print(f"\nPhân bố CPA (A4): {kq['phan_bo_cpa']}")
    print(f"Số môn F (F1): {kq['so_mon_f']};  cải thiện (F2): {kq['so_mon_cai_thien']}")
    print(f"F3 (môn trước giúp môn sau): TB {kq['f3']['tb']} → he_so_mon_truoc = {ts['he_so_mon_truoc']}")


def file_moi_nhat():
    ds = glob.glob(os.path.join(THU_MUC_KHAO_SAT, "*.csv"))
    if not ds:
        raise LoiKhaoSat(f"Chưa có file .csv trong {THU_MUC_KHAO_SAT}")
    return max(ds, key=os.path.getmtime)


def main():
    p = argparse.ArgumentParser(description="CSV khảo sát → tham số sinh dữ liệu GIẢ LẬP")
    p.add_argument("csv", nargs="?", help="file câu trả lời (mặc định: .csv mới nhất trong ml/khao_sat/)")
    p.add_argument("--ra", default=FILE_RA, help="file tham số ghi ra")
    a = p.parse_args()
    tieu_de, tat_ca, dong = doc_csv(a.csv or file_moi_nhat())
    kq = tinh(tieu_de, dong)
    ts = tao_tham_so(kq, doc_tham_so(FILE_THAM_SO))
    tom_tat(kq, ts)
    with open(a.ra, "w", encoding="utf-8") as f:
        json.dump(ts, f, ensure_ascii=False, indent=2)
    print(f"\nĐã ghi {a.ra} ({len(tat_ca)} dòng, dùng {len(dong)})")


if __name__ == "__main__":
    main()

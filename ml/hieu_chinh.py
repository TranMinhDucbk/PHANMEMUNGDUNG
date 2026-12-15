"""Hiệu chỉnh tham số sinh dữ liệu GIẢ LẬP cho khớp KHẢO SÁT (phương án A, người dùng chốt 15/12/2026).

Mục tiêu (số khảo sát trong tham_so_khao_sat.json → khối "khao_sat"):
  (1) điểm TB lần học đầu của 20 môn được hỏi (câu E1)        → trung_binh_goc, he_so_do_kho
  (2) phân bố CPA 5 mức (câu A4)                             → do_lech_nang_luc_chung
  (3) độ phân tán điểm trong cùng một môn (độ lệch chuẩn E1)   → do_lech_nang_luc_khoi, do_lech_nhieu
  (4) tỷ lệ F lần học đầu của 20 môn (E1, gộp)                 → ti_le_truot_dot_xuat
  (5) điểm TB TỪNG môn (E1, môn ≥ 15 người)                     → chỉnh do_kho_mon của môn đó

Cách làm (giải thích được, không "hộp đen"):
  Bước 1 — hồi quy tuyến tính (bình phương nhỏ nhất, trọng số = số người trả lời):
           điểm_TB(môn) ≈ trung_binh_goc − he_so_do_kho × (độ_khó(môn) − 3)
           độ_khó(môn) = độ khó khối (B1) + chênh lệch của môn (D1–D2), đều lấy từ khảo sát.
  Bước 2 — dò lưới (grid search) 3 độ lệch: mỗi bộ sinh thử 300 sinh viên, đo sai lệch so với (2) và (3),
           chọn bộ sai lệch nhỏ nhất.
  Bước 3 — ti_le_truot_dot_xuat = tỷ lệ F khảo sát (điểm bình thường gần chuẩn nên tự nó hầu như không có F).
  Bước 4 — dịch trung_binh_goc cho điểm TB 20 môn khớp (bù phần điểm bị cắt ở 0 và 10, ảnh hưởng môn trước),
           rồi chỉnh độ khó riêng từng môn có ≥ 15 người trả lời E1 cho điểm TB môn đó khớp khảo sát.

Mẫu khảo sát tự nguyện, lệch về sinh viên khá giỏi → dữ liệu giả lập cũng "giỏi" như mẫu (ghi rõ trong báo cáo).

Chạy (cần database có CTĐT, đã chạy migration 007):
    python -m ml.hieu_chinh                 (đọc + ghi đè ml/tham_so_khao_sat.json)
"""
import argparse
import json
from statistics import mean

import numpy as np

from ml.doc_khao_sat import FILE_RA, KHOI_CUA_MON
from ml.sinh_du_lieu import doc_tham_so, sinh_bang_diem, tom_tat

MUC_CPA = ["Xuất sắc", "Giỏi", "Khá", "Trung bình", "Dưới 2.0"]
LUOI_CHUNG = [0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
LUOI_KHOI = [0.2, 0.3, 0.4, 0.5, 0.6]
LUOI_NHIEU = [0.3, 0.4, 0.5, 0.6, 0.7, 0.9]
N_MON_TOI_THIEU = 15
SO_SV_DO_THU = 300


def muc_tieu(ts):
    """Số khảo sát dùng làm mục tiêu."""
    ks = ts["khao_sat"]
    cpa = {m: ks["phan_bo_cpa"].get(m, 0) for m in MUC_CPA}
    tong = sum(cpa.values())
    diem = {ma: v for ma, v in ks["diem_lan_dau"].items() if ma in KHOI_CUA_MON}
    # Độ lệch chuẩn trong từng môn (điểm chữ → hệ 10 giữa khoảng), lấy trung bình có trọng số
    from ml.doc_khao_sat import DIEM_CHU
    sd = []
    for v in diem.values():
        x = [DIEM_CHU[c][0] for c, so in v["phan_bo"].items() for _ in range(so)]
        if len(x) >= 5:
            sd.append((float(np.std(x)), len(x)))
    f = sum(v["phan_bo"]["F"] for v in diem.values()) / max(1, sum(v["n"] for v in diem.values()))
    return {"cpa": {m: c / tong for m, c in cpa.items()} if tong else None, "ti_le_f": f,
            "diem_mon": {ma: v["diem_tb"] for ma, v in diem.items()},
            "n_mon": {ma: v["n"] for ma, v in diem.items()},
            "sd_trong_mon": sum(s * n for s, n in sd) / sum(n for _, n in sd) if sd else None}


def do_kho_mon(ts, ma):
    return ts["do_kho_khoi"][KHOI_CUA_MON[ma]] + ts["do_kho_mon"].get(ma, 0.0)


def hoi_quy(ts, mt):
    """Bước 1: trung_binh_goc, he_so_do_kho bằng bình phương nhỏ nhất có trọng số."""
    ma = list(mt["diem_mon"])
    x = np.array([do_kho_mon(ts, m) - 3 for m in ma])
    y = np.array([mt["diem_mon"][m] for m in ma])
    w = np.sqrt(np.array([mt["n_mon"][m] for m in ma], dtype=float))
    A = np.column_stack([np.ones_like(x), -x])
    (goc, hs), *_ = np.linalg.lstsq(A * w[:, None], y * w, rcond=None)
    return float(goc), max(0.1, float(hs))          # độ khó tăng thì điểm phải giảm: hệ số ≥ 0,1


def do_thu(ctdt, ts, mt, so_sv=SO_SV_DO_THU):
    """Sinh thử, trả (sai lệch, chỉ số đo được)."""
    mon, tq, md, td = ctdt
    sv, lh = sinh_bang_diem(mon, tq, md, ts, so_sv)
    t = tom_tat(sv, lh, mon, td)
    cpa_sim = dict(zip(MUC_CPA, (v / max(1, sum(t["phan_bo_cpa"].values())) for v in t["phan_bo_cpa"].values())))
    lan_dau = {}
    for x in sorted(lh, key=lambda x: x["ma_hoc_ky"]):
        lan_dau.setdefault((x["mssv"], x["ma_hp"]), x["diem"])
    theo_mon = {}
    for (_, ma), d in lan_dau.items():
        if ma in mt["diem_mon"]:
            theo_mon.setdefault(ma, []).append(d)
    diem_sim = {ma: mean(v) for ma, v in theo_mon.items()}
    sd_sim = mean(float(np.std(v)) for v in theo_mon.values())
    sai = sum((cpa_sim[m] - mt["cpa"][m]) ** 2 for m in MUC_CPA) if mt["cpa"] else 0.0
    if mt["sd_trong_mon"]:
        sai += ((sd_sim - mt["sd_trong_mon"]) / 2) ** 2
    lech_diem = mean(mt["diem_mon"][m] - diem_sim[m] for m in diem_sim)
    f_sim = mean(d < 4 for v in theo_mon.values() for d in v)
    return sai, {"ti_le_f_20_mon": f_sim, "cpa": cpa_sim, "diem_mon": diem_sim, "sd_trong_mon": sd_sim, "lech_diem_tb": lech_diem,
                 "cpa_tb": t["cpa_tb"], "ti_le_f": t["ti_le_f_chung"], "diem_tb": t["diem_tb_chung"]}


def hieu_chinh(ctdt, ts, in_ra=print):
    mt = muc_tieu(ts)
    ts = json.loads(json.dumps(ts))
    goc, hs = hoi_quy(ts, mt)
    ts["trung_binh_goc"], ts["he_so_do_kho"] = round(goc, 2), round(hs, 2)
    in_ra(f"Bước 1 (hồi quy 20 môn): trung_binh_goc = {goc:.2f}, he_so_do_kho = {hs:.2f}")

    tot = None
    for c in LUOI_CHUNG:
        for k in LUOI_KHOI:
            for n in LUOI_NHIEU:
                thu = {**ts, "do_lech_nang_luc_chung": c, "do_lech_nang_luc_khoi": k, "do_lech_nhieu": n,
                       "ti_le_truot_dot_xuat": 0.0}
                sai, _ = do_thu(ctdt, thu, mt)
                if tot is None or sai < tot[0]:
                    tot = (sai, c, k, n)
    _, c, k, n = tot
    ts["do_lech_nang_luc_chung"], ts["do_lech_nang_luc_khoi"], ts["do_lech_nhieu"] = c, k, n
    in_ra(f"Bước 2 (dò lưới {len(LUOI_CHUNG)}×{len(LUOI_KHOI)}×{len(LUOI_NHIEU)}): do_lech_nang_luc_chung = {c}, "
          f"do_lech_nang_luc_khoi = {k}, do_lech_nhieu = {n}")

    _, kq = do_thu(ctdt, {**ts, "ti_le_truot_dot_xuat": 0.0}, mt)
    ts["ti_le_truot_dot_xuat"] = round(max(0.0, mt["ti_le_f"] - kq["ti_le_f_20_mon"]), 4)
    in_ra(f"Bước 3: tỷ lệ F khảo sát {mt['ti_le_f']:.1%} → ti_le_truot_dot_xuat = {ts['ti_le_truot_dot_xuat']}")

    for _ in range(3):                               # Bước 4a: bù lệch điểm TB chung
        _, kq = do_thu(ctdt, ts, mt)
        ts["trung_binh_goc"] = round(ts["trung_binh_goc"] + kq["lech_diem_tb"], 2)
    for _ in range(3):                               # Bước 4b: từng môn đủ người trả lời
        _, kq = do_thu(ctdt, ts, mt)
        for ma, d_ks in mt["diem_mon"].items():
            if mt["n_mon"][ma] >= N_MON_TOI_THIEU and ma in kq["diem_mon"]:
                lech = d_ks - kq["diem_mon"][ma]     # thiếu điểm → môn "dễ" hơn
                ts["do_kho_mon"][ma] = round(ts["do_kho_mon"].get(ma, 0.0) - lech / ts["he_so_do_kho"], 2)
    sai, kq = do_thu(ctdt, ts, mt, so_sv=sum(int(v) for v in ts["so_sinh_vien_theo_khoa"].values()))
    in_ra(f"Bước 4: trung_binh_goc = {ts['trung_binh_goc']}; chỉnh độ khó "
          f"{sum(1 for m in mt['n_mon'] if mt['n_mon'][m] >= N_MON_TOI_THIEU)} môn")

    ts["nguon"] = "khao_sat_hieu_chinh"
    ts["hieu_chinh"] = {
        "_ghi_chu": "Kết quả hiệu chỉnh cho dữ liệu GIẢ LẬP khớp khảo sát (ml/hieu_chinh.py). So sánh khảo sát ↔ giả lập.",
        "sai_lech": round(sai, 4),
        "cpa_khao_sat": {m: round(v, 3) for m, v in (mt["cpa"] or {}).items()},
        "cpa_gia_lap": {m: round(v, 3) for m, v in kq["cpa"].items()},
        "sd_trong_mon_khao_sat": round(mt["sd_trong_mon"], 2) if mt["sd_trong_mon"] else None,
        "sd_trong_mon_gia_lap": round(kq["sd_trong_mon"], 2),
        "diem_mon": {ma: {"khao_sat": mt["diem_mon"][ma], "gia_lap": round(kq["diem_mon"].get(ma, float("nan")), 2)}
                     for ma in mt["diem_mon"]},
        "ti_le_f_khao_sat": round(mt["ti_le_f"], 4), "ti_le_f_gia_lap": round(kq["ti_le_f_20_mon"], 4),
        "gia_lap_cpa_tb": kq["cpa_tb"], "gia_lap_diem_tb": kq["diem_tb"], "gia_lap_ti_le_f": kq["ti_le_f"],
    }
    return ts


def in_so_sanh(hc):
    print("\nPhân bố CPA      khảo sát   giả lập")
    for m in MUC_CPA:
        print(f"  {m:<12} {hc['cpa_khao_sat'].get(m, 0):>8.0%} {hc['cpa_gia_lap'][m]:>9.0%}")
    print(f"Độ lệch chuẩn trong môn: khảo sát {hc['sd_trong_mon_khao_sat']}, giả lập {hc['sd_trong_mon_gia_lap']}")
    lech = [abs(v["khao_sat"] - v["gia_lap"]) for v in hc["diem_mon"].values()]
    print(f"Điểm TB 20 môn: lệch trung bình {mean(lech):.2f}, lớn nhất {max(lech):.2f} điểm hệ 10")
    print(f"Tỷ lệ F lần đầu (20 môn): khảo sát {hc['ti_le_f_khao_sat']:.1%}, giả lập {hc['ti_le_f_gia_lap']:.1%}")
    print(f"Giả lập (600 SV): CPA TB {hc['gia_lap_cpa_tb']}, điểm TB lần đầu {hc['gia_lap_diem_tb']}, "
          f"F lần đầu {hc['gia_lap_ti_le_f']}%")


def main():
    p = argparse.ArgumentParser(description="Hiệu chỉnh tham số GIẢ LẬP cho khớp khảo sát")
    p.add_argument("--tham-so", default=FILE_RA, help="file tham số khảo sát (đọc và ghi đè)")
    a = p.parse_args()
    from backend.core.database import get_connection
    from ml.sinh_du_lieu import doc_ctdt
    ts = doc_tham_so(a.tham_so)
    if "khao_sat" not in ts:
        raise SystemExit("File tham số chưa có số khảo sát: chạy python -m ml.doc_khao_sat trước")
    with get_connection() as conn:
        ctdt = doc_ctdt(conn, ts["ma_ctdt"])
    ts = hieu_chinh(ctdt, ts)
    in_so_sanh(ts["hieu_chinh"])
    with open(a.tham_so, "w", encoding="utf-8") as f:
        json.dump(ts, f, ensure_ascii=False, indent=2)
    print(f"\nĐã ghi {a.tham_so}")


if __name__ == "__main__":
    main()

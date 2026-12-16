"""Phân cụm ĐỘ KHÓ môn học bằng K-Means 5 mức (1 Rất dễ … 5 Rất khó) — chặng 6 bước 3.

Dữ liệu: lần học ĐẦU TIÊN của mỗi sinh viên ở mỗi môn tính CPA (bảng ket_qua; hiện chủ yếu là dữ liệu GIẢ LẬP
sinh từ tham số khảo sát, sau này có điểm thật của người dùng thì chạy lại là mô hình học từ điểm thật).

Mỗi môn = một điểm trong không gian 3 đặc trưng (đầu, giữa, cuối phân bố điểm):
    diem_tb    điểm TB hệ 10 lần đầu          (môn khó → thấp)
    ti_le_a    tỷ lệ A/A+ (≥ 8,5)             (môn khó → thấp)
    ti_le_kem  tỷ lệ dưới C (< 5,5: D+, D, F) (môn khó → cao)
Đã thử thêm tỷ lệ F riêng và độ lệch chuẩn: F quá ít (~1–2%, chủ yếu do "trượt đột xuất" ngẫu nhiên) nên chỉ
thêm nhiễu; độ lệch chuẩn đo độ "phân loại" chứ không đo độ khó → bỏ (so sánh ở chang-6-ml.md).
Chuẩn hóa (StandardScaler: trừ trung bình, chia độ lệch chuẩn) để đặc trưng nào cũng cùng thang, rồi K-Means
K = 5. K-Means chỉ cho 5 nhóm KHÔNG có thứ tự → xếp nhóm theo điểm TB của tâm cụm: cao nhất = 1 Rất dễ,
thấp nhất = 5 Rất khó.

Môn chưa đủ dữ liệu (< 30 lần học đầu) → mức 3 "Vừa", độ tin cậy "thap" (đã chốt). Độ tin cậy: ≥ 100 lần
"cao", 30–99 "trung_binh".

Đánh giá: silhouette (−1…1, càng cao các cụm càng tách bạch) và tương quan hạng Spearman giữa mức K-Means với
độ khó sinh viên tự đánh giá trong khảo sát (câu D1–D2) — chỉ để KIỂM TRA, không dùng để phân cụm.

Chạy:  python -m ml.do_kho --thu     (in kết quả, không ghi)
       python -m ml.do_kho           (ghi bảng mo_hinh_ml + do_kho_hoc_phan)
"""
import argparse
import json
import os
from statistics import mean, pstdev

import numpy as np

MA_MO_HINH = "do_kho_kmeans_v1"
SO_MUC = 5
TEN_MUC = {1: "Rất dễ", 2: "Dễ", 3: "Vừa", 4: "Khó", 5: "Rất khó"}
DAC_TRUNG = ["diem_tb", "ti_le_a", "ti_le_kem"]
N_TOI_THIEU = 30
N_TIN_CAY_CAO = 100
HAT_GIONG = 42


def lan_dau(lan_hoc):
    """[{mssv, ma_hp, ma_hoc_ky, diem}] → {ma_hp: [điểm lần học đầu của từng sinh viên]} (bỏ lần chưa có điểm)."""
    dau = {}
    for x in lan_hoc:
        if x["diem"] is None:
            continue
        k = (x["mssv"], x["ma_hp"])
        if k not in dau or x["ma_hoc_ky"] < dau[k][0]:
            dau[k] = (x["ma_hoc_ky"], float(x["diem"]))
    theo_mon = {}
    for (_, ma), (_, d) in dau.items():
        theo_mon.setdefault(ma, []).append(d)
    return theo_mon


def dac_trung(diem):
    """Danh sách điểm của một môn → đặc trưng (thêm ti_le_f, do_lech để in ra, không dùng phân cụm)."""
    n = len(diem)
    return {"diem_tb": mean(diem), "ti_le_a": sum(d >= 8.5 for d in diem) / n,
            "ti_le_kem": sum(d < 5.5 for d in diem) / n, "ti_le_f": sum(d < 4.0 for d in diem) / n,
            "do_lech": pstdev(diem), "n": n}


def phan_cum(theo_mon, cac_mon, k=SO_MUC, hat_giong=HAT_GIONG):
    """theo_mon: {ma_hp: [điểm]}, cac_mon: mọi môn cần gán mức. Trả dict kết quả (thuần, không database)."""
    from sklearn.cluster import KMeans
    from sklearn.metrics import silhouette_score
    from sklearn.preprocessing import StandardScaler

    dt = {ma: dac_trung(d) for ma, d in theo_mon.items() if ma in cac_mon and len(d) >= N_TOI_THIEU}
    ma_du = sorted(dt)
    if len(ma_du) < k:
        raise ValueError(f"Cần ít nhất {k} môn có ≥ {N_TOI_THIEU} lần học, mới có {len(ma_du)}")
    X = np.array([[dt[m][c] for c in DAC_TRUNG] for m in ma_du])
    Xc = StandardScaler().fit_transform(X)
    km = KMeans(n_clusters=k, n_init=20, random_state=hat_giong).fit(Xc)
    # Đánh số lại cụm theo điểm TB tâm cụm (đơn vị gốc): điểm cao → mức 1
    tam_diem = [X[km.labels_ == c, 0].mean() for c in range(k)]
    thu_tu = sorted(range(k), key=lambda c: -tam_diem[c])
    muc_cua_cum = {c: i + 1 for i, c in enumerate(thu_tu)}

    mon = {}
    for m, nhan in zip(ma_du, km.labels_):
        mon[m] = {"muc": muc_cua_cum[int(nhan)], **{c: round(dt[m][c], 3) for c in DAC_TRUNG}, "n": dt[m]["n"],
                  "do_tin_cay": "cao" if dt[m]["n"] >= N_TIN_CAY_CAO else "trung_binh"}
    for m in cac_mon:
        if m not in mon:                                  # chưa đủ dữ liệu → Vừa
            mon[m] = {"muc": 3, "n": len(theo_mon.get(m, [])), "do_tin_cay": "thap"}
    cum = [{"muc": muc_cua_cum[c], "so_mon": int((km.labels_ == c).sum()),
            **{ten: round(float(X[km.labels_ == c, i].mean()), 3) for i, ten in enumerate(DAC_TRUNG)}}
           for c in thu_tu]
    return {"mon": mon, "cum": cum, "silhouette": round(float(silhouette_score(Xc, km.labels_)), 3),
            "so_mon_du_lieu": len(ma_du)}


def spearman(a, b):
    """Tương quan hạng Spearman (không cần scipy): Pearson của hạng (hạng trung bình khi bằng nhau)."""
    def hang(x):
        x = np.asarray(x, dtype=float)
        thu_tu = x.argsort()
        h = np.empty(len(x))
        h[thu_tu] = np.arange(len(x))
        for v in np.unique(x):                           # bằng nhau → hạng trung bình
            h[x == v] = h[x == v].mean()
        return h
    ha, hb = hang(a), hang(b)
    return float(np.corrcoef(ha, hb)[0, 1]) if ha.std() > 0 and hb.std() > 0 else 0.0


def so_voi_khao_sat(mon, file_tham_so):
    """Spearman giữa mức K-Means và độ khó tự đánh giá (D1–D2) của các môn có trong khảo sát."""
    if not os.path.exists(file_tham_so):
        return None
    ks = json.load(open(file_tham_so, encoding="utf-8")).get("khao_sat", {}).get("do_kho_mon_khao_sat", {})
    chung = [m for m in ks if m in mon and mon[m]["do_tin_cay"] != "thap"]
    if len(chung) < 5:
        return None
    return {"so_mon": len(chung), "spearman": round(spearman([mon[m]["muc"] for m in chung],
                                                             [ks[m]["tb"] for m in chung]), 2)}


# ======================= PHẦN DATABASE =======================

def doc_du_lieu(conn):
    """Mọi lần học có điểm + mọi môn TÍNH CPA của mọi CTĐT."""
    lan_hoc = [{"mssv": r[0], "ma_hp": r[1], "ma_hoc_ky": r[2], "diem": r[3]} for r in conn.execute(
        "SELECT mssv, ma_hp, ma_hoc_ky, diem_he_10 FROM ket_qua WHERE diem_he_10 IS NOT NULL").fetchall()]
    cac_mon = {r[0] for r in conn.execute(
        """SELECT DISTINCT c.ma_hp FROM ctdt_hoc_phan c
           JOIN nhom_hoc_phan n ON n.ma_ctdt = c.ma_ctdt AND n.ma_nhom = c.ma_nhom WHERE n.tinh_cpa""").fetchall()}
    return lan_hoc, cac_mon


def luu(conn, kq):
    """Ghi mô hình (kèm tâm cụm trong cột tham_so, migration 009) + mức độ khó từng môn (thay bản cũ)."""
    chi_so = f"silhouette={kq['silhouette']}; {kq['so_mon_du_lieu']} mon du du lieu"
    if kq.get("khao_sat"):
        chi_so += f"; spearman_khao_sat={kq['khao_sat']['spearman']}"
    conn.execute(
        """INSERT INTO mo_hinh_ml (ma_mo_hinh, loai, thuat_toan, chi_so_danh_gia, tham_so)
           VALUES (%s, 'phan_cum_do_kho', 'KMeans(k=5) tren 3 dac trung chuan hoa', %s, %s)
           ON CONFLICT (ma_mo_hinh) DO UPDATE SET ngay_huan_luyen = now(), thuat_toan = EXCLUDED.thuat_toan,
               chi_so_danh_gia = EXCLUDED.chi_so_danh_gia, tham_so = EXCLUDED.tham_so""",
        (MA_MO_HINH, chi_so[:200], json.dumps({"dac_trung": DAC_TRUNG, "cum": kq["cum"],
                                               "silhouette": kq["silhouette"], "khao_sat": kq.get("khao_sat")})))
    conn.execute("DELETE FROM do_kho_hoc_phan WHERE ma_mo_hinh = %s", (MA_MO_HINH,))
    with conn.cursor() as cur:
        cur.executemany("INSERT INTO do_kho_hoc_phan VALUES (%s, %s, %s, %s)",
                        [(MA_MO_HINH, m, v["muc"], v["do_tin_cay"]) for m, v in sorted(kq["mon"].items())])


def in_ket_qua(kq, print=print):
    print(f"K-Means {SO_MUC} mức trên {kq['so_mon_du_lieu']} môn đủ dữ liệu — silhouette {kq['silhouette']}")
    print(f"{'Mức':<10}{'Số môn':>7}{'Điểm TB':>9}{'% A':>7}{'% < C':>7}")
    for c in kq["cum"]:
        print(f"{c['muc']} {TEN_MUC[c['muc']]:<8}{c['so_mon']:>7}{c['diem_tb']:>9.2f}{100 * c['ti_le_a']:>7.1f}"
              f"{100 * c['ti_le_kem']:>7.1f}")
    for muc in range(1, SO_MUC + 1):
        ds = sorted(m for m, v in kq["mon"].items() if v["muc"] == muc and v["do_tin_cay"] != "thap")
        print(f"  {TEN_MUC[muc]}: {', '.join(ds)}")
    thap = sorted(m for m, v in kq["mon"].items() if v["do_tin_cay"] == "thap")
    print(f"  Chưa đủ dữ liệu (gán Vừa): {len(thap)} môn")
    if kq.get("khao_sat"):
        print(f"So với khảo sát (D1–D2, {kq['khao_sat']['so_mon']} môn): Spearman = {kq['khao_sat']['spearman']}")


def chay(conn, file_khao_sat=None, in_ra=print):
    """Toàn bộ bước 3 trên một kết nối (pipeline gọi hàm này). Trả kết quả phân cụm."""
    lan_hoc, cac_mon = doc_du_lieu(conn)
    kq = phan_cum(lan_dau(lan_hoc), cac_mon)
    kq["khao_sat"] = so_voi_khao_sat(kq["mon"], file_khao_sat) if file_khao_sat else None
    in_ket_qua(kq, in_ra)
    return kq


def main():
    p = argparse.ArgumentParser(description="K-Means 5 mức độ khó môn học")
    p.add_argument("--thu", action="store_true", help="chỉ in kết quả, không ghi database")
    a = p.parse_args()
    from backend.core.database import get_connection
    from ml.doc_khao_sat import FILE_RA
    with get_connection() as conn:
        kq = chay(conn, FILE_RA)
        if a.thu:
            print("(Chạy thử: không ghi database)")
            return
        luu(conn, kq)
    print(f"Đã ghi mô hình {MA_MO_HINH}: {len(kq['mon'])} môn vào bảng do_kho_hoc_phan")


if __name__ == "__main__":
    main()

"""Sinh DỮ LIỆU GIẢ LẬP (bảng điểm của nhiều sinh viên ảo) để huấn luyện mô hình ML.

Chạy (từ thư mục gốc):
    python -m ml.sinh_du_lieu                  sinh lại toàn bộ (xóa dữ liệu giả cũ trước) theo ml/tham_so_gia_dinh.json
    python -m ml.sinh_du_lieu --thu            chỉ in thống kê, KHÔNG ghi database
    python -m ml.sinh_du_lieu --xoa            xóa hết dữ liệu giả lập
    python -m ml.sinh_du_lieu --tham-so FILE   dùng file tham số khác (ví dụ tham số từ khảo sát)

Điểm hệ 10 của sinh viên s ở môn m (thuộc khối k), mỗi lần học:
    điểm = trung_bình_gốc
         + năng_lực_chung(s)                    (giỏi thì giỏi đều)
         + năng_lực_khối(s, k)                  (mạnh Toán, mạnh Lập trình...; các khối có tương quan)
         − (độ_khó(m) − 3) × hệ_số_độ_khó        (môn khó điểm thấp)
         + hệ_số_môn_trước × (TB điểm các môn học trước của m − trung_bình_gốc)   (bảng tien_quyet)
         + nhiễu
    → cắt về 0–10, làm tròn 1 chữ số thập phân.
Cơ sở lý thuyết: tutorial/chang-6-ml.md mục 5 (mô hình năng lực − độ khó, IRT nhiều chiều...).

Sinh viên giả: mssv "GL0001"…, ho_dem "Giả lập", la_du_lieu_gia = TRUE, KHÔNG có tài khoản
(nên không lẫn vào thống kê của trang quản trị, không đăng nhập được).

Cấu trúc: phần SINH là Python thuần (test được, không cần database); phần ĐỌC/GHI database tách riêng ở cuối."""
import argparse
import json
import os

import numpy as np

THU_MUC = os.path.dirname(os.path.abspath(__file__))
FILE_THAM_SO = os.path.join(THU_MUC, "tham_so_gia_dinh.json")
TIEN_TO_MSSV = "GL"
NHOM_BO_TRO, NHOM_MO_DUN, NHOM_TOT_NGHIEP = "BO_TRO", "MO_DUN", "TOT_NGHIEP"
# Môn mới chưa gán khối (CTĐT khác) → đoán khối theo tiền tố mã môn
KHOI_THEO_TIEN_TO = {"MI": "TOAN", "PH": "VAT_LY", "IT": "LAP_TRINH", "SSH": "CHINH_TRI"}
KHOI_MAC_DINH = "KY_NANG"


class LoiThamSo(Exception):
    """File tham số thiếu / sai."""


# ======================= PHẦN SINH (Python thuần) =======================

def doc_tham_so(duong_dan=FILE_THAM_SO):
    with open(duong_dan, encoding="utf-8") as f:
        return json.load(f)


def khoi_cua(mon):
    """Khối của một môn: lấy từ database (hoc_phan.ma_khoi); chưa có thì đoán theo tiền tố mã."""
    if mon.get("ma_khoi"):
        return mon["ma_khoi"]
    for tien_to, khoi in KHOI_THEO_TIEN_TO.items():
        if mon["ma_hp"].startswith(tien_to):
            return khoi
    return KHOI_MAC_DINH


def ma_tran_tuong_quan(cac_khoi, ts):
    """Ma trận tương quan giữa các khối (đối xứng, đường chéo = 1). Kiểm tra dùng được cho phân phối chuẩn
    nhiều chiều (xác định dương)."""
    vi_tri = {k: i for i, k in enumerate(cac_khoi)}
    n = len(cac_khoi)
    m = np.full((n, n), float(ts["tuong_quan_mac_dinh"]))
    np.fill_diagonal(m, 1.0)
    for a, b, r in ts.get("tuong_quan", []):
        if a not in vi_tri or b not in vi_tri:
            raise LoiThamSo(f"Tương quan {a}–{b}: khối không có")
        m[vi_tri[a], vi_tri[b]] = m[vi_tri[b], vi_tri[a]] = r
    if np.min(np.linalg.eigvalsh(m)) <= 0:
        raise LoiThamSo("Ma trận tương quan không hợp lệ (không xác định dương): giảm bớt các hệ số tương quan")
    return m


def ma_ky(nam_vao, ky_thu):
    """Kỳ thứ n (1, 2, …) của khóa vào năm nam_vao → mã học kỳ. Kỳ lẻ = HK1, kỳ chẵn = HK2."""
    return f"{nam_vao + (ky_thu - 1) // 2}{1 if ky_thu % 2 else 2}"


def so_ky_da_xong(khoa, ky_hien_tai, toi_da=8):
    """Khóa này đã học xong bao nhiêu kỳ chính trước kỳ hiện tại (K69 vào 2024: 20241, 20242, 20251, 20252 → 4)."""
    nam_vao = khoa + 1955
    n = 0
    while n < toi_da and ma_ky(nam_vao, n + 1) < ky_hien_tai:
        n += 1
    return n


def chon_mon(mon_ctdt, mo_dun, ts, rng):
    """Các môn một sinh viên học (chỉ môn TÍNH CPA): bắt buộc + 3 môn bổ trợ tự chọn + 5 môn của 1 mô đun
    + phần tốt nghiệp. Trả {ma_hp: kỳ khuyến nghị}."""
    ky_bo_tro = ts["ky_mon_bo_tro_khong_co_ky"]
    chon = {}
    bo_tro, tot_nghiep = [], []
    for m in mon_ctdt:
        if not m["tinh_cpa"] or m["ma_nhom"] == NHOM_MO_DUN:
            continue
        if m["ma_nhom"] == NHOM_TOT_NGHIEP:
            tot_nghiep.append(m)
        elif m["bat_buoc"]:
            chon[m["ma_hp"]] = m["ky"] or ky_bo_tro
        elif m["ma_nhom"] == NHOM_BO_TRO:
            bo_tro.append(m)
    for m in rng.choice(bo_tro, size=min(3, len(bo_tro)), replace=False):
        chon[m["ma_hp"]] = m["ky"] or ky_bo_tro
    if mo_dun:
        ma_md = rng.choice(sorted(mo_dun))
        ky_mon = {m["ma_hp"]: m["ky"] for m in mon_ctdt}
        for hp in mo_dun[ma_md]:
            chon[hp] = ky_mon.get(hp) or 7
    else:
        ma_md = None
    nghien_cuu = rng.random() < ts["ti_le_do_an_nghien_cuu"]
    for m in tot_nghiep:
        if (m["ma_hp"] == "ET4920") == nghien_cuu:
            chon[m["ma_hp"]] = m["ky"] or 8
    return chon, ma_md


def _diem(goc, nhieu, rng):
    return float(np.clip(round(goc + rng.normal(0, nhieu), 1), 0, 10))


def sinh_bang_diem(mon_ctdt, tien_quyet, mo_dun, ts, so_luong=None):
    """Sinh sinh viên ảo + mọi lần học của họ. Python thuần, cùng hạt giống → cùng kết quả.

    mon_ctdt: [{ma_hp, so_tc, ky, bat_buoc, ma_nhom, tinh_cpa, ma_khoi}]
    tien_quyet: [{ma_hp, ma_hp_truoc, loai}];  mo_dun: {ma_mo_dun: [ma_hp]}
    Trả (sinh_vien, lan_hoc): sinh_vien = [{mssv, khoa, ma_mo_dun, nang_luc_chung, nang_luc_khoi}],
    lan_hoc = [{mssv, ma_hp, ma_hoc_ky, diem}]."""
    rng = np.random.default_rng(ts["hat_giong"])
    mon_theo_ma = {m["ma_hp"]: m for m in mon_ctdt}
    cac_khoi = list(ts["do_kho_khoi"])
    for m in mon_ctdt:
        if m["tinh_cpa"] and khoi_cua(m) not in ts["do_kho_khoi"]:
            raise LoiThamSo(f"Thiếu độ khó của khối {khoi_cua(m)} (môn {m['ma_hp']}) trong file tham số")
    tq = ma_tran_tuong_quan(cac_khoi, ts)
    hs_kho = ts["he_so_do_kho"]
    do_kho = {hp: ts["do_kho_khoi"][khoi_cua(m)] + ts["do_kho_mon"].get(hp, 0.0)
              for hp, m in mon_theo_ma.items() if m["tinh_cpa"]}
    mon_truoc = {}
    for r in tien_quyet:
        if r["loai"] != "song_hanh":                 # song hành = học cùng kỳ, không phải "học trước"
            mon_truoc.setdefault(r["ma_hp"], []).append(r["ma_hp_truoc"])

    # Trượt đột xuất (bỏ thi, cấm thi): điểm bình thường gần chuẩn nên hầu như không có F; khảo sát có F
    # thì cần "đuôi" này. Mặc định 0 (tham số tạm cũ giữ nguyên kết quả).
    truot_dot_xuat = float(ts.get("ti_le_truot_dot_xuat", 0.0))
    theo_khoa = {int(k): v for k, v in ts["so_sinh_vien_theo_khoa"].items()}
    if so_luong:                                    # thu nhỏ (chạy thử), giữ tỷ lệ giữa các khóa
        tong = sum(theo_khoa.values())
        theo_khoa = {k: max(1, round(v * so_luong / tong)) for k, v in theo_khoa.items()}

    sinh_vien, lan_hoc, stt = [], [], 0
    for khoa, so in sorted(theo_khoa.items()):
        nam_vao = khoa + 1955
        da_xong = so_ky_da_xong(khoa, ts["ky_hien_tai"])
        for _ in range(so):
            stt += 1
            mssv = f"{TIEN_TO_MSSV}{stt:04d}"
            chung = rng.normal(0, ts["do_lech_nang_luc_chung"])
            rieng = rng.multivariate_normal(np.zeros(len(cac_khoi)), tq) * ts["do_lech_nang_luc_khoi"]
            nl_khoi = dict(zip(cac_khoi, rieng))
            mon_hoc, ma_md = chon_mon(mon_ctdt, mo_dun, ts, rng)
            sinh_vien.append({"mssv": mssv, "khoa": khoa, "ma_mo_dun": ma_md, "nang_luc_chung": chung,
                              "nang_luc_khoi": nl_khoi})
            tot_nhat = {}                           # điểm cao nhất mỗi môn tới giờ (cho "môn học trước")
            # Học theo thứ tự kỳ khuyến nghị; trong một kỳ, môn học trước xếp trước
            for ky_thu in range(1, da_xong + 1):
                for hp in sorted(h for h, k in mon_hoc.items() if k == ky_thu):
                    m = mon_theo_ma[hp]
                    goc = (ts["trung_binh_goc"] + chung + nl_khoi[khoi_cua(m)]
                           - (do_kho[hp] - 3) * hs_kho)
                    truoc = [tot_nhat[t] for t in mon_truoc.get(hp, []) if t in tot_nhat]
                    if truoc:
                        goc += ts["he_so_mon_truoc"] * (sum(truoc) / len(truoc) - ts["trung_binh_goc"])
                    d = _diem(goc, ts["do_lech_nhieu"], rng)
                    if truot_dot_xuat and rng.random() < truot_dot_xuat:
                        d = round(float(rng.uniform(0, 3.9)), 1)   # bỏ thi / bị cấm thi: F bất kể năng lực
                    lan_hoc.append({"mssv": mssv, "ma_hp": hp, "ma_hoc_ky": ma_ky(nam_vao, ky_thu), "diem": d})
                    tot_nhat[hp] = d
                    # Học lại (F) / học cải thiện (D, D+): kỳ hè ngay sau HK2, hoặc kỳ chính kế tiếp
                    lan, ky_lai, ky_da_hoc = 1, ky_thu, {ma_ky(nam_vao, ky_thu)}
                    while lan < ts["so_lan_hoc_toi_da"]:
                        if d < 4.0:
                            hoc_lai = rng.random() < ts["ti_le_hoc_lai_khi_f"]
                        elif d < 5.5 and lan == 1:
                            hoc_lai = rng.random() < ts["ti_le_cai_thien_khi_d"]
                        else:
                            hoc_lai = False
                        if not hoc_lai:
                            break
                        if ky_lai % 2 == 0 and rng.random() < ts["ti_le_hoc_lai_ky_he"]:
                            ma = f"{nam_vao + (ky_lai - 1) // 2}3"
                        else:
                            ky_lai += 1
                            if ky_lai > da_xong:
                                break               # kỳ đó chưa tới
                            ma = ma_ky(nam_vao, ky_lai)
                        if ma in ky_da_hoc or ma >= ts["ky_hien_tai"]:
                            break                   # một môn không học 2 lần trong cùng kỳ; kỳ chưa tới
                        ky_da_hoc.add(ma)
                        d = _diem(goc + ts["diem_cong_khi_hoc_lai"], ts["do_lech_nhieu"], rng)
                        lan_hoc.append({"mssv": mssv, "ma_hp": hp, "ma_hoc_ky": ma, "diem": d})
                        tot_nhat[hp] = max(tot_nhat[hp], d)
                        lan += 1
    return sinh_vien, lan_hoc


def tom_tat(sinh_vien, lan_hoc, mon_ctdt, thang_diem):
    """Thống kê để kiểm tra dữ liệu có hợp lý không: theo khóa, theo khối, phân bố CPA."""
    from backend.services.gpa_engine import tinh_cpa

    mon = {m["ma_hp"]: m for m in mon_ctdt}
    lan_dau = {}
    for x in lan_hoc:                                # lần học đầu = kỳ nhỏ nhất
        k = (x["mssv"], x["ma_hp"])
        if k not in lan_dau or x["ma_hoc_ky"] < lan_dau[k]["ma_hoc_ky"]:
            lan_dau[k] = x
    theo_khoi = {}
    for x in lan_dau.values():
        theo_khoi.setdefault(khoi_cua(mon[x["ma_hp"]]), []).append(x["diem"])
    khoi = {k: {"so_luot": len(v), "diem_tb": round(float(np.mean(v)), 2),
                "ti_le_f": round(100 * float(np.mean([d < 4 for d in v])), 1)} for k, v in theo_khoi.items()}

    theo_sv = {}
    for x in lan_hoc:
        m = mon[x["ma_hp"]]
        theo_sv.setdefault(x["mssv"], []).append({**x, "so_tc": m["so_tc"], "tinh_cpa": m["tinh_cpa"]})
    cpa = [tinh_cpa(ds, thang_diem)["cpa"] for ds in theo_sv.values()]
    cpa = [c for c in cpa if c is not None]
    muc = [("Xuất sắc ≥ 3.6", 3.6), ("Giỏi ≥ 3.2", 3.2), ("Khá ≥ 2.5", 2.5), ("Trung bình ≥ 2.0", 2.0), ("Dưới 2.0", 0)]
    phan_bo, tren = {}, 99
    for ten, nguong in muc:
        phan_bo[ten] = sum(nguong <= c < tren for c in cpa)
        tren = nguong
    return {"so_sinh_vien": len(sinh_vien), "so_lan_hoc": len(lan_hoc),
            "theo_khoa": {k: sum(s["khoa"] == k for s in sinh_vien) for k in sorted({s["khoa"] for s in sinh_vien})},
            "theo_khoi": khoi, "cpa_tb": round(float(np.mean(cpa)), 2) if cpa else None, "phan_bo_cpa": phan_bo,
            "ti_le_f_chung": round(100 * float(np.mean([x["diem"] < 4 for x in lan_dau.values()])), 1),
            "diem_tb_chung": round(float(np.mean([x["diem"] for x in lan_dau.values()])), 2)}


# ======================= PHẦN DATABASE =======================

def doc_ctdt(conn, ma_ctdt):
    """Môn của CTĐT (kèm khối), quan hệ tiên quyết, mô đun, thang điểm — đọc từ database, không cố định ET1."""
    mon = [{"ma_hp": r[0], "so_tc": r[1], "ky": r[2], "bat_buoc": r[3], "ma_nhom": r[4], "tinh_cpa": r[5],
            "ma_khoi": r[6]} for r in conn.execute(
        """
        SELECT c.ma_hp, h.so_tc, c.ky_tu, c.bat_buoc, c.ma_nhom, n.tinh_cpa, h.ma_khoi
        FROM ctdt_hoc_phan c
        JOIN hoc_phan h      ON h.ma_hp = c.ma_hp
        JOIN nhom_hoc_phan n ON n.ma_ctdt = c.ma_ctdt AND n.ma_nhom = c.ma_nhom
        WHERE c.ma_ctdt = %s ORDER BY c.ma_hp
        """, (ma_ctdt,)).fetchall()]
    ma = {m["ma_hp"] for m in mon}
    tq = [{"ma_hp": r[0], "ma_hp_truoc": r[1], "loai": r[2]}
          for r in conn.execute("SELECT ma_hp, ma_hp_truoc, loai FROM tien_quyet WHERE ma_ctdt = %s",
                                (ma_ctdt,)).fetchall()
          if r[0] in ma and r[1] in ma]
    md = {}
    for r in conn.execute("SELECT ma_mo_dun, ma_hp FROM mo_dun_hoc_phan WHERE ma_ctdt = %s ORDER BY ma_hp",
                          (ma_ctdt,)).fetchall():
        md.setdefault(r[0], []).append(r[1])
    td = [{"chu": r[0], "tu": float(r[1]), "den": float(r[2]), "he4": float(r[3]), "qua_mon": r[4]}
          for r in conn.execute(
              """SELECT t.diem_chu, t.tu_diem, t.den_diem, t.diem_he_4, t.la_qua_mon
                 FROM chuong_trinh ct JOIN thang_diem t ON t.ma_quy_che = ct.ma_quy_che
                 WHERE ct.ma_ctdt = %s ORDER BY t.tu_diem DESC""", (ma_ctdt,)).fetchall()]
    return mon, tq, md, td


def xoa_du_lieu_gia(conn):
    """Xóa dữ liệu giả lập do script này sinh: CHỈ sinh viên vừa có la_du_lieu_gia = TRUE, vừa có mssv bắt đầu
    bằng "GL", vừa KHÔNG có tài khoản. Hai điều kiện sau để không bao giờ xóa nhầm người dùng thật.
    Trả số sinh viên đã xóa."""
    dk = "la_du_lieu_gia AND mssv LIKE %s AND NOT EXISTS (SELECT 1 FROM tai_khoan t WHERE t.mssv = sinh_vien.mssv)"
    mau = (TIEN_TO_MSSV + "%",)
    gia = f"SELECT mssv FROM sinh_vien WHERE {dk}"
    conn.execute(f"DELETE FROM du_doan_diem WHERE mssv IN ({gia})", mau)
    conn.execute(f"DELETE FROM ket_qua WHERE mssv IN ({gia})", mau)
    return conn.execute(f"DELETE FROM sinh_vien WHERE {dk}", mau).rowcount


def ghi_vao_db(conn, sinh_vien, lan_hoc, ma_ctdt):
    """Ghi sinh viên + điểm. Dùng COPY (nhanh hơn hàng chục nghìn câu INSERT)."""
    cac_ky = sorted({x["ma_hoc_ky"] for x in lan_hoc})
    for ky in cac_ky:                                # dữ liệu giả có kỳ cũ (2021…) chưa có trong bảng hoc_ky
        conn.execute("INSERT INTO hoc_ky (ma_hoc_ky, nam_bat_dau, ky) VALUES (%s, %s, %s) ON CONFLICT DO NOTHING",
                     (ky, int(ky[:4]), int(ky[4])))
    with conn.cursor() as cur:
        with cur.copy("COPY sinh_vien (mssv, ho_dem, ten, ma_ctdt, khoa, ma_mo_dun, la_du_lieu_gia) FROM STDIN") as cp:
            for s in sinh_vien:
                cp.write_row((s["mssv"], "Giả lập", f"SV {s['mssv'][len(TIEN_TO_MSSV):]}", ma_ctdt, s["khoa"],
                              s["ma_mo_dun"], True))
        with cur.copy("COPY ket_qua (mssv, ma_hp, ma_hoc_ky, diem_he_10) FROM STDIN") as cp:
            for x in lan_hoc:
                cp.write_row((x["mssv"], x["ma_hp"], x["ma_hoc_ky"], x["diem"]))


def in_tom_tat(t, ts):
    print(f"[DỮ LIỆU GIẢ LẬP — tham số: {ts['nguon']}]")
    print(f"Sinh viên: {t['so_sinh_vien']} {t['theo_khoa']}   Lần học: {t['so_lan_hoc']}")
    print(f"Điểm TB lần đầu: {t['diem_tb_chung']}   Tỷ lệ F lần đầu: {t['ti_le_f_chung']}%   CPA TB: {t['cpa_tb']}")
    print("Phân bố CPA: " + ", ".join(f"{k}: {v}" for k, v in t["phan_bo_cpa"].items()))
    print(f"{'Khối':<14}{'Lượt':>7}{'Điểm TB':>9}{'% F':>7}")
    for k in ts["do_kho_khoi"]:
        if k in t["theo_khoi"]:
            x = t["theo_khoi"][k]
            print(f"{k:<14}{x['so_luot']:>7}{x['diem_tb']:>9}{x['ti_le_f']:>7}")


def main():
    p = argparse.ArgumentParser(description="Sinh dữ liệu GIẢ LẬP cho ML")
    p.add_argument("--tham-so", default=FILE_THAM_SO, help="file tham số JSON")
    p.add_argument("--thu", action="store_true", help="chỉ in thống kê, không ghi database")
    p.add_argument("--xoa", action="store_true", help="xóa hết dữ liệu giả lập rồi dừng")
    p.add_argument("--so-sv", type=int, help="số sinh viên (mặc định theo file tham số)")
    a = p.parse_args()

    from backend.core.database import get_connection
    ts = doc_tham_so(a.tham_so)
    with get_connection() as conn:
        if a.xoa:
            print(f"Đã xóa {xoa_du_lieu_gia(conn)} sinh viên giả lập.")
            return
        mon, tq, md, td = doc_ctdt(conn, ts["ma_ctdt"])
    sv, lh = sinh_bang_diem(mon, tq, md, ts, a.so_sv)
    in_tom_tat(tom_tat(sv, lh, mon, td), ts)
    if a.thu:
        print("(Chạy thử: không ghi database)")
        return
    with get_connection() as conn:                  # một transaction: lỗi giữa chừng thì không đổi gì
        da_xoa = xoa_du_lieu_gia(conn)
        ghi_vao_db(conn, sv, lh, ts["ma_ctdt"])
    print(f"Đã xóa {da_xoa} sinh viên giả cũ, ghi {len(sv)} sinh viên và {len(lh)} lần học GIẢ LẬP.")


if __name__ == "__main__":
    main()

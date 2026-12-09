"""Sinh seed.sql từ các file CSV: thang_diem.csv; mỗi CTĐT một bộ hoc_phan_<X>.csv, mo_dun_<X>.csv, tien_quyet_<X>.csv
(X = ET1 cho K69 trở về trước, ET1_K70 cho K70 trở đi); khoi_kien_thuc.csv, khoi_hoc_phan_ET1.csv (khối của mọi học phần)."""
import csv, sys, os

src = sys.argv[1] if len(sys.argv) > 1 else "."
out = sys.argv[2] if len(sys.argv) > 2 else "seed.sql"

def q(v):
    if v is None:
        return "NULL"
    if isinstance(v, bool):
        return "TRUE" if v else "FALSE"
    if isinstance(v, (int, float)):
        return str(v)
    return "'" + str(v).replace("'", "''") + "'"

def rows(path):
    with open(os.path.join(src, path), encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

GROUP = {  # tên nhóm trong CSV -> (mã nhóm, tên, tc yêu cầu, số hp yêu cầu, tính CPA)
    "Lý luận chính trị + Pháp luật đại cương": ("LLCT", "Lý luận chính trị + Pháp luật đại cương", 13, None, True),
    "Toán và Khoa học cơ bản": ("TOAN_KHCB", "Toán và Khoa học cơ bản", 32, None, True),
    "Cơ sở và cốt lõi ngành": ("CS_COTLOI", "Cơ sở và cốt lõi ngành", 49, None, True),
    "Kiến thức bổ trợ": ("BO_TRO", "Kiến thức bổ trợ", 9, None, True),
    "Mô đun chuyên sâu (chọn 1)": ("MO_DUN", "Mô đun chuyên sâu (chọn 1 mô đun)", 15, None, True),
    "Tốt nghiệp": ("TOT_NGHIEP", "Thực tập và đồ án tốt nghiệp", 8, None, True),
    "Ngoại ngữ (không tính CPA)": ("NGOAI_NGU", "Ngoại ngữ", 0, None, False),
    "Giáo dục Quốc phòng - An ninh (không tính CPA)": ("GDQP", "Giáo dục Quốc phòng - An ninh", 0, None, False),
    "Giáo dục thể chất (không tính CPA)": ("GDTC", "Giáo dục thể chất", 0, 5, False),
}

L = ["-- Seed data cho ngành ET1 (sinh tự động bởi gen_seed.py)", "BEGIN;", ""]

L.append("INSERT INTO quy_che VALUES ('HUST', 'Quy chế đào tạo ĐHBK Hà Nội (áp dụng cho K69)', 5.00, 2.00);")
for r in rows("thang_diem.csv"):
    L.append(f"INSERT INTO thang_diem VALUES ('HUST', {q(r['diem_chu'])}, {r['tu_diem']}, {r['den_diem']}, {r['he_4']}, {q(r['diem_chu'] != 'F')});")
for ten, bac, cpa in [("Xuất sắc", 1, 3.6), ("Giỏi", 2, 3.2), ("Khá", 3, 2.5), ("Trung bình", 4, 2.0)]:
    L.append(f"INSERT INTO xep_loai_tot_nghiep VALUES ('HUST', {q(ten)}, {bac}, {cpa});")
L.append("")
# ---- Các CTĐT. Mỗi CTĐT có bộ CSV riêng (hau_to), áp dụng cho một dải khóa; học phần dùng chung bảng hoc_phan.
#      ET1-K70 (từ K70): MI2036, ET3231, ET3242, ET4712 thay MI2020, ET3230, ET3241, ET3260; mô đun 7 môn / 21 TC.
CTDT = [
    # ma_ctdt, tên, hậu tố file, tổng TC tính CPA, TC mô đun, khóa từ, khóa đến
    ("ET1", "Kỹ thuật Điện tử - Viễn thông", "ET1", 126, 15, None, 69),
    ("ET1-K70", "Kỹ thuật Điện tử - Viễn thông (K70 trở đi)", "ET1_K70", 132, 21, 70, None),
]
CTDT = [c for c in CTDT if os.path.exists(os.path.join(src, f"hoc_phan_{c[2]}.csv"))]

for ma_ctdt, ten_ctdt, _, tong, _, khoa_tu, khoa_den in CTDT:
    L.append("INSERT INTO chuong_trinh (ma_ctdt, ten_ctdt, ma_quy_che, tong_tc, ma_nganh, khoa_tu, khoa_den) "
             f"VALUES ({q(ma_ctdt)}, {q(ten_ctdt)}, 'HUST', {tong}, 'ET1', {q(khoa_tu)}, {q(khoa_den)});")
    for ma, ten, tc, sohp, cpa in GROUP.values():
        if ma == "MO_DUN":
            tc = [c for c in CTDT if c[0] == ma_ctdt][0][4]
        L.append(f"INSERT INTO nhom_hoc_phan VALUES ({q(ma_ctdt)}, {q(ma)}, {q(ten)}, {tc}, {q(sohp)}, {q(cpa)});")
    L.append("")

# ---- Khối kiến thức (chặng 6, ML): nhóm môn theo NỘI DUNG (Toán, Tín hiệu, Lập trình...) ----
co_khoi = os.path.exists(os.path.join(src, "khoi_kien_thuc.csv"))
khoi = rows("khoi_kien_thuc.csv") if co_khoi else []
for r in khoi:
    L.append(f"INSERT INTO khoi_kien_thuc VALUES ({q(r['ma_khoi'])}, {q(r['ten_khoi'])}, {int(r['thu_tu'])});")
L.append("")

# Học phần: gộp mọi CTĐT, mỗi mã một dòng; cùng mã mà khác tên / số TC giữa các CTĐT → dừng
hp_cua = {c[0]: rows(f"hoc_phan_{c[2]}.csv") for c in CTDT}
hp_chung = {}
for ma_ctdt, ds in hp_cua.items():
    for r in ds:
        cu = hp_chung.get(r["ma_hp"])
        if cu and (cu["so_tc"], cu["ten_hp"]) != (r["so_tc"], r["ten_hp"]):
            sys.exit(f"{r['ma_hp']}: tên / số TC khác nhau giữa các CTĐT")
        hp_chung.setdefault(r["ma_hp"], r)
for r in hp_chung.values():
    L.append(f"INSERT INTO hoc_phan VALUES ({q(r['ma_hp'])}, {q(r['ten_hp'])}, {int(r['so_tc'])});")
L.append("")

# Môn → khối. Kiểm tra: mã khối có thật, mã môn có thật, không gán 2 lần, mọi môn TÍNH CPA đều có khối
# (môn không tính CPA — ngoại ngữ, GDQP, GDTC — để trống: ML không dùng).
if co_khoi and os.path.exists(os.path.join(src, "khoi_hoc_phan_ET1.csv")):
    ma_khoi = {r["ma_khoi"] for r in khoi}
    da_gan = {}
    for i, r in enumerate(rows("khoi_hoc_phan_ET1.csv"), start=2):
        m, kh = r["ma_hp"].strip(), r["ma_khoi"].strip()
        if kh not in ma_khoi:
            sys.exit(f"khoi_hoc_phan_ET1.csv dòng {i}: khối '{kh}' không có trong khoi_kien_thuc.csv")
        if m not in hp_chung:
            sys.exit(f"khoi_hoc_phan_ET1.csv dòng {i}: mã học phần '{m}' không có trong các file hoc_phan_*.csv")
        if m in da_gan:
            sys.exit(f"khoi_hoc_phan_ET1.csv dòng {i}: {m} đã gán khối {da_gan[m]}")
        da_gan[m] = kh
        L.append(f"UPDATE hoc_phan SET ma_khoi = {q(kh)} WHERE ma_hp = {q(m)};")
    thieu = [r["ma_hp"] for r in hp_chung.values() if r["tinh_cpa"] == "1" and r["ma_hp"] not in da_gan]
    if thieu:
        sys.exit("Môn tính CPA chưa có khối: " + ", ".join(thieu))
    print(f"khoi: {len(khoi)} khối, {len(da_gan)} môn")
    L.append("")

for ma_ctdt, _, hau_to, *_ in CTDT:
    for r in hp_cua[ma_ctdt]:
        ky = [int(k) for k in r["ky_hoc_khuyen_nghi"].split(",") if k.strip()]
        ky_tu, ky_den = (min(ky), max(ky)) if ky else (None, None)
        L.append(f"INSERT INTO ctdt_hoc_phan VALUES ({q(ma_ctdt)}, {q(r['ma_hp'])}, {q(GROUP[r['nhom']][0])}, {q(ky_tu)}, {q(ky_den)}, {q(r['bat_buoc'] == '1')});")
    L.append("")

    known = {r["ma_hp"] for r in hp_cua[ma_ctdt]}
    md = rows(f"mo_dun_{hau_to}.csv")
    for name in dict.fromkeys(r["mo_dun"] for r in md):
        code = "MD" + name.split()[-1]
        L.append(f"INSERT INTO mo_dun VALUES ({q(ma_ctdt)}, {q(code)}, {q(name)});")
    for r in md:
        if r["ma_hp"] not in known:
            sys.exit(f"mo_dun_{hau_to}.csv: {r['ma_hp']} không có trong hoc_phan_{hau_to}.csv")
        L.append(f"INSERT INTO mo_dun_hoc_phan VALUES ({q(ma_ctdt)}, {q('MD' + r['mo_dun'].split()[-1])}, {q(r['ma_hp'])});")
    L.append("")

for nam in range(2024, 2030):
    for ky in (1, 2, 3):
        L.append(f"INSERT INTO hoc_ky VALUES ('{nam}{ky}', {nam}, {ky});")
L.append("")

# ---- Tiên quyết / học trước / song hành: RIÊNG từng CTĐT (điều kiện của K70 không áp cho K69) ----
for ma_ctdt, _, hau_to, *_ in CTDT:
    ten_file = f"tien_quyet_{hau_to}.csv"
    if not os.path.exists(os.path.join(src, ten_file)):
        continue
    known = {r["ma_hp"] for r in hp_cua[ma_ctdt]}
    tq = [r for r in rows(ten_file) if r.get("ma_hp", "").strip()]
    graph = {}
    for i, r in enumerate(tq, start=2):
        a, b, loai = r["ma_hp"].strip(), r["ma_hp_dieu_kien"].strip(), r["loai"].strip()
        if loai not in ("tien_quyet", "hoc_truoc", "song_hanh"):
            sys.exit(f"{ten_file} dòng {i}: loai '{loai}' không hợp lệ (tien_quyet | hoc_truoc | song_hanh)")
        for m in (a, b):
            if m not in known:
                sys.exit(f"{ten_file} dòng {i}: mã học phần '{m}' không có trong hoc_phan_{hau_to}.csv")
        if a == b:
            sys.exit(f"{ten_file} dòng {i}: môn không thể là điều kiện của chính nó")
        if loai != "song_hanh":
            graph.setdefault(a, set()).add(b)
        L.append(f"INSERT INTO tien_quyet (ma_ctdt, ma_hp, ma_hp_truoc, loai) VALUES ({q(ma_ctdt)}, {q(a)}, {q(b)}, {q(loai)});")
    # Phát hiện vòng lặp (A cần B, B lại cần A) — Planner sẽ không xếp được
    state = {}
    def visit(n, path):
        state[n] = 1
        for m in graph.get(n, ()):
            if state.get(m) == 1:
                sys.exit("Vòng lặp tiên quyết: " + " -> ".join(path + [n, m]))
            if m not in state:
                visit(m, path + [n])
        state[n] = 2
    for n in list(graph):
        if n not in state:
            visit(n, [])
    print(f"tien_quyet {ma_ctdt}: {len(tq)} dòng")
    L.append("")

L += ["", "COMMIT;", ""]
open(out, "w", encoding="utf-8").write("\n".join(L))
print(f"Wrote {out}: {len(L)} lines")

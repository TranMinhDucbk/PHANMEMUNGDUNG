"""Sinh seed.sql từ các file CSV (hoc_phan_ET1.csv, mo_dun_ET1.csv, thang_diem.csv, tien_quyet_ET1.csv,
khoi_kien_thuc.csv, khoi_hoc_phan_ET1.csv)."""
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
L.append("INSERT INTO chuong_trinh VALUES ('ET1', 'Kỹ thuật Điện tử - Viễn thông', 'HUST', 126);")
for ma, ten, tc, sohp, cpa in GROUP.values():
    L.append(f"INSERT INTO nhom_hoc_phan VALUES ('ET1', {q(ma)}, {q(ten)}, {tc}, {q(sohp)}, {q(cpa)});")
L.append("")

# ---- Khối kiến thức (chặng 6, ML): nhóm môn theo NỘI DUNG (Toán, Tín hiệu, Lập trình...) ----
co_khoi = os.path.exists(os.path.join(src, "khoi_kien_thuc.csv"))
khoi = rows("khoi_kien_thuc.csv") if co_khoi else []
for r in khoi:
    L.append(f"INSERT INTO khoi_kien_thuc VALUES ({q(r['ma_khoi'])}, {q(r['ten_khoi'])}, {int(r['thu_tu'])});")
L.append("")

hp = rows("hoc_phan_ET1.csv")
for r in hp:
    L.append(f"INSERT INTO hoc_phan VALUES ({q(r['ma_hp'])}, {q(r['ten_hp'])}, {int(r['so_tc'])});")
L.append("")

# Môn → khối. Kiểm tra: mã khối có thật, mã môn có thật, không gán 2 lần, mọi môn TÍNH CPA đều có khối
# (môn không tính CPA — ngoại ngữ, GDQP, GDTC — để trống: ML không dùng).
if co_khoi and os.path.exists(os.path.join(src, "khoi_hoc_phan_ET1.csv")):
    ma_khoi = {r["ma_khoi"] for r in khoi}
    known = {r["ma_hp"] for r in hp}
    da_gan = {}
    for i, r in enumerate(rows("khoi_hoc_phan_ET1.csv"), start=2):
        m, kh = r["ma_hp"].strip(), r["ma_khoi"].strip()
        if kh not in ma_khoi:
            sys.exit(f"khoi_hoc_phan_ET1.csv dòng {i}: khối '{kh}' không có trong khoi_kien_thuc.csv")
        if m not in known:
            sys.exit(f"khoi_hoc_phan_ET1.csv dòng {i}: mã học phần '{m}' không có trong hoc_phan_ET1.csv")
        if m in da_gan:
            sys.exit(f"khoi_hoc_phan_ET1.csv dòng {i}: {m} đã gán khối {da_gan[m]}")
        da_gan[m] = kh
        L.append(f"UPDATE hoc_phan SET ma_khoi = {q(kh)} WHERE ma_hp = {q(m)};")
    thieu = [r["ma_hp"] for r in hp if r["tinh_cpa"] == "1" and r["ma_hp"] not in da_gan]
    if thieu:
        sys.exit("Môn tính CPA chưa có khối: " + ", ".join(thieu))
    print(f"khoi: {len(khoi)} khối, {len(da_gan)} môn")
    L.append("")
for r in hp:
    ky = [int(k) for k in r["ky_hoc_khuyen_nghi"].split(",") if k.strip()]
    ky_tu, ky_den = (min(ky), max(ky)) if ky else (None, None)
    L.append(f"INSERT INTO ctdt_hoc_phan VALUES ('ET1', {q(r['ma_hp'])}, {q(GROUP[r['nhom']][0])}, {q(ky_tu)}, {q(ky_den)}, {q(r['bat_buoc'] == '1')});")
L.append("")

md = rows("mo_dun_ET1.csv")
for name in dict.fromkeys(r["mo_dun"] for r in md):
    code = "MD" + name.split()[-1]
    L.append(f"INSERT INTO mo_dun VALUES ('ET1', {q(code)}, {q(name)});")
for r in md:
    L.append(f"INSERT INTO mo_dun_hoc_phan VALUES ('ET1', {q('MD' + r['mo_dun'].split()[-1])}, {q(r['ma_hp'])});")
L.append("")

for nam in range(2024, 2030):
    for ky in (1, 2, 3):
        L.append(f"INSERT INTO hoc_ky VALUES ('{nam}{ky}', {nam}, {ky});")
L.append("")

# ---- Tiên quyết / học trước / song hành (file có thể chưa có hoặc đang trống) ----
tq_path = os.path.join(src, "tien_quyet_ET1.csv")
if os.path.exists(tq_path):
    known = {r["ma_hp"] for r in hp}
    tq = [r for r in rows("tien_quyet_ET1.csv") if r.get("ma_hp", "").strip()]
    graph = {}
    for i, r in enumerate(tq, start=2):
        a, b, loai = r["ma_hp"].strip(), r["ma_hp_dieu_kien"].strip(), r["loai"].strip()
        if loai not in ("tien_quyet", "hoc_truoc", "song_hanh"):
            sys.exit(f"tien_quyet_ET1.csv dòng {i}: loai '{loai}' không hợp lệ (tien_quyet | hoc_truoc | song_hanh)")
        for m in (a, b):
            if m not in known:
                sys.exit(f"tien_quyet_ET1.csv dòng {i}: mã học phần '{m}' không có trong hoc_phan_ET1.csv")
        if a == b:
            sys.exit(f"tien_quyet_ET1.csv dòng {i}: môn không thể là điều kiện của chính nó")
        if loai != "song_hanh":
            graph.setdefault(a, set()).add(b)
        L.append(f"INSERT INTO tien_quyet VALUES ({q(a)}, {q(b)}, {q(loai)});")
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
    print(f"tien_quyet: {len(tq)} dòng")

L += ["", "COMMIT;", ""]
open(out, "w", encoding="utf-8").write("\n".join(L))
print(f"Wrote {out}: {len(L)} lines")

"""Xếp thời khóa biểu bằng QUAY LUI (backtracking) có cắt nhánh. Python thuần, không SQL.

Đầu vào: danh sách lớp đã đọc từ file TKB (doc_tkb.py), các môn muốn học, lớp sinh viên tự chọn
(cố định), giờ bận (bắt buộc né), ngày muốn nghỉ (ưu tiên né).
Đầu ra: vài phương án tốt nhất, mỗi phương án là một lựa chọn lớp cho từng môn, không trùng lịch.

Mỗi môn sinh ra các "gói lớp" (một lựa chọn hợp lệ của môn đó):
  - lớp LT+BT, TT, ĐA, BT/TH đứng riêng … → gói 1 lớp
  - lớp LT có lớp con (BT/TH có Mã_lớp_kèm = mã LT) → gói [LT + 1 lớp con]
  - môn cần thí nghiệm (Cần_TN) → thêm một BIẾN riêng "<mã môn>/TN" chọn 1 lớp TN
    (tách riêng thay vì nhân gói chính × lớp TN: ít nhánh hơn, cắt nhánh sớm hơn)
Quay lui: lần lượt gán gói cho từng biến (biến ít gói nhất trước), gặp trùng lịch / giờ bận thì quay lại.
Cắt nhánh: khi đã có đủ số phương án cần, nhánh nào điểm tạm đã tệ hơn phương án tệ nhất thì bỏ."""
import heapq
import itertools

TOI = 17 * 60 + 30                   # buổi bắt đầu từ 17:30 tính là học tối
SO_NUT_TOI_DA = 300_000              # giới hạn số lần thử, tránh chạy quá lâu


def _lop_day(l):
    return l["sl_max"] is not None and l["sl_dk"] is not None and l["sl_dk"] >= l["sl_max"]


def cac_goi(lop_cua_mon):
    """Trả (gói chính, gói TN). Mỗi gói là list lớp."""
    theo_ma = {l["ma_lop"]: l for l in lop_cua_mon}
    con = {}
    for l in lop_cua_mon:
        if l["ma_lop_kem"] and l["ma_lop_kem"] in theo_ma:
            con.setdefault(l["ma_lop_kem"], []).append(l)
    chinh, tn = [], []
    for l in lop_cua_mon:
        if l["loai"] == "TN":
            tn.append([l])
        elif l["ma_lop_kem"] and l["ma_lop_kem"] in theo_ma:
            continue                                    # lớp con: chỉ đi cùng lớp cha
        elif l["ma_lop"] in con:
            chinh += [[l, c] for c in con[l["ma_lop"]]]
        else:
            chinh.append([l])
    can_tn = any(l["can_tn"] for l in lop_cua_mon) and bool(tn)
    return chinh, (tn if can_tn else [])


def _mau_lich(goi):
    """"Dấu vân tay" lịch của một gói: các buổi (thứ, giờ, tuần) không tính phòng.
    Hai gói cùng mẫu lịch là như nhau với việc xếp TKB (chỉ khác phòng / nhóm) → gộp lại."""
    return tuple(sorted((b["thu"], b["bat_dau"], b["ket_thuc"], tuple(sorted(b["tuan"])))
                        for l in goi for b in l["buoi"]))


def gop_goi_trung_lich(goi):
    """Gộp các gói cùng mẫu lịch: giữ 1 gói đại diện (ưu tiên lớp còn chỗ), nhớ các gói thay thế.
    Ví dụ SSH1141 có 75 cặp LT+BT nhưng chỉ ~vài chục khung giờ khác nhau → ít nhánh hơn hẳn."""
    nhom = {}
    for g in goi:
        nhom.setdefault(_mau_lich(g), []).append(g)
    ket = []
    for ds in nhom.values():
        ds.sort(key=lambda g: sum(_lop_day(l) for l in g))
        ket.append({"goi": ds[0], "thay_the": ds[1:]})
    return ket


def _trung(buoi_a, buoi_b):
    return (buoi_a["thu"] == buoi_b["thu"] and buoi_a["bat_dau"] < buoi_b["ket_thuc"]
            and buoi_b["bat_dau"] < buoi_a["ket_thuc"] and not buoi_a["tuan"].isdisjoint(buoi_b["tuan"]))


def _trung_gio_ban(buoi, gio_ban):
    return any(buoi["thu"] == g["thu"] and buoi["bat_dau"] < g["ket_thuc"] and g["bat_dau"] < buoi["ket_thuc"]
               for g in gio_ban)


def diem_phuong_an(cac_buoi, ngay_nghi, so_bo_qua=0, so_lop_day=0):
    """Điểm để xếp hạng (càng NHỎ càng tốt, so từ trái sang phải):
    (môn không xếp được, ngày phải đi học trong ngày muốn nghỉ, lớp đã đầy,
     số ngày lên trường, số buổi tối, tổng phút trống giữa các buổi trong ngày)."""
    theo_ngay = {}
    for b in cac_buoi:
        theo_ngay.setdefault(b["thu"], []).append(b)
    trong = 0
    for ds in theo_ngay.values():
        ds = sorted(ds, key=lambda b: b["bat_dau"])
        ket_thuc = ds[0]["ket_thuc"]
        for b in ds[1:]:
            trong += max(0, b["bat_dau"] - ket_thuc)
            ket_thuc = max(ket_thuc, b["ket_thuc"])
    return (so_bo_qua, len(set(theo_ngay) & set(ngay_nghi)), so_lop_day, len(theo_ngay),
            sum(1 for b in cac_buoi if b["bat_dau"] >= TOI), trong)


def xep(mon_tkb, danh_sach_mon, co_dinh=None, gio_ban=(), ngay_nghi=(), so_phuong_an=5):
    """mon_tkb: kết quả doc_tkb()["mon"];  danh_sach_mon: [ma_hp];
    co_dinh: {ma_hp: [ma_lop, ...]} — gói của môn đó phải chứa các lớp này (sinh viên tự chọn);
    gio_ban: [{thu, bat_dau, ket_thuc}] (phút);  ngay_nghi: tập thứ (2–8).
    Trả {"phuong_an": [...], "khong_mo": [...], "khong_xep_duoc": [...], "da_xet_het": bool}."""
    co_dinh = co_dinh or {}
    khong_mo, khong_xep, bien = [], [], []      # bien: (tên, ma_hp, la_tn, [gói hợp lệ])
    for ma in dict.fromkeys(danh_sach_mon):     # bỏ trùng, giữ thứ tự
        if ma not in mon_tkb:
            khong_mo.append(ma)
            continue
        chinh, tn = cac_goi(mon_tkb[ma]["lop"])
        chon = set(co_dinh.get(ma, []))
        # Môn cần thí nghiệm: trường chỉ cho đăng ký khi có ĐỦ lớp chính (LT/BT) VÀ lớp TN.
        # Một phần không xếp được (trùng giờ bận) → cả môn không xếp được, không giữ phần còn lại.
        cac_phan, loi = [], None
        for ten, goi, la_tn in ((ma, chinh, False), (ma + "/TN", tn, True)):
            if not goi:
                continue
            # Lớp sinh viên tự chọn: chỉ giữ gói chứa lớp đó (nếu lớp chọn thuộc loại gói này)
            ma_trong_goi = {l["ma_lop"] for g in goi for l in g}
            if chon & ma_trong_goi:
                goi = [g for g in goi if chon & {l["ma_lop"] for l in g}]
            # Giờ bận là bắt buộc: bỏ gói có buổi trùng giờ bận
            goi = [g for g in goi if not any(_trung_gio_ban(b, gio_ban) for l in g for b in l["buoi"])]
            if not goi:
                loi = loi or {"ma_hp": ma, "phan": "thí nghiệm" if la_tn else "lớp chính",
                              "ly_do": "mọi lớp đều trùng giờ bận" if not (chon & ma_trong_goi) else "lớp đã chọn trùng giờ bận"}
                continue
            cac_phan.append((ten, ma, la_tn, gop_goi_trung_lich(goi)))
        if loi:
            khong_xep.append(loi)
        else:
            bien.extend(cac_phan)

    # Biến ít lựa chọn trước (dễ cắt nhánh sớm); trong mỗi biến, gói còn chỗ + ít ngày trước
    bien.sort(key=lambda x: len(x[3]))
    for _, _, _, goi in bien:
        goi.sort(key=lambda x: (sum(_lop_day(l) for l in x["goi"]), len({b["thu"] for l in x["goi"] for b in l["buoi"]})))

    # Biến chính (lớp lý thuyết/bài tập…) xếp bằng quay lui; biến thí nghiệm (vài tuần, ít khi trùng)
    # gán sau ở mỗi lá bằng quay lui nhỏ, ưu tiên ngày đã đi học → không làm bùng số nhánh.
    bien_chinh = [b for b in bien if not b[2]]
    bien_tn = [b for b in bien if b[2]]

    tot = []                       # heap các phương án tốt nhất: (-điểm, thứ tự, khóa, lựa chọn)
    da_co = {}                     # khóa mẫu lịch → mục trong heap (bỏ phương án trùng y lịch)
    dem = itertools.count()
    so_nut = 0
    chon_hien_tai, buoi_hien_tai = [], []

    def so_day(chon):
        return sum(_lop_day(l) for _, x in chon if x for l in x["goi"])

    def gan_tn(cho_phep_bo):
        """Gán lớp thí nghiệm cho từng môn cần TN (môn đã bỏ ở lớp chính thì bỏ luôn TN).
        Trả (các lựa chọn TN, các buổi, 0) hoặc None nếu có môn không chen được lớp TN nào."""
        ket, buoi = [], list(buoi_hien_tai)

        # Môn nào lớp chính đã bị bỏ (xếp không được) thì không cần lớp TN của môn đó
        da_bo = {ten for ten, x in chon_hien_tai if x is None}

        def tiep(j, bo):
            if j == len(bien_tn):
                return bo
            ten, ma, _, goi = bien_tn[j]
            if ma in da_bo:
                ket.append((ten, None))
                kq = tiep(j + 1, bo)
                if kq is None:
                    ket.pop()
                return kq
            ngay = {b["thu"] for b in buoi}
            for x in sorted(goi, key=lambda x: (len({b["thu"] for l in x["goi"] for b in l["buoi"]} - ngay),
                                                len({b["thu"] for l in x["goi"] for b in l["buoi"]} & set(ngay_nghi)),
                                                sum(_lop_day(l) for l in x["goi"]))):
                moi = [b for l in x["goi"] for b in l["buoi"]]
                if any(_trung(a, b) for a in moi for b in buoi):
                    continue
                ket.append((ten, x))
                buoi.extend(moi)
                kq = tiep(j + 1, bo)
                if kq is not None:
                    return kq
                del buoi[len(buoi) - len(moi):]
                ket.pop()
            # Không có lớp TN nào vừa → KHÔNG được giữ lớp chính một mình (trường không cho đăng ký):
            # nhánh này hỏng, quay lui để chọn lớp chính khác, hoặc (khi cho phép bỏ) bỏ cả môn ở lớp chính.
            return None

        bo = tiep(0, 0)
        return None if bo is None else (ket, buoi, bo)

    def thu(i, so_bo_qua, cho_phep_bo):
        nonlocal so_nut
        so_nut += 1
        if so_nut > SO_NUT_TOI_DA:
            return
        if len(tot) >= so_phuong_an:
            # Cắt nhánh: 5 thành phần đầu của điểm (bỏ qua, ngày nghỉ, lớp đầy, số ngày, buổi tối)
            # chỉ TĂNG khi thêm lớp → nhánh đã tệ hơn phương án tệ nhất đang giữ thì không thể khá hơn
            tam = diem_phuong_an(buoi_hien_tai, ngay_nghi, so_bo_qua, so_day(chon_hien_tai))[:5]
            if tam > tuple(-v for v in tot[0][0])[:5]:
                return
        if i == len(bien_chinh):
            tn = gan_tn(cho_phep_bo)
            if tn is None:
                return
            chon_tn, buoi_du, bo_tn = tn
            chon = list(chon_hien_tai) + chon_tn
            d = diem_phuong_an(buoi_du, ngay_nghi, so_bo_qua + bo_tn, so_day(chon))
            khoa = tuple(_mau_lich(x["goi"]) if x else None for _, x in chon_hien_tai)
            if khoa in da_co:                       # cùng lịch lớp chính với một phương án đã có
                cu = da_co[khoa]
                if d >= tuple(-v for v in cu[0]):
                    return
                tot.remove(cu)
                heapq.heapify(tot)
            muc = (tuple(-v for v in d), next(dem), khoa, chon)
            if len(tot) < so_phuong_an:
                heapq.heappush(tot, muc)
            elif d < tuple(-v for v in tot[0][0]):
                da_co.pop(tot[0][2], None)
                heapq.heapreplace(tot, muc)
            else:
                return
            da_co[khoa] = muc
            return
        ten, ma, la_tn, goi = bien_chinh[i]
        for x in goi:
            g = x["goi"]
            moi = [b for l in g for b in l["buoi"]]
            if any(_trung(a, b) for a in moi for b in buoi_hien_tai):
                continue
            chon_hien_tai.append((ten, x))
            buoi_hien_tai.extend(moi)
            thu(i + 1, so_bo_qua, cho_phep_bo)
            del buoi_hien_tai[len(buoi_hien_tai) - len(moi):]
            chon_hien_tai.pop()
        if cho_phep_bo:                                   # không xếp được môn này → bỏ qua
            chon_hien_tai.append((ten, None))
            thu(i + 1, so_bo_qua + 1, cho_phep_bo)
            chon_hien_tai.pop()

    if bien:
        thu(0, 0, False)
        if not tot:
            # Không có phương án đủ môn → xếp được nhiều môn nhất có thể (chỉ giữ phương án bỏ ít môn nhất)
            so_nut = 0
            thu(0, 0, True)
            if tot:
                it_nhat = min(-m[0][0] for m in tot)
                tot = [m for m in tot if -m[0][0] == it_nhat]

    phuong_an = []
    for am_diem, _, _, chon in sorted(tot, key=lambda x: tuple(-v for v in x[0])):
        d = tuple(-v for v in am_diem)
        lop_ra, bo = [], []
        for ten, x in chon:
            ma = ten.split("/")[0]
            if x is None:
                if "/" not in ten:               # bỏ môn = bỏ cả lớp chính lẫn TN, chỉ ghi tên môn một lần
                    bo.append(ten)
                continue
            for k, l in enumerate(x["goi"]):
                lop_ra.append({"ma_hp": ma, "ten_hp": mon_tkb[ma]["ten_hp"], "ma_lop": l["ma_lop"],
                               "loai": l["loai"], "day": _lop_day(l), "co_dinh": l["ma_lop"] in co_dinh.get(ma, []),
                               # lớp khác cùng giờ học (chỉ khác phòng/nhóm) — chọn lớp nào cũng được
                               "lop_cung_gio": [t[k]["ma_lop"] for t in x["thay_the"]][:10],
                               "buoi": [{**b, "tuan": sorted(b["tuan"])} for b in l["buoi"]]})
        phuong_an.append({"lop": sorted(lop_ra, key=lambda x: (x["ma_hp"], x["ma_lop"])), "bo_qua": bo,
                          "diem": dict(zip(("bo_qua", "ngay_nghi_phai_hoc", "lop_day", "so_ngay", "buoi_toi",
                                            "phut_trong"), d))})
    return {"phuong_an": phuong_an, "khong_mo": khong_mo, "khong_xep_duoc": khong_xep,
            "da_xet_het": so_nut <= SO_NUT_TOI_DA}

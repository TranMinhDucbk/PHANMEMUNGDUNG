"""Tầng service: Planner — xếp mọi môn còn thiếu vào các kỳ cho đến khi tốt nghiệp.
Python thuần, không SQL, không lưu gì (lưu kế hoạch ở planner_service, bước 6).

Thuật toán THAM LAM (greedy), đi lần lượt từng kỳ:
  mỗi kỳ chọn các môn (1) chưa xong, (2) đủ điều kiện tiên quyết, (3) mở kỳ đó,
  theo thứ tự ưu tiên, cho tới khi đầy giới hạn tín chỉ.
Tham lam = mỗi bước chọn cái tốt nhất lúc đó, không quay lại sửa. Không đảm bảo tối ưu tuyệt đối
nhưng nhanh, dễ hiểu, và với CTĐT ~120 môn cho kết quả hợp lý."""
from backend.services import dieu_kien as hp_dieu_kien   # tên "dieu_kien" đã dùng cho điều kiện tiên quyết
from backend.services.gpa_engine import quy_doi, diem_tot_nhat

# Quy chế: kỳ chính 12–24 TC; đang bị CẢNH CÁO học vụ thì kỳ tới 8–14 TC; kỳ hè tối đa 8 TC.
# Sinh viên tự chọn số TC trong các mức này.
TC_TOI_THIEU_KY_CHINH = 12
TC_TOI_DA_KY_CHINH = 24
TC_TOI_THIEU_CANH_CAO = 8
TC_TOI_DA_CANH_CAO = 14
TC_TOI_DA_KY_HE = 8

# Kịch bản (bảng ke_hoach.kich_ban). Số tín chỉ mỗi kỳ do SINH VIÊN TỰ CHỌN (≤ mức quy chế ở trên);
# kịch bản chỉ quyết định cách xếp:
#   hoc_vuot: được học môn sớm hơn kỳ khuyến nghị;  cai_thien_ky_he: xếp học cải thiện vào kỳ hè
KICH_BAN = {
    "ra_truong_som": {"cai_thien_ky_he": False, "hoc_vuot": True},
    "gian_tai":      {"cai_thien_ky_he": False, "hoc_vuot": False},
    "nang_cpa":      {"cai_thien_ky_he": True,  "hoc_vuot": False},
    "tuy_chinh":     {"cai_thien_ky_he": False, "hoc_vuot": False},
}
HE4_CAN_CAI_THIEN = 3.0      # nâng CPA: môn dưới B được xếp học cải thiện vào kỳ hè
SO_KY_TOI_DA = 30            # tối đa 30 kỳ (10 năm, kể cả hè): chặn vòng lặp vô hạn, ví dụ tiên quyết vòng tròn
NHOM_TOT_NGHIEP = "TOT_NGHIEP"
TOT_NGHIEP = {"datn": ["ET4900", "ET3270"], "nghien_cuu": ["ET4920"]}


def ky_tiep_theo(ma_hoc_ky):
    """20251 → 20252 → 20253 (hè) → 20261."""
    nam, ky = int(ma_hoc_ky[:4]), int(ma_hoc_ky[4])
    return f"{nam}{ky + 1}" if ky < 3 else f"{nam + 1}1"


def ky_hien_tai_theo_ngay(ngay):
    """Kỳ đang diễn ra theo lịch năm học HUST (ước lượng, sinh viên đổi được):
    tháng 9–12 và tháng 1 → HK1; tháng 2–6 → HK2; tháng 7–8 → kỳ hè. Năm học bắt đầu từ tháng 9.
    6/12/2026 → '20261';  15/1/2027 → '20261';  3/3/2027 → '20262';  10/7/2027 → '20263'."""
    nam = ngay.year if ngay.month >= 9 else ngay.year - 1
    ky = 1 if ngay.month >= 9 or ngay.month == 1 else (2 if ngay.month <= 6 else 3)
    return f"{nam}{ky}"


def ky_chinh_sau(ma_hoc_ky):
    """Kỳ chính (HK1/HK2) ngay sau một kỳ, bỏ qua kỳ hè: 20261 → 20262; 20262 → 20271; 20263 → 20271."""
    ky = ky_tiep_theo(ma_hoc_ky)
    return ky_tiep_theo(ky) if ky.endswith("3") else ky


def thu_tu_ky(ma_hoc_ky, khoa):
    """Kỳ thứ mấy của khóa học (chỉ kỳ chính). K69 nhập học 2024: 20241 → 1, 20242 → 2, 20251 → 3."""
    nam_vao = khoa + 1955
    return (int(ma_hoc_ky[:4]) - nam_vao) * 2 + int(ma_hoc_ky[4])


def _mo_ky(ky_khuyen_nghi, ky):
    """Kỳ khuyến nghị lẻ → mở HK1, chẵn → HK2; môn chưa có kỳ khuyến nghị → mở cả hai (đã chốt)."""
    return ky_khuyen_nghi is None or (ky_khuyen_nghi % 2 == 1) == (ky == 1)


def lap_lo_trinh(ket_qua, thang_diem, mon_ctdt, tien_quyet, mo_dun, lua_chon,
                 ky_bat_dau, khoa, kich_ban, tc_moi_ky, tc_ky_he, tc_theo_ky=None, dang_hoc=(),
                 canh_cao=False, da_xong_them=(), so_hp_gdtc=None):
    """Trả lộ trình từ ky_bat_dau tới khi tốt nghiệp.

    tc_moi_ky:  số tín chỉ tối đa MỖI KỲ CHÍNH, sinh viên tự chọn, 12–24 (quy chế).
    tc_ky_he:   số tín chỉ tối đa kỳ hè, 0–8 (0 = không học hè). Kỳ hè chỉ học lại / học cải thiện.
    canh_cao:   đang bị cảnh cáo học vụ → kỳ chính ĐẦU TIÊN của lộ trình chỉ 8–14 TC
                (các kỳ sau giả định đã hết cảnh cáo). Sai mức quy chế → ValueError.
    Kỳ chính nào dưới mức tối thiểu, hệ thống tự bù theo thứ tự: (1) học vượt môn kỳ sau,
    (2) môn đủ điều kiện dù trái kỳ lẻ/chẵn, (3) đổi 1 môn lấy môn lớn hơn cho vừa. Vẫn thiếu mới ghi canh_bao.
    tc_theo_ky: {ma_hoc_ky: số TC} — sinh viên chỉnh riêng từng kỳ (ví dụ kỳ đi thực tập chỉ 10 TC).

    mon_ctdt: [{ma_hp, ten_hp, so_tc, ky, bat_buoc, ma_nhom, tinh_cpa}]
    mo_dun:   {"MD1": [ma_hp, ...], ...}
    lua_chon: {"ma_mo_dun": "MD1" | None, "bo_tro": [ma_hp...], "tot_nghiep": "datn" | "nghien_cuu"}
    dang_hoc: các môn đang học (chưa có điểm) — coi như sẽ xong, không xếp lại.
    da_xong_them: môn điều kiện (GDQP, ngoại ngữ, GDTC) đã tick "Đã qua" / có chứng chỉ ngoại ngữ (dieu_kien.py).
    Chưa tick vẫn xếp: GDQP chưa qua → KỲ HÈ GẦN NHẤT (0 TC, ngoại lệ của "hè chỉ học lại"; chốt 19/12);
    GDTC tự chọn không xếp, chỉ trả chu_y_gdtc (còn thiếu mấy học phần) để giao diện hiện + "Bỏ qua chú ý"."""
    cau_hinh = KICH_BAN[kich_ban]
    tc_theo_ky = tc_theo_ky or {}
    ky_dau = ky_bat_dau if not ky_bat_dau.endswith("3") else ky_tiep_theo(ky_bat_dau)

    def muc_quy_che(ma_ky):
        """(tối thiểu, tối đa) theo quy chế của một kỳ."""
        if ma_ky.endswith("3"):
            return 0, TC_TOI_DA_KY_HE
        if canh_cao and ma_ky == ky_dau:
            return TC_TOI_THIEU_CANH_CAO, TC_TOI_DA_CANH_CAO
        return TC_TOI_THIEU_KY_CHINH, TC_TOI_DA_KY_CHINH

    if not TC_TOI_THIEU_KY_CHINH <= tc_moi_ky <= TC_TOI_DA_KY_CHINH:
        raise ValueError(f"Số tín chỉ mỗi kỳ phải từ {TC_TOI_THIEU_KY_CHINH} đến {TC_TOI_DA_KY_CHINH} (quy chế)")
    if not 0 <= tc_ky_he <= TC_TOI_DA_KY_HE:
        raise ValueError(f"Số tín chỉ kỳ hè phải từ 0 đến {TC_TOI_DA_KY_HE} (quy chế)")
    for ma, so in tc_theo_ky.items():
        thap, cao = muc_quy_che(ma)
        if not thap <= so <= cao:
            raise ValueError(f"Kỳ {ma}: số tín chỉ phải từ {thap} đến {cao} (quy chế)")

    def gioi_han_cua(ma_ky):
        """Số TC tối đa thật sự của kỳ: sinh viên chọn, nhưng không vượt mức quy chế của kỳ đó."""
        mac = tc_ky_he if ma_ky.endswith("3") else tc_moi_ky
        return min(tc_theo_ky.get(ma_ky, mac), muc_quy_che(ma_ky)[1])

    thong_tin = {m["ma_hp"]: m for m in mon_ctdt}

    # ---- 1. Hiện trạng ----
    tot = {kq["ma_hp"]: kq for kq in diem_tot_nhat(ket_qua)}
    da_qua = {ma for ma, kq in tot.items() if quy_doi(kq["diem"], thang_diem)["qua_mon"]} | set(dang_hoc) | set(da_xong_them)
    da_hoc = set(tot) | set(dang_hoc) | set(da_xong_them)   # kể cả F (cho điều kiện "học trước")
    dang_f = {ma for ma in tot if ma not in da_qua}

    # ---- 2. Các môn PHẢI học ----
    cho_chon = []
    can_hoc = set()
    for m in mon_ctdt:
        if m["ma_nhom"] == NHOM_TOT_NGHIEP or m["ma_nhom"] == "MO_DUN":
            continue
        if m["bat_buoc"]:
            can_hoc.add(m["ma_hp"])
    bo_tro = [ma for ma in lua_chon.get("bo_tro") or [] if ma in thong_tin]
    can_hoc |= set(bo_tro)
    so_bo_tro_bat_buoc = sum(1 for m in mon_ctdt if m["ma_nhom"] == "BO_TRO" and m["bat_buoc"])
    if len(bo_tro) < 3:
        cho_chon.append(f"Chưa chọn đủ 3 môn bổ trợ tự chọn (đã chọn {len(bo_tro)})"
                        if so_bo_tro_bat_buoc else f"Chưa chọn đủ môn bổ trợ (đã chọn {len(bo_tro)})")
    ma_mo_dun = lua_chon.get("ma_mo_dun")
    if ma_mo_dun in mo_dun:
        can_hoc |= set(mo_dun[ma_mo_dun])
    else:
        cho_chon.append("Chưa chọn mô đun chuyên sâu")
    tot_nghiep = [ma for ma in TOT_NGHIEP[lua_chon.get("tot_nghiep") or "datn"] if ma in thong_tin]
    ghi_chu = []
    # GDTC: môn bắt buộc (Lý luận TDTT) được xếp như môn khác → chú ý chỉ về số học phần tự chọn còn thiếu
    gdtc_bb = {m["ma_hp"] for m in mon_ctdt if m["ma_nhom"] == hp_dieu_kien.NHOM_GDTC and m["bat_buoc"]}
    chu_y_gdtc = hp_dieu_kien.chu_y_gdtc(mon_ctdt, da_qua | gdtc_bb, so_hp_gdtc)
    gdqp = {m["ma_hp"] for m in mon_ctdt if m["ma_nhom"] == hp_dieu_kien.NHOM_GDQP}

    con_lai = {ma for ma in can_hoc if ma not in da_qua and ma in thong_tin}
    tn_con_lai = [ma for ma in tot_nghiep if ma not in da_qua]

    # Nâng CPA: môn đã qua nhưng dưới B → học cải thiện vào kỳ hè
    cai_thien = []
    if cau_hinh["cai_thien_ky_he"]:
        for ma, kq in tot.items():
            muc = quy_doi(kq["diem"], thang_diem)
            if kq["tinh_cpa"] and kq["so_tc"] > 0 and muc["qua_mon"] and muc["he4"] < HE4_CAN_CAI_THIEN:
                cai_thien.append((muc["he4"], -kq["so_tc"], ma))
        cai_thien = [ma for _, _, ma in sorted(cai_thien)]

    # ---- 3. Đồ thị tiên quyết: môn càng "chặn" nhiều môn sau thì càng ưu tiên ----
    dieu_kien, ke_tiep = {}, {}
    for tq in tien_quyet:
        dieu_kien.setdefault(tq["ma_hp"], []).append((tq["ma_hp_truoc"], tq["loai"]))
        ke_tiep.setdefault(tq["ma_hp_truoc"], set()).add(tq["ma_hp"])

    def so_mon_bi_chan(ma, da_tham=None):
        da_tham = da_tham if da_tham is not None else set()
        for sau in ke_tiep.get(ma, ()):
            if sau not in da_tham:
                da_tham.add(sau)
                so_mon_bi_chan(sau, da_tham)
        return len(da_tham)

    uu_tien = {ma: so_mon_bi_chan(ma) for ma in con_lai | set(tn_con_lai)}

    xep_truoc = set()                # môn đã xếp ở các kỳ TRƯỚC kỳ đang xét

    def du_dieu_kien(ma, trong_ky):
        for truoc, loai in dieu_kien.get(ma, []):
            xong = truoc in da_qua or truoc in xep_truoc
            if loai == "tien_quyet" and not xong:
                return False
            if loai == "hoc_truoc" and not (xong or truoc in da_hoc):
                return False
            if loai == "song_hanh" and not (xong or truoc in da_hoc or truoc in trong_ky):
                return False
        return True

    # ---- 4. Tham lam theo từng kỳ ----
    cac_ky, ky, ky_trong = [], ky_bat_dau, []
    for _ in range(SO_KY_TOI_DA):
        if not con_lai and not tn_con_lai and not cai_thien:
            break
        so_ky = int(ky[4])
        la_he = so_ky == 3
        gioi_han = gioi_han_cua(ky)
        toi_thieu = muc_quy_che(ky)[0]
        mon_ky, tc = [], 0

        def them(ma, loai, hoc_vuot=False, trai_ky=False):
            nonlocal tc
            m = thong_tin[ma]
            mon_ky.append({"ma_hp": ma, "ten_hp": m["ten_hp"], "so_tc": m["so_tc"],
                           "loai": loai, "ky_khuyen_nghi": m["ky"], "hoc_vuot": hoc_vuot, "trai_ky": trai_ky})
            tc += m["so_tc"]

        if la_he:
            # Kỳ hè: GDQP chưa qua (0 TC, kỳ hè gần nhất), học lại môn F và (kịch bản nâng CPA) học cải thiện
            for ma in sorted(con_lai & gdqp, key=lambda x: (thong_tin[x]["ky"] or 99, x)):
                if du_dieu_kien(ma, {x["ma_hp"] for x in mon_ky}):
                    them(ma, "dieu_kien")
            for ma in sorted(dang_f & con_lai, key=lambda x: -uu_tien.get(x, 0)):
                if tc + thong_tin[ma]["so_tc"] <= gioi_han and du_dieu_kien(ma, {x["ma_hp"] for x in mon_ky}):
                    them(ma, "hoc_lai_f")
            for ma in list(cai_thien):
                if tc + thong_tin[ma]["so_tc"] <= gioi_han:
                    them(ma, "cai_thien")
                    cai_thien.remove(ma)
        else:
            thu_tu = thu_tu_ky(ky, khoa)
            ung_vien = sorted(
                con_lai - gdqp,                                                  # GDQP xếp vào kỳ hè
                key=lambda ma: (ma not in dang_f,                                # môn F trước
                                thong_tin[ma]["ky"] if thong_tin[ma]["ky"] is not None else 99,
                                -uu_tien.get(ma, 0), ma))

            def thu_xep(cho_vuot, trai_ky=False):
                """Duyệt ứng viên theo ưu tiên.
                cho_vuot=True: lượt 2, được học vượt (môn kỳ khuyến nghị sau) để đủ tối thiểu.
                trai_ky=True:  lượt 3, được học cả môn không mở theo quy tắc lẻ/chẵn (lớp học lại,
                               lớp trái kỳ — file TKB 20252 cho thấy nhiều môn mở cả 2 kỳ)."""
                them_duoc = True
                while them_duoc:                      # lặp để môn song hành vào được cùng kỳ
                    them_duoc = False
                    trong_ky = {x["ma_hp"] for x in mon_ky}
                    for ma in ung_vien:
                        if cho_vuot and tc >= toi_thieu:
                            return
                        m = thong_tin[ma]
                        if ma in trong_ky:
                            continue
                        mo = ma in dang_f or _mo_ky(m["ky"], so_ky)        # môn F có lớp học lại mọi kỳ
                        if not mo and (not trai_ky or m["so_tc"] == 0):
                            continue
                        vuot = m["ky"] is not None and thu_tu < m["ky"]
                        if vuot and (m["so_tc"] == 0 or not (cau_hinh["hoc_vuot"] or cho_vuot)):
                            continue                  # không học vượt (trừ ra trường sớm / để đủ tối thiểu); môn 0 TC không vượt
                        if m["so_tc"] == 0 and any(
                                x in con_lai and x not in trong_ky and thong_tin[x]["ma_nhom"] == m["ma_nhom"]
                                and thong_tin[x]["ky"] is not None and thong_tin[x]["ky"] < m["ky"] for x in thong_tin):
                            continue                  # FL1133 chỉ sau FL1132 (cùng nhóm, kỳ khuyến nghị nhỏ hơn)
                        if tc + m["so_tc"] > gioi_han or not du_dieu_kien(ma, trong_ky):
                            continue
                        them(ma, "hoc_lai_f" if ma in dang_f else ("dieu_kien" if m["so_tc"] == 0 else "moi"),
                             hoc_vuot=vuot and cho_vuot and not cau_hinh["hoc_vuot"], trai_ky=not mo)
                        trong_ky.add(ma)
                        them_duoc = True

            def doi_mon_cho_du():
                """Ví dụ giới hạn 12, đã xếp 11 (các môn 2–4 TC không ghép ra đúng 12): bỏ 1 môn mới
                đã xếp, thay bằng 1 môn lớn hơn để tổng rơi vào [tối thiểu, tối đa]. Thử mọi cặp, lấy cặp đầu tiên."""
                nonlocal tc
                trong_ky = {x["ma_hp"] for x in mon_ky}
                for i, x in enumerate(mon_ky):
                    if x["loai"] != "moi" or any((x["ma_hp"], "song_hanh") in dieu_kien.get(y, []) for y in trong_ky):
                        continue                      # chỉ đổi môn mới; không bỏ môn mà môn khác học song hành
                    for ma in ung_vien:
                        m = thong_tin[ma]
                        moi = tc - x["so_tc"] + m["so_tc"]
                        if ma in trong_ky or m["so_tc"] <= x["so_tc"] or not toi_thieu <= moi <= gioi_han:
                            continue
                        if m["ky"] is not None and thu_tu < m["ky"] and m["so_tc"] == 0:
                            continue
                        if not du_dieu_kien(ma, trong_ky - {x["ma_hp"]}):
                            continue
                        mo = ma in dang_f or _mo_ky(m["ky"], so_ky)
                        vuot = m["ky"] is not None and thu_tu < m["ky"]
                        mon_ky.pop(i)
                        tc -= x["so_tc"]
                        them(ma, "hoc_lai_f" if ma in dang_f else "moi",
                             hoc_vuot=vuot and not cau_hinh["hoc_vuot"], trai_ky=not mo)
                        return

            thu_xep(cho_vuot=False)
            if tc < toi_thieu:
                thu_xep(cho_vuot=True)                # chưa đủ tối thiểu → kéo thêm môn kỳ sau
            if tc < toi_thieu:
                thu_xep(cho_vuot=True, trai_ky=True)  # vẫn thiếu → thêm môn đủ điều kiện dù trái kỳ
            if tc < toi_thieu:
                doi_mon_cho_du()                      # vẫn thiếu vì "ghép" TC không vừa → đổi 1 môn lấy môn lớn hơn
            # Tốt nghiệp: khi các môn tính CPA khác đã xếp hết (hoặc đang xếp ở kỳ này) và còn chỗ
            con_mon_tinh_cpa = [ma for ma in con_lai - {x["ma_hp"] for x in mon_ky} if thong_tin[ma]["so_tc"] > 0]
            tc_tn = sum(thong_tin[ma]["so_tc"] for ma in tn_con_lai)
            if tn_con_lai and not con_mon_tinh_cpa and tc + tc_tn <= gioi_han \
                    and all(du_dieu_kien(ma, set()) for ma in tn_con_lai):
                for ma in tn_con_lai:
                    them(ma, "tot_nghiep")
                tn_con_lai = []

        if mon_ky:
            cac_ky.append({"ma_hoc_ky": ky, "la_he": la_he, "tong_tc": tc, "toi_thieu": toi_thieu,
                           "toi_da": gioi_han, "mon": mon_ky})
        elif not la_he and ((con_lai - gdqp) or tn_con_lai):
            ky_trong.append(ky)
        da_xep = {x["ma_hp"] for x in mon_ky}
        con_lai -= da_xep
        xep_truoc |= da_xep
        ky = ky_tiep_theo(ky)

    lon_nhat = max([tc_moi_ky] + [v for k, v in tc_theo_ky.items() if int(k[4]) != 3])

    # Cảnh báo kỳ chính dưới mức tối thiểu (trừ kỳ cuối: kỳ tốt nghiệp được học ít) và kỳ trống
    canh_bao = []
    ky_chinh_ds = [k for k in cac_ky if not k["la_he"]]
    for k in ky_chinh_ds[:-1]:
        if k["tong_tc"] < k["toi_thieu"]:
            canh_bao.append(f"{k['ma_hoc_ky']}: chỉ {k['tong_tc']} TC, dưới mức tối thiểu {k['toi_thieu']} TC. "
                            "Nên tăng số tín chỉ tối đa của kỳ này, hoặc đăng ký thêm môn tự chọn / học cải thiện.")
    cuoi = cac_ky[-1]["ma_hoc_ky"] if cac_ky else None
    for ma_ky in ky_trong:
        if cuoi and ma_ky < cuoi:
            canh_bao.append(f"{ma_ky}: không xếp được môn nào (môn chưa mở hoặc chưa đủ điều kiện tiên quyết).")
    tc_tn = sum(thong_tin[ma]["so_tc"] for ma in tn_con_lai)

    def ly_do(ma):
        tc = tc_tn if ma in tn_con_lai else thong_tin[ma]["so_tc"]
        if tc > lon_nhat:
            return f"cần {tc} tín chỉ trong một kỳ, lớn hơn số tín chỉ mỗi kỳ bạn chọn ({lon_nhat})"
        return "chưa xếp được trong 10 năm: số tín chỉ mỗi kỳ quá ít, hoặc vướng điều kiện tiên quyết"

    chua_xep = [{"ma_hp": ma, "ten_hp": thong_tin[ma]["ten_hp"], "ly_do": ly_do(ma)}
                for ma in sorted(con_lai | set(tn_con_lai))]
    ky_chinh = [k for k in cac_ky if not k["la_he"]]
    return {
        "kich_ban": kich_ban,
        "tc_moi_ky": tc_moi_ky,
        "tc_ky_he": tc_ky_he,
        "cac_ky": cac_ky,
        "so_ky_chinh": len(ky_chinh),
        "ky_tot_nghiep": cac_ky[-1]["ma_hoc_ky"] if cac_ky and not chua_xep else None,
        "tong_tc": sum(k["tong_tc"] for k in cac_ky),
        "chua_xep": chua_xep,
        "canh_bao": canh_bao,
        "canh_cao": canh_cao,
        "cho_chon": cho_chon,
        "ghi_chu": ghi_chu,
        "chu_y_gdtc": chu_y_gdtc,
    }


def doi_chieu(cac_ky, cac_lan_hoc, thang_diem, da_xong_them=()):
    """So kế hoạch ĐÃ LƯU với điểm hiện tại: môn nào đã qua, bị F, đang học, chưa học.

    Chỉ xét các lần học từ kỳ đầu tiên của kế hoạch trở đi (lần học trước đó đã có lúc lập
    kế hoạch). Nhờ vậy môn học cải thiện trong kế hoạch không bị tính "đã qua" vì điểm cũ.
    cac_ky: [{ma_hoc_ky, mon: [{ma_hp, ...}]}];  cac_lan_hoc: [{ma_hp, ma_hoc_ky, diem (None = đang học)}]
    Trả cac_ky (mỗi môn thêm trang_thai, ky_thuc_te, diem_chu) và tom_tat."""
    if not cac_ky:
        return {"cac_ky": cac_ky, "tom_tat": None}
    bat_dau = min(k["ma_hoc_ky"] for k in cac_ky)
    moi = [lh for lh in cac_lan_hoc if lh["ma_hoc_ky"] >= bat_dau]
    ky_moi_nhat = max((lh["ma_hoc_ky"] for lh in moi), default=None)

    dem = {"da_qua": 0, "bi_f": 0, "dang_hoc": 0, "chua_hoc": 0}
    bo_lo = []                         # môn chưa học dù kỳ dự kiến đã qua
    ra = []
    for k in cac_ky:
        mon_ra = []
        for m in k["mon"]:
            lan = sorted((lh for lh in moi if lh["ma_hp"] == m["ma_hp"]), key=lambda x: x["ma_hoc_ky"])
            co_diem = [lh for lh in lan if lh["diem"] is not None]
            qua = [lh for lh in co_diem if quy_doi(lh["diem"], thang_diem)["qua_mon"]]
            if qua:
                tot = max(qua, key=lambda x: x["diem"])
                tt, ky_tt, chu = "da_qua", tot["ma_hoc_ky"], quy_doi(tot["diem"], thang_diem)["chu"]
            elif co_diem:
                tt, ky_tt, chu = "bi_f", co_diem[-1]["ma_hoc_ky"], "F"
            elif lan:
                tt, ky_tt, chu = "dang_hoc", lan[-1]["ma_hoc_ky"], None
            elif m["ma_hp"] in da_xong_them:                 # môn điều kiện đã tick "Đã qua" (migration 010)
                tt, ky_tt, chu = "da_qua", None, "Đạt"
            else:
                tt, ky_tt, chu = "chua_hoc", None, None
                if ky_moi_nhat and k["ma_hoc_ky"] <= ky_moi_nhat:
                    bo_lo.append(m["ma_hp"])
            dem[tt] += 1
            mon_ra.append({**m, "trang_thai": tt, "ky_thuc_te": ky_tt, "diem_chu": chu})
        ra.append({**k, "mon": mon_ra})
    return {
        "cac_ky": ra,
        "tom_tat": {**dem, "tong": sum(dem.values()), "bo_lo": bo_lo,
                    "nen_lap_lai": dem["bi_f"] > 0 or bool(bo_lo)},
    }


def ky_sau_so_nam(khoa, so_nam):
    """Kỳ chính cuối cùng nếu muốn tốt nghiệp sau `so_nam` năm kể từ lúc nhập học.
    K69 (vào 2024): 4 năm → 20272 (HK2 2027–2028); 3.5 năm → 20271; 4.5 năm → 20281."""
    n = round(so_nam * 2)                     # số kỳ chính
    nam = khoa + 1955 + (n - 1) // 2
    return f"{nam}{1 if n % 2 else 2}"


def goi_y_so_nam(so_nam, khoa, lap, kich_ban, tc_ky_he):
    """Sinh viên muốn tốt nghiệp sau `so_nam` năm: có kịp không, cần bao nhiêu TC mỗi kỳ?

    lap(kich_ban, tc_moi_ky, tc_ky_he) → kết quả lap_lo_trinh (service truyền vào, đã gắn sẵn dữ liệu).
    Thử lần lượt, dừng ở cách NHẸ NHẤT đạt hạn:
      1. kịch bản đang chọn, kỳ hè đang chọn, TC mỗi kỳ 12 → 24
      2. ra trường sớm (được học vượt), kỳ hè đang chọn, 12 → 24
      3. ra trường sớm + học hè tối đa (8 TC), 12 → 24
    Không cách nào kịp → trả mốc sớm nhất có thể (ra trường sớm, 24 TC, hè 8)."""
    han = ky_sau_so_nam(khoa, so_nam)
    cac_cach = [(kich_ban, tc_ky_he), ("ra_truong_som", tc_ky_he), ("ra_truong_som", TC_TOI_DA_KY_HE)]
    da_thu = set()
    for kb, he in cac_cach:
        if (kb, he) in da_thu:
            continue
        da_thu.add((kb, he))
        for tc in range(TC_TOI_THIEU_KY_CHINH, TC_TOI_DA_KY_CHINH + 1):
            r = lap(kb, tc, he)
            if r["ky_tot_nghiep"] and r["ky_tot_nghiep"] <= han:
                return {"so_nam": so_nam, "han": han, "kha_thi": True,
                        "kich_ban": kb, "tc_moi_ky": tc, "tc_ky_he": he,
                        "ky_tot_nghiep": r["ky_tot_nghiep"],
                        "so_nam_thuc_te": thu_tu_ky(r["ky_tot_nghiep"], khoa) / 2,
                        # 12 TC (mức thấp nhất) mà vẫn xong sớm hơn hạn: không "kéo dài" thêm được
                        "som_hon_han": r["ky_tot_nghiep"] < han and tc == TC_TOI_THIEU_KY_CHINH}
    r = lap("ra_truong_som", TC_TOI_DA_KY_CHINH, TC_TOI_DA_KY_HE)
    ky = r["ky_tot_nghiep"]
    return {"so_nam": so_nam, "han": han, "kha_thi": False,
            "kich_ban": "ra_truong_som", "tc_moi_ky": TC_TOI_DA_KY_CHINH, "tc_ky_he": TC_TOI_DA_KY_HE,
            "ky_tot_nghiep": ky, "so_nam_thuc_te": thu_tu_ky(ky, khoa) / 2 if ky else None,
            "som_hon_han": False}

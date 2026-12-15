"""Gắn ĐỘ KHÓ (K-Means, chặng 6) vào lộ trình + NHẬN XÉT mỗi kỳ. Python thuần, không SQL.

Chỉ là thông tin để sinh viên tự quyết: KHÔNG đổi cách xếp môn (đã chốt 7/12).

Nhận xét một kỳ (ngưỡng chốt 15/12, tính trên các môn có độ khó và có tín chỉ):
    do_kho_tb   = độ khó trung bình THEO TÍN CHỈ (1 Rất dễ … 5 Rất khó)
    so_mon_kho  = số môn mức 4 Khó / 5 Rất khó
    Quá sức     : do_kho_tb ≥ 3,3  hoặc  so_mon_kho ≥ 4
    Quá dễ      : do_kho_tb ≤ 2,2  và  so_mon_kho = 0  và  các kỳ SAU vẫn còn môn Khó/Rất khó
                  ("môn khó dồn về sau")
    An toàn     : còn lại
Lộ trình theo kỳ khuyến nghị K69 (dữ liệu giả lập) có do_kho_tb 2,4–3,1, mỗi kỳ 1–3 môn khó → đều An toàn.
"""
TEN_MUC = {1: "Rất dễ", 2: "Dễ", 3: "Vừa", 4: "Khó", 5: "Rất khó"}
NGUONG_QUA_SUC_TB = 3.3
NGUONG_QUA_SUC_SO_MON = 4
NGUONG_QUA_DE_TB = 2.2
NHAN_XET = {"qua_suc": "Quá sức", "an_toan": "An toàn", "qua_de": "Quá dễ — môn khó dồn về sau"}
GHI_CHU = ("Độ khó từ mô hình K-Means trên dữ liệu GIẢ LẬP (tham số từ khảo sát 37 sinh viên); "
           "chỉ để tham khảo, hệ thống không tự đổi lịch.")


def _chi_so(ky, do_kho):
    co = [m for m in ky["mon"] if m["ma_hp"] in do_kho and m.get("so_tc", 0) > 0]
    tc = sum(m["so_tc"] for m in co)
    if not tc:
        return None
    tb = sum(do_kho[m["ma_hp"]]["muc"] * m["so_tc"] for m in co) / tc
    return round(tb, 2), sum(do_kho[m["ma_hp"]]["muc"] >= 4 for m in co)


def nhan_xet(tb, so_mon_kho, con_mon_kho_ve_sau):
    if tb >= NGUONG_QUA_SUC_TB or so_mon_kho >= NGUONG_QUA_SUC_SO_MON:
        return "qua_suc"
    if tb <= NGUONG_QUA_DE_TB and so_mon_kho == 0 and con_mon_kho_ve_sau:
        return "qua_de"
    return "an_toan"


def gan_do_kho(lo_trinh, do_kho):
    """Thêm m["do_kho"] cho từng môn, ky["nhan_xet"] cho từng kỳ, lo_trinh["do_kho"] (ghi chú). do_kho rỗng
    (chưa train) → trả nguyên lộ trình, giao diện không hiện gì."""
    if not do_kho:
        return lo_trinh
    cac_ky = lo_trinh.get("cac_ky", [])
    for ky in cac_ky:
        for m in ky["mon"]:
            d = do_kho.get(m["ma_hp"])
            if d and m.get("so_tc", 0) > 0:
                m["do_kho"] = {"muc": d["muc"], "ten": TEN_MUC[d["muc"]], "do_tin_cay": d["do_tin_cay"]}
    chi_so = [_chi_so(ky, do_kho) for ky in cac_ky]
    for i, (ky, cs) in enumerate(zip(cac_ky, chi_so)):
        if cs is None:
            continue
        ve_sau = any(c is not None and c[1] > 0 for c in chi_so[i + 1:])
        loai = nhan_xet(cs[0], cs[1], ve_sau)
        ky["nhan_xet"] = {"loai": loai, "chu": NHAN_XET[loai], "do_kho_tb": cs[0], "so_mon_kho": cs[1]}
    lo_trinh["do_kho"] = {"ghi_chu": GHI_CHU}
    return lo_trinh

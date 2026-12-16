"""Service thời khóa biểu: đọc file TKB sinh viên tải lên, giờ bận, xếp lớp.

File TKB KHÔNG được lưu: backend đọc xong trả danh sách lớp (của các môn trong CTĐT) cho trình duyệt.
Trình duyệt giữ danh sách đó; mỗi lần bấm "Xếp" chỉ gửi lại lớp của các môn cần xếp (vài chục KB),
nên không phải tải lại file 10 MB, và server không cần nhớ gì giữa các lần gọi (không trạng thái)."""
from backend.core.database import get_connection
from backend.repositories import ctdt_repo, ke_hoach_repo, ket_qua_repo, lich_ban_repo, tkb_da_luu_repo
from backend.services import doc_tkb, xep_tkb

KICH_THUOC_TOI_DA = 10 * 1024 * 1024        # 10 MB
DUOI_HOP_LE = ("xlsx", "csv")


class LoiTkb(Exception):
    """File / dữ liệu không hợp lệ (→ 400)."""


class FileQuaLon(Exception):
    """File vượt 10 MB (→ 413)."""


class KhongTimThay(Exception):
    """Không có TKB đã lưu của kỳ đó (→ 404)."""


def _lich(buoi):
    """Dấu vân tay lịch một lớp: (thứ, giờ, tuần) — không tính phòng."""
    return sorted((b["thu"], b["bat_dau"], b["ket_thuc"],
                   tuple(sorted(doc_tkb.doc_tuan(b["tuan"]) if isinstance(b["tuan"], str) else b["tuan"])))
                  for b in buoi)


def doi_chieu_tkb(lop_da_luu, mon_file):
    """So TKB đã lưu với file TKB mới (trường hay cập nhật file: đổi giờ, hủy lớp). Python thuần.
    Mỗi lớp đã lưu → "con" (vẫn y lịch cũ), "doi_lich" (còn lớp nhưng đổi thứ/giờ/tuần), "khong_con" (file mới
    không còn lớp này: bị hủy hoặc đổi mã)."""
    ket = []
    for l in lop_da_luu:
        moi = next((x for x in mon_file.get(l["ma_hp"], {}).get("lop", []) if x["ma_lop"] == l["ma_lop"]), None)
        if moi is None:
            trang_thai = "khong_con"
        else:
            trang_thai = "con" if _lich(moi["buoi"]) == _lich(l["buoi"]) else "doi_lich"
        ket.append({"ma_hp": l["ma_hp"], "ma_lop": l["ma_lop"], "loai": l["loai"], "trang_thai": trang_thai})
    return ket


def _phut(hhmm):
    """'13:05' → 785 (số phút từ 0h), cùng đơn vị với buổi học đọc từ file."""
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def doc_file(mssv, noi_dung, ten_file):
    """Đọc file TKB → lớp của các môn trong CTĐT + môn gợi ý cho kỳ của file."""
    if not ten_file or ten_file.lower().rsplit(".", 1)[-1] not in DUOI_HOP_LE:
        raise LoiTkb("Chỉ nhận file .xlsx hoặc .csv (thời khóa biểu tải từ trang của trường)")
    if len(noi_dung) > KICH_THUOC_TOI_DA:
        raise FileQuaLon("File lớn hơn 10 MB")
    if not noi_dung:
        raise LoiTkb("File rỗng")

    with get_connection() as conn:
        mon_ctdt = ctdt_repo.lay_mon_theo_ctdt(conn, mssv)
        lan_hoc = ket_qua_repo.lay_cac_lan_hoc(conn, mssv)
        da_luu = tkb_da_luu_repo.lay(conn, mssv)
    so_tc = {m["ma_hp"]: m["so_tc"] for m in mon_ctdt}

    try:
        kq = doc_tkb.doc_tkb(noi_dung, ten_file, set(so_tc))
    except doc_tkb.LoiDocTkb as loi:
        raise LoiTkb(str(loi))
    if not kq["mon"]:
        raise LoiTkb("File không có lớp nào (chương trình chuẩn) của môn trong CTĐT của bạn")

    ky = kq["ky"]
    tu_ke_hoach, dang_hoc = [], []
    if ky:
        with get_connection() as conn:
            tu_ke_hoach = ke_hoach_repo.lay_mon_cua_ky(conn, mssv, ky)
        # Môn đang học ở đúng kỳ của file (lần học chưa có điểm)
        dang_hoc = sorted({lh["ma_hp"] for lh in lan_hoc if lh["ma_hoc_ky"] == ky and lh["diem"] is None})
    # Đã lưu TKB của đúng kỳ này → đối chiếu với file mới; lớp còn trong file thì chọn sẵn (cố định) khi xếp lại
    tkb_ky = next((t for t in da_luu if t["ma_hoc_ky"] == ky), None) if ky else None
    thong_tin_luu = None
    mon_da_luu = []
    if tkb_ky:
        dc = doi_chieu_tkb(tkb_ky["lop"], kq["mon"])
        lop_giu = {}
        for x in dc:
            if x["trang_thai"] != "khong_con":
                lop_giu.setdefault(x["ma_hp"], []).append(x["ma_lop"])
        mon_da_luu = [l["ma_hp"] for l in tkb_ky["lop"]]
        thong_tin_luu = {"ngay_luu": tkb_ky["ngay_luu"], "doi_chieu": dc, "lop_giu": lop_giu}

    # Gợi ý = môn của TKB đã lưu + môn đang học ở kỳ này + môn kỳ này trong kế hoạch;
    # môn không có lớp trong file thì báo riêng
    co_lop = set(kq["mon"])
    tat_ca = list(dict.fromkeys(mon_da_luu + dang_hoc + tu_ke_hoach))
    goi_y = [m for m in tat_ca if m in co_lop]

    mon = {ma: {"ten_hp": m["ten_hp"], "so_tc": so_tc.get(ma),
                "lop": [{**l, "buoi": [{**b, "tuan": doc_tkb.chu_tuan(b["tuan"])} for b in l["buoi"]]} for l in m["lop"]]}
           for ma, m in sorted(kq["mon"].items())}
    return {"ky": ky, "so_dong": kq["so_dong"], "so_lop": kq["so_lop"], "bo_qua": kq["bo_qua"],
            "mon": mon, "goi_y": goi_y, "goi_y_khong_mo": [m for m in tat_ca if m not in co_lop],
            "da_luu": thong_tin_luu}


def lay_gio_ban(mssv):
    with get_connection() as conn:
        return lich_ban_repo.lay(conn, mssv)


def luu_gio_ban(mssv, gio_ban):
    """Thay toàn bộ giờ bận (một transaction)."""
    with get_connection() as conn:
        lich_ban_repo.thay_the(conn, mssv, gio_ban)
        return lich_ban_repo.lay(conn, mssv)


def xep(mssv, v):
    """v: XepVao. Giờ bận lấy từ database (đã lưu), ngày muốn nghỉ gửi theo request."""
    thieu = [m for m in v.danh_sach_mon if m not in v.mon_tkb]
    if len(thieu) == len(v.danh_sach_mon):
        raise LoiTkb("Chưa gửi lớp của môn nào cần xếp")
    with get_connection() as conn:
        gio_ban = lich_ban_repo.lay(conn, mssv)

    # Dữ liệu từ trình duyệt → dạng xep_tkb.py cần (tuần "25-32,34-42" → tập hợp để kiểm tra giao nhau)
    mon_tkb = {ma: {"ten_hp": m.ten_hp,
                    "lop": [{**l.model_dump(), "buoi": [{**b.model_dump(), "tuan": doc_tkb.doc_tuan(b.tuan)}
                                                          for b in l.buoi]} for l in m.lop]}
               for ma, m in v.mon_tkb.items()}
    kq = xep_tkb.xep(mon_tkb, v.danh_sach_mon, co_dinh=v.co_dinh,
                     gio_ban=[{"thu": g["thu"], "bat_dau": _phut(g["gio_bat_dau"]), "ket_thuc": _phut(g["gio_ket_thuc"])}
                              for g in gio_ban],
                     ngay_nghi=set(v.ngay_nghi))
    for pa in kq["phuong_an"]:                       # tuần: danh sách số → chữ gọn, giống lúc đọc file
        for l in pa["lop"]:
            # LT đi với nhiều BT cùng giờ → mã LT lặp lại trong "lớp cùng giờ": bỏ trùng và bỏ chính nó
            l["lop_cung_gio"] = [m for m in dict.fromkeys(l["lop_cung_gio"]) if m != l["ma_lop"]]
            for b in l["buoi"]:
                b["tuan"] = doc_tkb.chu_tuan(b["tuan"])
    return {**kq, "gio_ban": gio_ban, "ngay_nghi": v.ngay_nghi}


def lay_da_luu(mssv):
    """Mọi TKB đã lưu (mỗi kỳ một TKB), kỳ mới nhất trước."""
    with get_connection() as conn:
        return tkb_da_luu_repo.lay(conn, mssv)


def luu_tkb(mssv, ma_hoc_ky, cac_lop):
    """Lưu đè TKB của một kỳ (một transaction). cac_lop: [{ma_hp, ma_lop, loai, buoi: [{thu, bat_dau, ket_thuc,
    tuan, phong}]}] — lấy từ phương án đã xếp."""
    with get_connection() as conn:
        ctdt = ctdt_repo.lay_ma_hp_trong_ctdt(conn, mssv)
        sai = sorted({l["ma_hp"] for l in cac_lop} - set(ctdt))
        if sai:
            raise LoiTkb("Môn không thuộc chương trình đào tạo của bạn: " + ", ".join(sai))
        ke_hoach_repo.them_hoc_ky_neu_chua_co(conn, ma_hoc_ky)
        tkb_da_luu_repo.thay_the(conn, mssv, ma_hoc_ky, cac_lop)
        return next(t for t in tkb_da_luu_repo.lay(conn, mssv) if t["ma_hoc_ky"] == ma_hoc_ky)


def xoa_tkb(mssv, ma_hoc_ky):
    with get_connection() as conn:
        if tkb_da_luu_repo.xoa(conn, mssv, ma_hoc_ky) == 0:
            raise KhongTimThay(f"Chưa lưu thời khóa biểu kỳ {ma_hoc_ky}")


def luu_tkb_dang_hoc(mssv, ma_hoc_ky, cac_lop):
    """Bước B: TKB kỳ đang học — sinh viên tự chọn đúng các lớp mình đang học (không xếp) rồi lưu.
    Lưu đè TKB của kỳ (như luu_tkb) VÀ đồng bộ "môn đang học" của kỳ đó (lần học chưa có điểm, bảng ket_qua):
      - môn trong TKB mới → thêm đang học (đã có lần học kỳ đó, kể cả đã có điểm, thì giữ nguyên);
      - môn có trong TKB CŨ của kỳ nhưng không còn trong TKB mới → bỏ đang học (chỉ khi chưa có điểm).
    Môn đang học thêm tay (không có trong TKB cũ) thì không đụng tới. Một transaction."""
    moi = {l["ma_hp"] for l in cac_lop}
    with get_connection() as conn:
        ctdt = ctdt_repo.lay_ma_hp_trong_ctdt(conn, mssv)
        sai = sorted(moi - set(ctdt))
        if sai:
            raise LoiTkb("Môn không thuộc chương trình đào tạo của bạn: " + ", ".join(sai))
        cu = next((t for t in tkb_da_luu_repo.lay(conn, mssv) if t["ma_hoc_ky"] == ma_hoc_ky), None)
        mon_cu = {l["ma_hp"] for l in cu["lop"]} if cu else set()
        ke_hoach_repo.them_hoc_ky_neu_chua_co(conn, ma_hoc_ky)
        tkb_da_luu_repo.thay_the(conn, mssv, ma_hoc_ky, cac_lop)
        for ma in sorted(moi):
            ket_qua_repo.them_dang_hoc(conn, mssv, ma, ma_hoc_ky)
        bo = [ma for ma in sorted(mon_cu - moi) if ket_qua_repo.bo_dang_hoc(conn, mssv, ma, ma_hoc_ky)]
        tkb = next(t for t in tkb_da_luu_repo.lay(conn, mssv) if t["ma_hoc_ky"] == ma_hoc_ky)
    return {**tkb, "dang_hoc": sorted(moi), "bo_dang_hoc": bo}

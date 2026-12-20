"""Service kế hoạch học tập: lấy dữ liệu → gọi planner.py (thuần) → lưu nếu cần."""
from datetime import date

from backend.core.database import get_connection
from backend.repositories import ctdt_repo, dieu_kien_repo, ke_hoach_repo, ket_qua_repo, mo_hinh_repo
from backend.services import dieu_kien, do_kho_ky, du_bao_service, kha_thi, planner

SO_KE_HOACH_TOI_DA = 10        # mỗi sinh viên lưu tối đa 10 kế hoạch


class LoiKeHoach(Exception):
    """Lựa chọn không hợp lệ (→ 400)."""


class QuaNhieu(Exception):
    """Đã lưu quá số kế hoạch cho phép (→ 409)."""


class KhongTimThay(Exception):
    """Không có kế hoạch (hoặc của người khác) (→ 404)."""


def _ky_hien_tai(ky_hien_tai):
    """Kỳ hiện tại sinh viên chọn; không gửi thì đoán theo ngày hôm nay."""
    return ky_hien_tai or planner.ky_hien_tai_theo_ngay(date.today())


def _ky_goi_y(cac_lan_hoc, khoa, ky_hien_tai):
    """Bước C (chốt 15/12): lộ trình bắt đầu từ kỳ chính NGAY SAU KỲ GẦN NHẤT CÓ ĐIỂM HOẶC ĐANG HỌC
    (tính cả kỳ hè: có điểm hè 20253 → bắt đầu 20261), KHÔNG theo ngày hôm nay.
    Chỉ khi chưa nhập lần học nào mới tạm theo kỳ hiện tại (theo ngày / sinh viên chọn).
    Không sớm hơn kỳ 1 của khóa."""
    if cac_lan_hoc:
        ky = planner.ky_chinh_sau(max(lh["ma_hoc_ky"] for lh in cac_lan_hoc))
    else:
        ky = planner.ky_chinh_sau(ky_hien_tai)
    return max(ky, f"{khoa + 1955}1")


def _da_xong_them(conn, mssv, mon_ctdt):
    """Môn điều kiện đã tick / có chứng chỉ ngoại ngữ (migration 010)."""
    return dieu_kien.da_xong_them(mon_ctdt, dieu_kien_repo.lay_danh_dau(conn, mssv), dieu_kien_repo.lay_chung_chi(conn, mssv))


def _bo_tro_tu_chon(mon_ctdt):
    return [m for m in mon_ctdt if m["ma_nhom"] == "BO_TRO" and not m["bat_buoc"]]


def lua_chon(mssv, ky_hien_tai=None):
    """Dữ liệu cho form: mô đun, môn bổ trợ tự chọn, mô đun đã chọn, kỳ hiện tại, kỳ bắt đầu gợi ý,
    giới hạn quy chế."""
    ky_hien_tai = _ky_hien_tai(ky_hien_tai)
    with get_connection() as conn:
        mon_ctdt = ctdt_repo.lay_mon_theo_ctdt(conn, mssv)
        mo_dun = ke_hoach_repo.lay_mo_dun(conn, mssv)
        tt = ke_hoach_repo.lay_thong_tin(conn, mssv)
        lan_hoc = ket_qua_repo.lay_cac_lan_hoc(conn, mssv)
    ten = {m["ma_hp"]: m for m in mon_ctdt}
    return {
        "mo_dun": [{**md, "mon": [{"ma_hp": hp, "ten_hp": ten[hp]["ten_hp"], "so_tc": ten[hp]["so_tc"]}
                                  for hp in md["mon"] if hp in ten]} for md in mo_dun],
        "bo_tro": [{"ma_hp": m["ma_hp"], "ten_hp": m["ten_hp"], "so_tc": m["so_tc"]} for m in _bo_tro_tu_chon(mon_ctdt)],
        "ma_mo_dun": tt["ma_mo_dun"],
        "ky_hien_tai": ky_hien_tai,
        "ky_hien_tai_theo_ngay": planner.ky_hien_tai_theo_ngay(date.today()),
        "ky_bat_dau_goi_y": _ky_goi_y(lan_hoc, tt["khoa"], ky_hien_tai),
        "tc_toi_thieu_ky_chinh": planner.TC_TOI_THIEU_KY_CHINH,
        "tc_toi_da_ky_chinh": planner.TC_TOI_DA_KY_CHINH,
        "tc_toi_thieu_canh_cao": planner.TC_TOI_THIEU_CANH_CAO,
        "tc_toi_da_canh_cao": planner.TC_TOI_DA_CANH_CAO,
        "tc_toi_da_ky_he": planner.TC_TOI_DA_KY_HE,
    }


def _chuan_bi(conn, mssv, v):
    """Đọc dữ liệu, kiểm tra lựa chọn. Trả hàm lap(kich_ban, tc_moi_ky, tc_ky_he) đã gắn sẵn mọi thứ khác,
    và khóa của sinh viên. v: KeHoachVao."""
    mon_ctdt = ctdt_repo.lay_mon_theo_ctdt(conn, mssv)
    mo_dun = {md["ma_mo_dun"]: md["mon"] for md in ke_hoach_repo.lay_mo_dun(conn, mssv)}
    tt = ke_hoach_repo.lay_thong_tin(conn, mssv)
    lan_hoc = ket_qua_repo.lay_cac_lan_hoc(conn, mssv)

    loi = []
    if v.ma_mo_dun is not None and v.ma_mo_dun not in mo_dun:
        loi.append(f"Mô đun {v.ma_mo_dun} không có trong chương trình đào tạo của bạn")
    hop_le = {m["ma_hp"] for m in _bo_tro_tu_chon(mon_ctdt)}
    loi += [f"{ma}: không phải môn bổ trợ tự chọn" for ma in v.bo_tro if ma not in hop_le]
    if loi:
        raise LoiKeHoach("; ".join(loi))

    dang_hoc = {lh["ma_hp"] for lh in lan_hoc if lh["diem"] is None}
    ket_qua = ket_qua_repo.lay_ket_qua(conn, mssv)
    thang_diem = ket_qua_repo.lay_thang_diem(conn, mssv)
    tien_quyet = ctdt_repo.lay_tien_quyet(conn, mssv)
    xong_them = _da_xong_them(conn, mssv, mon_ctdt)
    so_hp_gdtc = dieu_kien_repo.lay_so_hp_yeu_cau(conn, mssv, dieu_kien.NHOM_GDTC)
    ky_bat_dau = v.ky_bat_dau or _ky_goi_y(lan_hoc, tt["khoa"], _ky_hien_tai(v.ky_hien_tai))

    def lap(kich_ban, tc_moi_ky, tc_ky_he, tc_theo_ky=None):
        try:
            return planner.lap_lo_trinh(
                ket_qua, thang_diem, mon_ctdt, tien_quyet, mo_dun,
                {"ma_mo_dun": v.ma_mo_dun, "bo_tro": v.bo_tro, "tot_nghiep": v.tot_nghiep},
                ky_bat_dau, tt["khoa"], kich_ban, tc_moi_ky, tc_ky_he, tc_theo_ky, dang_hoc,
                canh_cao=v.canh_cao, da_xong_them=xong_them, so_hp_gdtc=so_hp_gdtc)
        except ValueError as e:                 # vượt quy chế
            raise LoiKeHoach(str(e))

    return lap, tt["khoa"]


def _lap(conn, mssv, v):
    lap, _ = _chuan_bi(conn, mssv, v)
    return lap(v.kich_ban, v.tc_moi_ky, v.tc_ky_he, v.tc_theo_ky)


def goi_y_so_nam(mssv, v):
    """Muốn tốt nghiệp sau v.so_nam năm (tính từ nhập học): có kịp không, nên học bao nhiêu TC mỗi kỳ.
    Bước 6c: thêm "kha_thi_tong" = đủ tín chỉ VÀ (nếu có v.cpa_muc_tieu) đạt được CPA trong số năm đó;
    không được thì số năm tối thiểu; kèm xác suất đạt CPA theo mô hình ML (nếu đã train)."""
    with get_connection() as conn:
        lap, khoa = _chuan_bi(conn, mssv, v)
        ket_qua = ket_qua_repo.lay_ket_qua(conn, mssv)
        thang_diem = ket_qua_repo.lay_thang_diem(conn, mssv)
        tong_tc = ctdt_repo.lay_quy_che(conn, mssv)["tong_tc"]
        ml = (du_bao_service.kha_nang_dat(conn, mssv, v.cpa_muc_tieu, v.ma_mo_dun)
              if v.cpa_muc_tieu is not None else None)
    kq = planner.goi_y_so_nam(v.so_nam, khoa, lambda kb, tc, he: lap(kb, tc, he), v.kich_ban, v.tc_ky_he)
    som_nhat = lap("ra_truong_som", planner.TC_TOI_DA_KY_CHINH, planner.TC_TOI_DA_KY_HE)
    tong = kha_thi.danh_gia(v.so_nam, khoa, kq, som_nhat, ket_qua, thang_diem, tong_tc, v.cpa_muc_tieu)
    if tong["cpa"] is not None:
        tong["cpa"]["ml"] = ml
    return {**kq, "kha_thi_tong": tong}


def xem_truoc(mssv, v):
    """Lập lộ trình để xem, KHÔNG lưu. Kèm độ khó từng môn + nhận xét mỗi kỳ (nếu đã train mô hình)."""
    with get_connection() as conn:
        return do_kho_ky.gan_do_kho(_lap(conn, mssv, v), mo_hinh_repo.lay_do_kho(conn))


def luu(mssv, v):
    """Lập lộ trình rồi lưu trong MỘT transaction; lưu luôn mô đun đã chọn vào hồ sơ sinh viên."""
    with get_connection() as conn:
        if ke_hoach_repo.dem_ke_hoach(conn, mssv) >= SO_KE_HOACH_TOI_DA:
            raise QuaNhieu(f"Mỗi sinh viên lưu tối đa {SO_KE_HOACH_TOI_DA} kế hoạch, hãy xóa bớt")
        lo_trinh = _lap(conn, mssv, v)
        ma = ke_hoach_repo.tao_ke_hoach(conn, mssv, v.kich_ban)
        for ky in lo_trinh["cac_ky"]:
            ke_hoach_repo.them_hoc_ky_neu_chua_co(conn, ky["ma_hoc_ky"])
            for m in ky["mon"]:
                ke_hoach_repo.them_mon(conn, ma, ky["ma_hoc_ky"], m["ma_hp"])
        if v.ma_mo_dun is not None:
            ke_hoach_repo.dat_mo_dun(conn, mssv, v.ma_mo_dun)
        do_kho = mo_hinh_repo.lay_do_kho(conn)
    return do_kho_ky.gan_do_kho({"ma_ke_hoach": ma, **lo_trinh}, do_kho)


def danh_sach(mssv):
    with get_connection() as conn:
        return ke_hoach_repo.lay_danh_sach(conn, mssv)


def chi_tiet(mssv, ma_ke_hoach):
    """Kế hoạch đã lưu, gom theo kỳ, ĐỐI CHIẾU với điểm hiện tại (môn nào đã qua / bị F / chưa học)."""
    with get_connection() as conn:
        kh = ke_hoach_repo.lay_ke_hoach(conn, ma_ke_hoach, mssv)
        if kh is None:
            raise KhongTimThay("Không có kế hoạch này")
        lan_hoc = ket_qua_repo.lay_cac_lan_hoc(conn, mssv)
        thang_diem = ket_qua_repo.lay_thang_diem(conn, mssv)
        do_kho = mo_hinh_repo.lay_do_kho(conn)
        xong_them = _da_xong_them(conn, mssv, ctdt_repo.lay_mon_theo_ctdt(conn, mssv))
    cac_ky = []
    for m in kh.pop("mon"):
        if not cac_ky or cac_ky[-1]["ma_hoc_ky"] != m["ma_hoc_ky"]:
            cac_ky.append({"ma_hoc_ky": m["ma_hoc_ky"], "la_he": m["ma_hoc_ky"].endswith("3"),
                           "tong_tc": 0, "mon": []})
        cac_ky[-1]["mon"].append({"ma_hp": m["ma_hp"], "ten_hp": m["ten_hp"], "so_tc": m["so_tc"]})
        cac_ky[-1]["tong_tc"] += m["so_tc"]
    return do_kho_ky.gan_do_kho({**kh, **planner.doi_chieu(cac_ky, lan_hoc, thang_diem, xong_them)}, do_kho)


def chot(mssv, ma_ke_hoach):
    with get_connection() as conn:
        if ke_hoach_repo.lay_ke_hoach(conn, ma_ke_hoach, mssv) is None:
            raise KhongTimThay("Không có kế hoạch này")
        ke_hoach_repo.chot(conn, ma_ke_hoach, mssv)
    return {"ma_ke_hoach": ma_ke_hoach, "da_chot": True}


def xoa(mssv, ma_ke_hoach):
    with get_connection() as conn:
        if ke_hoach_repo.xoa(conn, ma_ke_hoach, mssv) == 0:
            raise KhongTimThay("Không có kế hoạch này")

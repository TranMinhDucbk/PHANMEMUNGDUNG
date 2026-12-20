"""Service học phần điều kiện (GDQP, ngoại ngữ, GDTC) + thẻ "Điều kiện tốt nghiệp" ở Tổng quan."""
from backend.core.database import get_connection
from backend.repositories import ctdt_repo, dieu_kien_repo, ket_qua_repo
from backend.services import dieu_kien, gpa_engine, planner, what_if


class LoiDieuKien(Exception):
    """Mã môn không phải môn điều kiện của CTĐT (→ 400)."""


def _doc(conn, mssv):
    return dict(mon_ctdt=ctdt_repo.lay_mon_theo_ctdt(conn, mssv), lan_hoc=ket_qua_repo.lay_cac_lan_hoc(conn, mssv),
                thang_diem=ket_qua_repo.lay_thang_diem(conn, mssv), da_tick=dieu_kien_repo.lay_danh_dau(conn, mssv),
                co_chung_chi=dieu_kien_repo.lay_chung_chi(conn, mssv),
                so_hp_gdtc=dieu_kien_repo.lay_so_hp_yeu_cau(conn, mssv, dieu_kien.NHOM_GDTC))


def lay(mssv):
    with get_connection() as conn:
        return dieu_kien.trang_thai(**_doc(conn, mssv))


def luu(mssv, cac_ma_hp, co_chung_chi):
    """Ghi đè toàn bộ tick (một transaction). Chỉ nhận môn GDQP / ngoại ngữ / GDTC của CTĐT sinh viên."""
    with get_connection() as conn:
        mon_ctdt = ctdt_repo.lay_mon_theo_ctdt(conn, mssv)
        dk = dieu_kien.mon_dieu_kien(mon_ctdt)
        sai = sorted(set(cac_ma_hp) - set(dk))
        if sai:
            raise LoiDieuKien("Không phải học phần quốc phòng / ngoại ngữ / thể chất của chương trình: " + ", ".join(sai))
        dieu_kien_repo.thay_the(conn, mssv, set(cac_ma_hp), co_chung_chi)
        return dieu_kien.trang_thai(**_doc(conn, mssv))


def tot_nghiep(mssv):
    """Danh sách kiểm tra điều kiện tốt nghiệp (ước tính từ dữ liệu sinh viên khai báo, không phải xét chính thức)."""
    with get_connection() as conn:
        d = _doc(conn, mssv)
        ket_qua = ket_qua_repo.lay_ket_qua(conn, mssv)
        qc = ctdt_repo.lay_quy_che(conn, mssv)
    tt = dieu_kien.trang_thai(**d)
    cpa = gpa_engine.tinh_cpa(ket_qua, d["thang_diem"])
    cpa_toi_thieu = min(b["cpa_toi_thieu"] for b in qc["bang_xep_loai"])
    tc_f = what_if.tc_bi_f(ket_qua, d["thang_diem"])
    nguong_f = qc["tong_tc"] * qc["nguong_pct"] / 100
    qua = dieu_kien.qua_bang_diem(d["lan_hoc"], d["thang_diem"])
    ten = {m["ma_hp"]: m["ten_hp"] for m in d["mon_ctdt"]}
    cach_tn = [[ma for ma in ds if ma in ten] for ds in planner.TOT_NGHIEP.values()]
    tn_xong = any(ds and all(ma in qua for ma in ds) for ds in cach_tn)
    gq, nn, tc = tt["gdqp"], tt["ngoai_ngu"], tt["gdtc"]

    def dem(ds):
        return f"{sum(x['da_qua'] for x in ds)}/{len(ds)} học phần"

    dk = [
        {"ten": "Tín chỉ tích lũy", "dat": cpa["tc_tich_luy"] >= qc["tong_tc"],
         "chi_tiet": f"{cpa['tc_tich_luy']}/{qc['tong_tc']} tín chỉ tính CPA"},
        {"ten": f"CPA ≥ {cpa_toi_thieu:.1f}".replace(".", ","), "dat": cpa["cpa"] is not None and cpa["cpa"] >= cpa_toi_thieu,
         "chi_tiet": "chưa có điểm" if cpa["cpa"] is None else f"CPA hiện tại {cpa['cpa']:.2f}".replace(".", ",")},
        {"ten": "Đồ án / thực tập tốt nghiệp", "dat": tn_xong,
         "chi_tiet": " hoặc ".join(" + ".join(ten[m] for m in ds) for ds in cach_tn if ds)},
        {"ten": "Giáo dục quốc phòng – an ninh", "dat": gq["xong"], "chi_tiet": dem(gq["mon"])},
        {"ten": "Giáo dục thể chất", "dat": tc["xong"],
         "chi_tiet": (f"{' + '.join(x['ten_hp'] + (' ✓' if x['da_qua'] else '') for x in tc['bat_buoc'])}; "
                      f"tự chọn {min(tc['so_tu_chon_qua'], tc['can_tu_chon'])}/{tc['can_tu_chon']}")},
        {"ten": "Tiếng Anh cơ sở", "dat": nn["xong"],
         "chi_tiet": "được miễn (đã có chứng chỉ)" if nn["co_chung_chi"] else dem(nn["mon"])},
        {"ten": "Chứng chỉ ngoại ngữ chuẩn đầu ra", "dat": nn["co_chung_chi"],
         "chi_tiet": ("đã khai báo. " if nn["co_chung_chi"] else "chưa khai báo. ") + dieu_kien.CHU_Y_CHUNG_CHI},
    ]
    return {
        "dieu_kien": dk, "so_dat": sum(x["dat"] for x in dk), "tong": len(dk),
        "ha_bang": {"bi_ha": what_if.bi_ha_bang(tc_f, qc["tong_tc"], qc["nguong_pct"]), "tc_bi_f": tc_f,
                    "nguong": round(nguong_f, 1)},
        "ghi_chu": "Ước tính từ dữ liệu bạn nhập và tick, không thay cho xét tốt nghiệp chính thức của trường.",
    }

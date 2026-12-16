"""Service What-if: lấy dữ liệu từ database rồi gọi phần tính thuần ở what_if.py.
Sinh viên chỉ nêu CPA mục tiêu; hệ thống chỉ ra cần đạt bao nhiêu / học cải thiện môn nào.
Không lưu gì vào database."""
from backend.core.database import get_connection
from backend.repositories import ctdt_repo, ket_qua_repo, mo_hinh_repo
from backend.services import du_bao_service, planner, what_if


def ba_muc(muc):
    """Mức K-Means 1–5 → nhóm what_if dùng: 1–2 Dễ, 3 Vừa, 4–5 Khó."""
    return "Dễ" if muc <= 2 else ("Vừa" if muc == 3 else "Khó")


class LoiWhatIf(Exception):
    """Tham số không hợp lệ."""


def _doc_du_lieu(conn, mssv):
    """Bảng điểm, thang điểm, quy chế của CTĐT sinh viên đang học."""
    return (ket_qua_repo.lay_ket_qua(conn, mssv),
            ket_qua_repo.lay_thang_diem(conn, mssv),
            ctdt_repo.lay_quy_che(conn, mssv))


def muc_tieu(mssv):
    """Bảng 4 xếp loại: TB cần đạt cho các TC còn lại."""
    with get_connection() as conn:
        ket_qua, thang_diem, qc = _doc_du_lieu(conn, mssv)
    return {"tong_tc": qc["tong_tc"],
            **what_if.muc_tieu(ket_qua, thang_diem,
                               qc["tong_tc"], qc["nguong_pct"], qc["bang_xep_loai"])}


def phan_tich(mssv, cpa_muc_tieu, diem_chu_toi_da, tc_toi_da=24, canh_cao=False):
    """Với CPA mục tiêu: kế hoạch kỳ tới (học tiếp + cải thiện), (1) học tiếp đến khi tốt nghiệp
    cần TB bao nhiêu, (2) chỉ học cải thiện thì môn nào, lên mức nào.
    diem_chu_toi_da: mức cao nhất sinh viên nghĩ mình đạt được (mặc định B+).
    tc_toi_da: số tín chỉ tối đa kỳ tới, theo quy chế 12–24; đang bị cảnh cáo học vụ (canh_cao) thì 8–14."""
    thap, cao = ((planner.TC_TOI_THIEU_CANH_CAO, planner.TC_TOI_DA_CANH_CAO) if canh_cao
                 else (planner.TC_TOI_THIEU_KY_CHINH, planner.TC_TOI_DA_KY_CHINH))
    if not thap <= tc_toi_da <= cao:
        raise LoiWhatIf(f"Tín chỉ tối đa kỳ tới phải từ {thap} đến {cao}"
                        + (" khi đang bị cảnh cáo học vụ" if canh_cao else "") + " (quy chế)")
    with get_connection() as conn:
        ket_qua, thang_diem, qc = _doc_du_lieu(conn, mssv)
        mon_ctdt = ctdt_repo.lay_mon_theo_ctdt(conn, mssv)
        tien_quyet = ctdt_repo.lay_tien_quyet(conn, mssv)
        dang_hoc = {lh["ma_hp"] for lh in ket_qua_repo.lay_cac_lan_hoc(conn, mssv) if lh["diem"] is None}
        kha_nang = du_bao_service.kha_nang_dat(conn, mssv, cpa_muc_tieu)      # chặng 6 bước 6c (ML)
        do_kho = {ma: ba_muc(v["muc"]) for ma, v in mo_hinh_repo.lay_do_kho(conn).items()}
    ten = {m["ma_hp"]: m["ten_hp"] for m in mon_ctdt}

    muc = next((m for m in thang_diem if m["chu"] == diem_chu_toi_da and m["qua_mon"]), None)
    if muc is None:
        raise LoiWhatIf(f"Điểm chữ {diem_chu_toi_da} không có trong thang điểm")

    cai_thien = what_if.cai_thien(ket_qua, thang_diem, cpa_muc_tieu, muc["he4"])
    # Chặng 6 bước 6c: độ khó K-Means (5 mức → 3 nhóm); môn Khó được hạ điểm cần đạt trước. Chưa train → {} (Vừa)
    ky_toi = what_if.ke_hoach_ky_toi(ket_qua, thang_diem, mon_ctdt, tien_quyet,
                                     cpa_muc_tieu, muc["he4"], tc_toi_da, do_kho=do_kho, dang_hoc=dang_hoc)
    for dong in cai_thien["cac_mon"] + cai_thien["xep_hang"]:
        dong["ten_hp"] = ten.get(dong["ma_hp"], "")
    tc_f = what_if.tc_bi_f(ket_qua, thang_diem)
    return {
        "cpa_muc_tieu": cpa_muc_tieu,
        "diem_chu_toi_da": diem_chu_toi_da,
        "tc_bi_f": tc_f,
        "bi_ha": what_if.bi_ha_bang(tc_f, qc["tong_tc"], qc["nguong_pct"]),
        "ke_hoach_ky_toi": {**ky_toi, "tc_toi_thieu": thap,
                            "duoi_toi_thieu": ky_toi["co_ke_hoach"] and ky_toi["tc_ke_hoach"] < thap},
        "hoc_tiep": what_if.can_dat(ket_qua, thang_diem, qc["tong_tc"], cpa_muc_tieu),
        "cai_thien": cai_thien,
        "kha_nang_ml": kha_nang,          # None nếu chưa train mô hình
    }

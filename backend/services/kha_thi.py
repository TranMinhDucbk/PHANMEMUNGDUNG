"""Khả thi / bất khả thi của mục tiêu "tốt nghiệp sau N năm với CPA ≥ X" (chặng 6 bước 6c, gộp bước D).
Python thuần, không SQL. Phần CÔNG THỨC (chắc chắn) tách riêng phần ML (xác suất, ở du_bao.py).

Hai điều kiện cùng phải đạt:
  1. Đủ tín chỉ trong N năm: planner.goi_y_so_nam (đã có từ chặng 5) — học tối đa 24 TC/kỳ, hè 8 TC.
  2. CPA đạt được: ngay cả khi MỌI môn còn lại đạt A (4,0) mà vẫn thiếu điểm thì phải HỌC CẢI THIỆN các môn đã
     qua (điểm thấp trước). Học cải thiện tốn thêm tín chỉ → có thể phải học thêm kỳ.
Số năm tối thiểu = max(số năm tối thiểu đủ TC, số năm tối thiểu cho CPA).
"""
import math

from backend.services.gpa_engine import diem_tot_nhat, quy_doi
from backend.services.planner import TC_TOI_DA_KY_CHINH, TC_TOI_DA_KY_HE, ky_chinh_sau, thu_tu_ky

HE4_TOI_DA = 4.0


def hoc_cai_thien_toi_thieu(ket_qua, thang_diem, tong_tc, cpa_muc_tieu):
    """Giả sử mọi TC còn lại đạt A: còn thiếu bao nhiêu điểm·TC, và phải học cải thiện ít nhất những môn nào.
    Chọn môn điểm thấp trước (mỗi TC học lại được nhiều điểm nhất) → ít TC nhất.
    Trả {"can_hoc_lai", "tc_hoc_lai", "mon_hoc_lai", "dat_duoc", "cpa_toi_da"}."""
    da_qua = []
    for kq in diem_tot_nhat(ket_qua):
        if kq["tinh_cpa"] and kq["so_tc"] > 0:
            muc = quy_doi(kq["diem"], thang_diem)
            if muc["qua_mon"]:
                da_qua.append({"ma_hp": kq["ma_hp"], "so_tc": kq["so_tc"], "he4": muc["he4"], "chu": muc["chu"]})
    tong_diem = sum(m["he4"] * m["so_tc"] for m in da_qua)
    tc_con_lai = max(tong_tc - sum(m["so_tc"] for m in da_qua), 0)
    thieu = cpa_muc_tieu * tong_tc - tong_diem - HE4_TOI_DA * tc_con_lai
    ung_vien = sorted((m for m in da_qua if m["he4"] < HE4_TOI_DA), key=lambda m: (m["he4"], -m["so_tc"], m["ma_hp"]))
    cpa_toi_da = round((tong_diem + sum((HE4_TOI_DA - m["he4"]) * m["so_tc"] for m in ung_vien)
                        + HE4_TOI_DA * tc_con_lai) / tong_tc, 2)
    chon = []
    for m in ung_vien:
        if thieu <= 1e-9:
            break
        chon.append(m)
        thieu -= (HE4_TOI_DA - m["he4"]) * m["so_tc"]
    return {"can_hoc_lai": bool(chon), "tc_hoc_lai": sum(m["so_tc"] for m in chon),
            "mon_hoc_lai": [{"ma_hp": m["ma_hp"], "so_tc": m["so_tc"], "chu": m["chu"]} for m in chon],
            "dat_duoc": thieu <= 1e-9, "cpa_toi_da": cpa_toi_da}


def ky_tot_nghiep_khi_them(lo_trinh_som_nhat, tc_them):
    """Lộ trình nhanh nhất (24 TC/kỳ, hè 8) còn dư chỗ bao nhiêu TC; học thêm tc_them TC thì tốt nghiệp kỳ nào.
    Dư chỗ không đủ → thêm kỳ chính (mỗi kỳ tối đa 24 TC)."""
    ky = lo_trinh_som_nhat["ky_tot_nghiep"]
    if ky is None:
        return None
    du = sum((TC_TOI_DA_KY_HE if k["la_he"] else TC_TOI_DA_KY_CHINH) - k["tong_tc"]
             for k in lo_trinh_som_nhat["cac_ky"] if k["ma_hoc_ky"] <= ky)
    for _ in range(math.ceil(max(tc_them - du, 0) / TC_TOI_DA_KY_CHINH)):
        ky = ky_chinh_sau(ky)
    return ky


def danh_gia(so_nam, khoa, kq_so_nam, lo_trinh_som_nhat, ket_qua, thang_diem, tong_tc, cpa_muc_tieu=None):
    """Gộp 2 điều kiện. kq_so_nam: planner.goi_y_so_nam (đủ TC); lo_trinh_som_nhat: lap_lo_trinh ra trường sớm,
    24 TC, hè 8. Trả {"kha_thi", "so_nam_toi_thieu", "tin_chi": {...}, "cpa": {...} | None, "ly_do": [...]}."""
    ky_som = lo_trinh_som_nhat["ky_tot_nghiep"]
    nam_tc = thu_tu_ky(ky_som, khoa) / 2 if ky_som else None
    ly_do = []
    if not kq_so_nam["kha_thi"]:
        ly_do.append("khong_du_tin_chi")
    cpa = None
    nam_cpa = None
    if cpa_muc_tieu is not None:
        hl = hoc_cai_thien_toi_thieu(ket_qua, thang_diem, tong_tc, cpa_muc_tieu)
        ky_cpa = ky_tot_nghiep_khi_them(lo_trinh_som_nhat, hl["tc_hoc_lai"]) if hl["dat_duoc"] else None
        nam_cpa = thu_tu_ky(ky_cpa, khoa) / 2 if ky_cpa else None
        trong_han = hl["dat_duoc"] and nam_cpa is not None and nam_cpa <= so_nam
        cpa = {"cpa_muc_tieu": cpa_muc_tieu, **hl, "ky_tot_nghiep_som_nhat": ky_cpa,
               "so_nam_toi_thieu": nam_cpa, "trong_han": trong_han}
        if not hl["dat_duoc"]:
            ly_do.append("cpa_khong_the")
        elif not trong_han and (nam_tc is None or nam_cpa > nam_tc or kq_so_nam["kha_thi"]):
            ly_do.append("cpa_can_them_thoi_gian")      # chính việc học cải thiện (thêm TC) làm không kịp
    nam = [x for x in (nam_tc, nam_cpa) if x is not None]
    khong_the = "cpa_khong_the" in ly_do or not nam
    return {"kha_thi": not ly_do, "ly_do": ly_do,
            "so_nam_toi_thieu": None if khong_the else max(nam),
            "tin_chi": {"kha_thi": kq_so_nam["kha_thi"], "so_nam_toi_thieu": nam_tc, "ky_som_nhat": ky_som},
            "cpa": cpa}

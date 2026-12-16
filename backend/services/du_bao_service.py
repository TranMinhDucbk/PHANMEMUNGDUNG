"""Service Dự báo (chặng 6 bước 6b, 6c): đọc database rồi gọi phần tính thuần ở du_bao.py. Không lưu gì."""
from backend.core.database import get_connection
from backend.repositories import ctdt_repo, ke_hoach_repo, ket_qua_repo, mo_hinh_repo
from backend.services import du_bao


def doc_du_lieu(conn, mssv, ma_mo_dun=None):
    """Mọi dữ liệu du_bao.du_bao cần (trừ cpa_muc_tieu). ma_mo_dun: mô đun đang chọn trên form Lộ trình;
    không gửi thì lấy mô đun đã lưu trong hồ sơ sinh viên. Chưa train → None."""
    mo_hinh = mo_hinh_repo.lay_mo_hinh(conn)
    if mo_hinh is None:
        return None
    mo_dun = {md["ma_mo_dun"]: set(md["mon"]) for md in ke_hoach_repo.lay_mo_dun(conn, mssv)}
    ma_mo_dun = ma_mo_dun or ke_hoach_repo.lay_thong_tin(conn, mssv)["ma_mo_dun"]
    return dict(
        mo_hinh=mo_hinh,
        ket_qua=ket_qua_repo.lay_ket_qua(conn, mssv),
        thang_diem=ket_qua_repo.lay_thang_diem(conn, mssv),
        mon_ctdt=ctdt_repo.lay_mon_theo_ctdt(conn, mssv),
        khoi=mo_hinh_repo.lay_khoi_mon(conn, mssv),
        tien_quyet=ctdt_repo.lay_tien_quyet(conn, mssv),
        do_kho=mo_hinh_repo.lay_do_kho(conn),
        mon_mo_dun=mo_dun.get(ma_mo_dun, set()),
        dang_hoc={lh["ma_hp"] for lh in ket_qua_repo.lay_cac_lan_hoc(conn, mssv) if lh["diem"] is None},
        quy_che=ctdt_repo.lay_quy_che(conn, mssv),
    )


def kha_nang_dat(conn, mssv, cpa_muc_tieu, ma_mo_dun=None):
    """Xác suất (%) đạt CPA mục tiêu khi ra trường theo mô hình, nếu học tiếp như dự báo (không học cải thiện).
    Chưa train / chưa có điểm → None."""
    du_lieu = doc_du_lieu(conn, mssv, ma_mo_dun)
    if du_lieu is None:
        return None
    r = du_bao.du_bao(cpa_muc_tieu=cpa_muc_tieu, **du_lieu)
    if not r.get("du_du_lieu"):
        return None
    return {"xac_suat": r["xac_suat_dat"], "cpa_du_kien": r["cpa_du_kien"], "cpa_thap": r["cpa_thap"],
            "cpa_cao": r["cpa_cao"], "sai_so_do_that": r["mo_hinh"]["sai_so_do_that"],
            "ghi_chu": "Theo mô hình học trên dữ liệu GIẢ LẬP, nếu học tiếp các môn còn lại như dự báo "
                       "(không học cải thiện). Chỉ để tham khảo."}


def du_bao_sinh_vien(mssv):
    """Điểm dự báo các môn còn lại + CPA dự kiến khi ra trường của sinh viên mssv."""
    with get_connection() as conn:
        du_lieu = doc_du_lieu(conn, mssv)
    if du_lieu is None:
        return {"co_mo_hinh": False}
    return du_bao.du_bao(**du_lieu)

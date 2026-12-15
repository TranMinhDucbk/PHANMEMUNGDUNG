"""Service Dự báo (chặng 6 bước 6b): đọc database rồi gọi phần tính thuần ở du_bao.py. Không lưu gì."""
from backend.core.database import get_connection
from backend.repositories import ctdt_repo, ke_hoach_repo, ket_qua_repo, mo_hinh_repo
from backend.services import du_bao


def du_bao_sinh_vien(mssv):
    """Điểm dự báo các môn còn lại + CPA dự kiến khi ra trường của sinh viên mssv."""
    with get_connection() as conn:
        mo_hinh = mo_hinh_repo.lay_mo_hinh(conn)
        if mo_hinh is None:
            return {"co_mo_hinh": False}
        tt = ke_hoach_repo.lay_thong_tin(conn, mssv)
        mo_dun = {md["ma_mo_dun"]: set(md["mon"]) for md in ke_hoach_repo.lay_mo_dun(conn, mssv)}
        du_lieu = dict(
            ket_qua=ket_qua_repo.lay_ket_qua(conn, mssv),
            thang_diem=ket_qua_repo.lay_thang_diem(conn, mssv),
            mon_ctdt=ctdt_repo.lay_mon_theo_ctdt(conn, mssv),
            khoi=mo_hinh_repo.lay_khoi_mon(conn, mssv),
            tien_quyet=ctdt_repo.lay_tien_quyet(conn, mssv),
            do_kho=mo_hinh_repo.lay_do_kho(conn),
            mon_mo_dun=mo_dun.get(tt["ma_mo_dun"], set()),
            dang_hoc={lh["ma_hp"] for lh in ket_qua_repo.lay_cac_lan_hoc(conn, mssv) if lh["diem"] is None},
            quy_che=ctdt_repo.lay_quy_che(conn, mssv),
        )
    return du_bao.du_bao(mo_hinh=mo_hinh, **du_lieu)

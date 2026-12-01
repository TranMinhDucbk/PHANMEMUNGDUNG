"""Service nhập điểm: gom dữ liệu cho form, kiểm tra và lưu điểm."""
from backend.core.database import get_connection
from backend.repositories import ctdt_repo, ket_qua_repo
from backend.services.gpa_engine import tinh_cpa


class LoiNhapDiem(Exception):
    """Dữ liệu điểm không hợp lệ. Chứa danh sách mọi lỗi tìm được."""

    def __init__(self, cac_loi):
        super().__init__("; ".join(cac_loi))
        self.cac_loi = cac_loi


class KhongTimThay(Exception):
    """Không có lần học cần xóa."""


def tao_form(mssv):
    """Danh sách môn chia theo kỳ khuyến nghị, mỗi môn kèm các lần học đã nhập.
    Môn chưa có kỳ khuyến nghị (một số môn bổ trợ) gom vào nhóm ky = None ở cuối."""
    with get_connection() as conn:
        mon = ctdt_repo.lay_mon_theo_ctdt(conn, mssv)
        lan_hoc = ket_qua_repo.lay_cac_lan_hoc(conn, mssv)
        cac_hoc_ky = ctdt_repo.lay_cac_hoc_ky(conn)

    # ma_hp → [các lần học]
    theo_mon = {}
    for lh in lan_hoc:
        theo_mon.setdefault(lh["ma_hp"], []).append(
            {"ma_hoc_ky": lh["ma_hoc_ky"], "diem": lh["diem"]})

    # Gom theo kỳ, giữ thứ tự repository đã sắp
    cac_ky = []
    for m in mon:
        if not cac_ky or cac_ky[-1]["ky"] != m["ky"]:
            cac_ky.append({"ky": m["ky"], "mon": []})
        cac_ky[-1]["mon"].append({**m, "cac_lan_hoc": theo_mon.get(m["ma_hp"], [])})
        cac_ky[-1]["mon"][-1].pop("ky")

    return {"mssv": mssv, "cac_hoc_ky": cac_hoc_ky, "cac_ky": cac_ky}


def luu_bang_diem(mssv, ds_diem):
    """Kiểm tra TẤT CẢ dòng trước, có lỗi thì không lưu dòng nào.
    Hợp lệ thì lưu trong MỘT transaction, trả về số dòng thêm/sửa và CPA mới."""
    with get_connection() as conn:
        mon_hop_le = ctdt_repo.lay_ma_hp_trong_ctdt(conn, mssv)
        ky_hop_le = set(ctdt_repo.lay_cac_hoc_ky(conn))

        cac_loi = []
        for d in ds_diem:
            if d.ma_hp not in mon_hop_le:
                cac_loi.append(f"{d.ma_hp}: không thuộc chương trình đào tạo của bạn")
            if d.ma_hoc_ky not in ky_hop_le:
                cac_loi.append(f"{d.ma_hp}: học kỳ {d.ma_hoc_ky} không tồn tại")
        if cac_loi:
            raise LoiNhapDiem(cac_loi)

        da_co = {(lh["ma_hp"], lh["ma_hoc_ky"]) for lh in ket_qua_repo.lay_cac_lan_hoc(conn, mssv)}
        them_moi = cap_nhat = 0
        for d in ds_diem:
            ket_qua_repo.luu_diem(conn, mssv, d.ma_hp, d.ma_hoc_ky, d.diem)
            if (d.ma_hp, d.ma_hoc_ky) in da_co:
                cap_nhat += 1
            else:
                them_moi += 1

        # Tính lại CPA ngay trong transaction, thấy luôn dữ liệu vừa ghi
        cpa = tinh_cpa(ket_qua_repo.lay_ket_qua(conn, mssv), ket_qua_repo.lay_thang_diem(conn, mssv))

    return {"them_moi": them_moi, "cap_nhat": cap_nhat, **cpa}


def xoa_lan_hoc(mssv, ma_hp, ma_hoc_ky):
    """Xóa một lần học nhập nhầm, trả về CPA mới."""
    with get_connection() as conn:
        if ket_qua_repo.xoa_lan_hoc(conn, mssv, ma_hp, ma_hoc_ky) == 0:
            raise KhongTimThay(f"Không có điểm {ma_hp} kỳ {ma_hoc_ky} để xóa")
        cpa = tinh_cpa(ket_qua_repo.lay_ket_qua(conn, mssv), ket_qua_repo.lay_thang_diem(conn, mssv))
    return {"da_xoa": f"{ma_hp} kỳ {ma_hoc_ky}", **cpa}

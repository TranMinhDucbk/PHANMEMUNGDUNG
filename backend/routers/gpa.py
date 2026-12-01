"""Tầng router: nhận request HTTP, gọi repository + service, trả JSON.
Không viết SQL, không tính toán ở đây. Mọi API đều cần đăng nhập."""
from fastapi import APIRouter, Depends, HTTPException

from backend.core.database import get_connection
from backend.core.phan_quyen import kiem_tra_quyen_xem, lay_nguoi_dung_hien_tai
from backend.repositories.ket_qua_repo import lay_ket_qua, lay_thang_diem
from backend.services.gpa_engine import tinh_cpa, tinh_gpa

router = APIRouter(prefix="/api", tags=["GPA / CPA"])


def _lay_du_lieu(mssv):
    """Lấy bảng điểm + thang điểm. Không có sinh viên thì trả lỗi 404."""
    with get_connection() as conn:
        thang_diem = lay_thang_diem(conn, mssv)
        if not thang_diem:
            raise HTTPException(status_code=404, detail=f"Không tìm thấy sinh viên {mssv}")
        ket_qua = lay_ket_qua(conn, mssv)
    return ket_qua, thang_diem


@router.get("/cpa/{mssv}")
def xem_cpa(mssv: str, nguoi_dung=Depends(lay_nguoi_dung_hien_tai)):
    """CPA hiện tại và số tín chỉ tích lũy."""
    kiem_tra_quyen_xem(nguoi_dung, mssv)
    ket_qua, thang_diem = _lay_du_lieu(mssv)
    return {"mssv": mssv, **tinh_cpa(ket_qua, thang_diem)}


@router.get("/gpa/{mssv}")
def xem_gpa(mssv: str, nguoi_dung=Depends(lay_nguoi_dung_hien_tai)):
    """GPA từng học kỳ."""
    kiem_tra_quyen_xem(nguoi_dung, mssv)
    ket_qua, thang_diem = _lay_du_lieu(mssv)
    cac_ky = sorted({kq["ma_hoc_ky"] for kq in ket_qua})
    return {"mssv": mssv, "cac_ky": [tinh_gpa(ket_qua, thang_diem, ky) for ky in cac_ky]}

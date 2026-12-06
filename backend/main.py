"""Điểm khởi động backend.
Chạy: uvicorn backend.main:app --reload
Giao diện: http://127.0.0.1:8000/   ·   Tài liệu API: http://127.0.0.1:8000/docs"""
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from backend.routers import auth, gpa, ke_hoach, ket_qua, nhan_xet, quan_tri, what_if

app = FastAPI(title="KTPMUD API", description="Gợi ý tín chỉ, xếp TKB, tính GPA/CPA")

app.include_router(auth.router)
app.include_router(gpa.router)
app.include_router(ket_qua.router)
app.include_router(quan_tri.router)
app.include_router(nhan_xet.router)
app.include_router(what_if.router)
app.include_router(ke_hoach.router)


@app.get("/api")
def kiem_tra_api():
    return {"thong_bao": "KTPMUD API đang chạy. Xem /docs"}


# Frontend: phục vụ file tĩnh trong thư mục frontend/ (HTML, CSS, JS, ảnh).
# Đặt CUỐI CÙNG: mount "/" bắt mọi đường dẫn, nên các route /api, /docs phải khai báo trước.
# html=True: vào "/" thì tự trả về frontend/index.html.
app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")

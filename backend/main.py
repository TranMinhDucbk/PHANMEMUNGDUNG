"""Điểm khởi động backend.
Chạy: uvicorn backend.main:app --reload
Tài liệu API: http://127.0.0.1:8000/docs"""
from fastapi import FastAPI

from backend.routers import auth, gpa, ket_qua

app = FastAPI(title="KTPMUD API", description="Gợi ý tín chỉ, xếp TKB, tính GPA/CPA")

app.include_router(auth.router)
app.include_router(gpa.router)
app.include_router(ket_qua.router)


@app.get("/")
def trang_chu():
    return {"thong_bao": "KTPMUD API đang chạy. Xem /docs"}

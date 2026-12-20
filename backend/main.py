"""Điểm khởi động backend.
Chạy trên máy: uvicorn backend.main:app --reload
Chạy trên Render: uvicorn backend.main:app --host 0.0.0.0 --port $PORT   (Render cho biết cổng qua biến PORT)
Giao diện: http://127.0.0.1:8000/   ·   Tài liệu API: http://127.0.0.1:8000/docs"""
from fastapi import FastAPI, Request
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.staticfiles import StaticFiles

from backend.routers import auth, dieu_kien, du_bao, gpa, ke_hoach, ket_qua, nhan_xet, quan_tri, tkb, what_if

app = FastAPI(title="KTPMUD API", description="Gợi ý tín chỉ, xếp TKB, tính GPA/CPA")
# Nén gzip phản hồi lớn hơn 1 KB (trình duyệt tự giải nén). Danh sách lớp đọc từ file TKB ~450 KB → ~30 KB.
app.add_middleware(GZipMiddleware, minimum_size=1000)


@app.middleware("http")
async def khong_dung_ban_cu(request: Request, call_next):
    """File giao diện (HTML/CSS/JS): bảo trình duyệt LUÔN hỏi lại máy chủ trước khi dùng bản đã lưu.
    Không đổi thì máy chủ trả 304 (rất nhẹ); có bản mới (vừa deploy) thì tải bản mới.
    Tránh lỗi trình duyệt dùng api.js cũ sau khi cập nhật (đã gặp ở chặng 5)."""
    phan_hoi = await call_next(request)
    if not request.url.path.startswith(("/api", "/docs", "/openapi")):
        phan_hoi.headers["Cache-Control"] = "no-cache"
    return phan_hoi

app.include_router(auth.router)
app.include_router(gpa.router)
app.include_router(ket_qua.router)
app.include_router(quan_tri.router)
app.include_router(nhan_xet.router)
app.include_router(what_if.router)
app.include_router(ke_hoach.router)
app.include_router(tkb.router)
app.include_router(du_bao.router)
app.include_router(dieu_kien.router)


@app.get("/api")
def kiem_tra_api():
    return {"thong_bao": "KTPMUD API đang chạy. Xem /docs"}


# Frontend: phục vụ file tĩnh trong thư mục frontend/ (HTML, CSS, JS, ảnh).
# Đặt CUỐI CÙNG: mount "/" bắt mọi đường dẫn, nên các route /api, /docs phải khai báo trước.
# html=True: vào "/" thì tự trả về frontend/index.html.
app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")

# KTPMUD — Gợi ý tín chỉ, xếp thời khóa biểu và tính GPA/CPA cho sinh viên ET1

Đồ án môn **Kĩ thuật phần mềm ứng dụng** (ĐHBK Hà Nội, GVHD TS. Phạm Doãn Tĩnh).
**Không phải hệ thống chính thức của Đại học Bách khoa Hà Nội**; không dùng tài khoản trường, điểm do sinh viên tự nhập.

**Web:** https://phanmemungdung.onrender.com (gói miễn phí: lần mở đầu sau 15 phút không dùng có thể chờ ~1 phút).

**Hướng dẫn sử dụng:** [huong-dan-su-dung.md](huong-dan-su-dung.md)

## Chức năng

| Trang | Nội dung |
|---|---|
| Đăng ký / đăng nhập | Email `@sis.hust.edu.vn` + mã 6 số (10 phút), tự đặt mật khẩu; quên mật khẩu; token JWT 60 phút |
| Tổng quan | CPA, tín chỉ tích lũy, GPA từng kỳ (biểu đồ), **điều kiện tốt nghiệp**, thời khóa biểu kỳ này |
| Kết quả học tập | Kỳ hiện tại + môn đang học; học phần điều kiện (quốc phòng, tiếng Anh, thể chất) dạng **tick**; nhập điểm hệ 10, học lại / cải thiện |
| Kế hoạch học tập | **Lộ trình** đến khi tốt nghiệp (kịch bản, mô đun, số năm, khả thi / bất khả thi, nhãn độ khó, nhận xét kỳ); **Dự báo** điểm từng môn + CPA dự kiến; **Mục tiêu CPA** (cần đạt bao nhiêu, học cải thiện môn nào, xác suất đạt) |
| Thời khóa biểu | Đọc file TKB của trường (.xlsx/.csv), xếp tối đa 5 phương án (né giờ bận, ưu tiên ngày nghỉ), lưu TKB; lưu TKB **đang học** (môn tự thành "đang học") |
| Đánh giá | Mỗi tài khoản 1 đánh giá 1–5 sao, admin trả lời / ẩn |
| Quản trị | Tài khoản (tạo, khóa / mở), thống kê ẩn danh (nhóm ≥ 5 người), kiểm duyệt đánh giá, mô hình học máy + **Train lại** |

Quy chế: GDTC, GDQP, ngoại ngữ không tính CPA; CPA lấy điểm cao nhất mỗi môn; GPA kỳ tính cả môn F; tín chỉ từng F > 5% tổng TC thì hạ một bậc xếp loại. Hai chương trình đào tạo: **ET1** (K69 trở về trước, 126 TC) và **ET1-K70** (K70 trở đi, 132 TC), chọn tự động theo khóa.

> Phần học máy (độ khó môn K-Means 5 mức, hồi quy dự đoán điểm, xác suất đạt CPA) huấn luyện trên **dữ liệu GIẢ LẬP** 600 sinh viên, hiệu chỉnh theo khảo sát 37 sinh viên ET1. Kết quả chỉ để tham khảo.

## Công nghệ và kiến trúc

| Phần | Công nghệ |
|---|---|
| Database | PostgreSQL (máy: 18; web: **Neon**), 28 bảng + 2 view, chuẩn 3NF |
| Backend | Python 3.14, FastAPI, psycopg 3, bcrypt, PyJWT; 3 tầng `routers/` → `services/` → `repositories/` |
| Frontend | HTML + CSS + JavaScript thuần, FastAPI phục vụ file tĩnh |
| Học máy | pandas, scikit-learn (K-Means, Linear Regression; so sánh Random Forest) |
| Gửi mail | Mailjet API (HTTPS) |
| Triển khai | **Render** (tự deploy khi push `main`) + Neon |

```
backend/   main.py, core/ (cấu hình, DB, bảo mật, gửi mail), schemas/, routers/, services/, repositories/, scripts/tao_admin.py
database/  schema.sql, seed.sql, migrations/001–010
frontend/  *.html, css/style.css, js/, assets/
ml/        sinh_du_lieu, doc_khao_sat, hieu_chinh, do_kho, du_doan_diem, pipeline
seed/      gen_seed.py + CSV chương trình đào tạo
tests/     pytest (không cần database) + test SQL (psql)
docs/      quy chế + CTĐT ET1, thiết kế database
```

## Chạy trên máy (Windows, cmd)

1. Cài Python 3.14 và PostgreSQL; tạo database `ktpmud`.
2. Môi trường ảo và thư viện:
   ```
   python -m venv .venv
   .venv\Scripts\activate
   python -m pip install -r requirements.txt
   ```
3. Chép `.env.example` thành `.env`, điền `DB_PASSWORD`, `SECRET_KEY` (chuỗi ngẫu nhiên dài), để `EMAIL_CHE_DO=console` (mã xác thực in ra cửa sổ cmd). **Không commit `.env`.**
4. Tạo cấu trúc + dữ liệu chương trình đào tạo (cài mới, không cần chạy migration):
   ```
   psql -U postgres -d ktpmud -f database\schema.sql
   psql -U postgres -d ktpmud -f database\seed.sql
   ```
   Database cũ thì chạy các migration còn thiếu theo thứ tự, ví dụ `psql -U postgres -d ktpmud -f database\migrations\010_hoc_phan_dieu_kien.sql` (chạy lại không lỗi).
5. Tạo tài khoản quản trị đầu tiên: `python -m backend.scripts.tao_admin admin`
6. Huấn luyện mô hình học máy (sinh 600 sinh viên giả lập, K-Means, hồi quy; ~35 giây):
   ```
   python -m ml.pipeline
   ```
   Chỉ train lại trên dữ liệu đang có: `python -m ml.pipeline --khong-sinh` (hoặc nút **Train lại** ở trang Quản trị).
7. Chạy web: `uvicorn backend.main:app --reload` rồi mở http://127.0.0.1:8000/ (tài liệu API: `/docs`).

## Kiểm thử

```
python -m pytest tests -q
```

Không cần database (repository được thay bằng dữ liệu giả); khoảng 4 phút vì bcrypt cố ý chậm. Test SQL chạy bằng `psql -f tests\test_*.sql` trên database có dữ liệu (`test_*.sql` tự ROLLBACK).

## Triển khai (Render + Neon)

- Render: Build `pip install -r requirements.txt`; Start `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`.
- Biến môi trường: `DATABASE_URL` (Neon, không `-pooler`), `SECRET_KEY`, `EMAIL_CHE_DO=api`, `MAILJET_API_KEY`, `MAILJET_SECRET_KEY`, `EMAIL_GUI_TU`.
- Đổi database: viết migration mới, **chạy trên Neon trước** rồi mới push code đọc cột / bảng mới. Không nạp `tests/du_lieu_mau.sql` lên Neon.

## Nhóm

Nguyễn Nhật Minh, Trần Minh Đức, Lại Văn Tuân, Nguyễn Trung Phúc, Phạm Bá Hưng.

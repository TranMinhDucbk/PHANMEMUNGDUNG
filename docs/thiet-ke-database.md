# Thiết kế database KTPMUD

- Hệ quản trị: **PostgreSQL 14+** (máy phát triển: bản 18; triển khai web: **Neon**)
- Chuẩn hóa: **3NF**
- File: `schema.sql` (tạo bảng + view), `seed.sql` (dữ liệu ET1 / ET1-K70), `gen_seed.py` (sinh lại seed từ CSV)
- Đã chạy thử trên PostgreSQL 16: tạo bảng, nạp seed và tính CPA mẫu đều đúng.

## Các nhóm bảng (28 bảng + 2 view)

| Nhóm | Bảng | Dùng cho |
|---|---|---|
| Quy chế | `quy_che`, `thang_diem`, `xep_loai_tot_nghiep` | GPA engine, kiểm tra tốt nghiệp |
| Chương trình | `chuong_trinh`, `nhom_hoc_phan`, `hoc_phan`, `ctdt_hoc_phan`, `mo_dun`, `mo_dun_hoc_phan`, `tien_quyet` | Planner, kiểm tra tiến độ |
| Học kỳ | `hoc_ky`, `hoc_phan_mo` | Planner (lọc theo kỳ mở thực tế) |
| Sinh viên | `sinh_vien`, `ket_qua`, `lich_ban`, `tai_khoan`, `ma_xac_thuc` | Mọi engine; `ma_xac_thuc` cho đăng ký / quên mật khẩu (migration 003) |
| Đánh giá | `nhan_xet` | Bình luận công khai, admin trả lời / ẩn (migration 004) |
| Kế hoạch | `ke_hoach`, `ke_hoach_hoc_phan` | Planner |
| ML | `pho_diem`, `mo_hinh_ml`, `do_kho_hoc_phan`, `du_doan_diem` | ML module |
| View | `v_diem_tot_nhat`, `v_cpa` | Điểm cao nhất mỗi môn, CPA hiện tại |

## Các quyết định chuẩn hóa chính

1. **Tách `hoc_phan` và `ctdt_hoc_phan`.** Tên và số tín chỉ chỉ phụ thuộc mã HP. Nhóm, kỳ khuyến nghị, bắt buộc phụ thuộc cặp (mã CTĐT, mã HP), vì cùng một môn có thể thuộc nhóm khác ở ngành khác (tránh vi phạm 2NF).
2. **`tinh_cpa` đặt ở `nhom_hoc_phan`, không ở học phần.** Tránh phụ thuộc bắc cầu mã HP → nhóm → tính CPA (3NF).
3. **Kỳ khuyến nghị "3,4,5" tách thành `ky_tu`, `ky_den`.** Một ô một giá trị (1NF).
4. **Mô đun là quan hệ nhiều-nhiều** (`mo_dun_hoc_phan`). Một môn như ET4230 thuộc 4 mô đun mà không lặp dữ liệu.
5. **`ket_qua` chỉ lưu điểm hệ 10.** Điểm chữ và hệ 4 tra từ `thang_diem` theo quy chế của sinh viên (3NF). Sinh viên nhập điểm hệ 10 (đã chốt, không dùng phương án lưu điểm chữ). Mỗi lần học là một dòng, khóa (MSSV, mã HP, học kỳ), nên học lại/cải thiện không mất lịch sử.
6. **Quy tắc quy chế nằm trong dữ liệu, không hard-code:** ngưỡng 5% TC bị F, CPA tối thiểu tốt nghiệp, ngưỡng xếp loại.
7. **Dữ liệu giả lập dùng chung bảng thật**, phân biệt bằng cột `sinh_vien.la_du_lieu_gia`.
8. **Kết quả ML gắn với phiên bản mô hình** (`mo_hinh_ml`), để so sánh mô hình cũ và mới.

## Các bản migration (`database/migrations/`)

Bộ migration hiện có từ `001` đến `010` (không có file `002`):

- `001_tai_khoan.sql`: tài khoản đăng nhập.
- `003_xac_thuc_email.sql`: mã xác thực email đăng ký / quên mật khẩu.
- `004_nhan_xet.sql`: đánh giá / bình luận công khai.
- `005_lich_ban_theo_gio.sql`: lịch bận theo khung giờ.
- `006_tkb_da_luu.sql`: thời khóa biểu đã lưu theo từng kỳ.
- `007_khoi_kien_thuc.sql`: phân nhóm khối kiến thức.
- `008_ctdt_et1_k70.sql`: chương trình đào tạo ET1-K70 (132 TC).
- `009_mo_hinh_tham_so.sql`: tham số lưu trữ mô hình học máy.
- `010_hoc_phan_dieu_kien.sql`: học phần điều kiện dạng tick (GDTC, GDQP, ngoại ngữ).

## Ghi chú

- Nhóm tốt nghiệp (8 TC) gồm ET3270, ET4900, ET4920. Hai cách hoàn thành (ET4920 hoặc ET4900 + ET3270) đều cộng đủ 8 TC, nên không cần bảng riêng.
- `tien_quyet` đã nạp 28 quan hệ (26 học trước, 1 tiên quyết, 1 song hành) từ `seed/tien_quyet_ET1.csv`. 4 cặp trùng kỳ khuyến nghị (ET2100–ET2031, ET2080–ET3230, ET4291–ET3300, ET3180–ET3250) đã xác nhận giữ là học trước (Planner xếp môn điều kiện ở kỳ trước).
- Tính năng tài liệu (có thể có) chưa có bảng; thêm sau nếu làm.

## Cách cài đặt

```bash
createdb ktpmud
psql -d ktpmud -f schema.sql
psql -d ktpmud -f seed.sql
```

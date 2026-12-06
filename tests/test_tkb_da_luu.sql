-- Kiểm tra migration 006 (tkb_lop + tkb_buoi: thời khóa biểu đã lưu). Chạy:
--   psql -U postgres -d ktpmud -P pager=off -f tests\test_tkb_da_luu.sql
-- Mọi thao tác nằm trong một transaction và ROLLBACK ở cuối: không để lại dữ liệu.
SET client_encoding = 'UTF8';
\set ON_ERROR_STOP off
BEGIN;
INSERT INTO hoc_ky (ma_hoc_ky, nam_bat_dau, ky) VALUES ('20252', 2025, 2) ON CONFLICT DO NOTHING;

\echo '1. Lưu lớp ET3210 169170 (LT+BT) của TEST01 kỳ 20252 + 1 buổi -> INSERT 0 1 (2 lần)'
INSERT INTO tkb_lop (mssv, ma_hoc_ky, ma_hp, ma_lop, loai) VALUES ('TEST01', '20252', 'ET3210', '169170', 'LT+BT');
INSERT INTO tkb_buoi (ma_tkb_lop, thu, gio_bat_dau, gio_ket_thuc, tuan, phong)
SELECT ma_tkb_lop, 6, '12:30', '14:55', '25-32,34-42', 'D4-304' FROM tkb_lop WHERE ma_lop = '169170' AND mssv = 'TEST01';

\echo '2. Lưu trùng lớp 169170 cùng kỳ -> LỖI unique'
SAVEPOINT a;
INSERT INTO tkb_lop (mssv, ma_hoc_ky, ma_hp, ma_lop, loai) VALUES ('TEST01', '20252', 'ET3210', '169170', 'LT+BT');
ROLLBACK TO a;

\echo '3. Buổi kết thúc trước bắt đầu -> LỖI check constraint'
SAVEPOINT b;
INSERT INTO tkb_buoi (ma_tkb_lop, thu, gio_bat_dau, gio_ket_thuc)
SELECT ma_tkb_lop, 6, '14:55', '12:30' FROM tkb_lop WHERE ma_lop = '169170' AND mssv = 'TEST01';
ROLLBACK TO b;

\echo '4. Môn không có -> LỖI khóa ngoại'
SAVEPOINT c;
INSERT INTO tkb_lop (mssv, ma_hoc_ky, ma_hp, ma_lop) VALUES ('TEST01', '20252', 'XX9999', '1');
ROLLBACK TO c;

\echo '5. Xóa lớp -> buổi tự xóa theo (ON DELETE CASCADE): mong đợi 1 rồi 0'
SELECT count(*) AS so_buoi_truoc FROM tkb_buoi b JOIN tkb_lop l USING (ma_tkb_lop) WHERE l.mssv = 'TEST01';
DELETE FROM tkb_lop WHERE mssv = 'TEST01' AND ma_hoc_ky = '20252';
SELECT count(*) AS so_buoi_sau FROM tkb_buoi;

ROLLBACK;

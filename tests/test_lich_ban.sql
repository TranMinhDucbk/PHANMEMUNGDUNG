-- Kiểm tra migration 005 (bảng lich_ban theo giờ). Chạy:
--   psql -U postgres -d ktpmud -P pager=off -f tests\test_lich_ban.sql
-- Mọi thao tác nằm trong một transaction và ROLLBACK ở cuối: không để lại dữ liệu.
SET client_encoding = 'UTF8';
\set ON_ERROR_STOP off
BEGIN;

\echo '1. Thêm giờ bận hợp lệ (TEST01, thứ 3, 18:00–21:00) -> INSERT 0 1'
INSERT INTO lich_ban (mssv, thu, gio_bat_dau, gio_ket_thuc, ghi_chu)
VALUES ('TEST01', 3, '18:00', '21:00', 'đi làm thêm');

\echo '2. Giờ kết thúc trước giờ bắt đầu -> LỖI check constraint'
SAVEPOINT a;
INSERT INTO lich_ban (mssv, thu, gio_bat_dau, gio_ket_thuc) VALUES ('TEST01', 3, '10:00', '09:00');
ROLLBACK TO a;

\echo '3. Thứ 9 -> LỖI check constraint'
SAVEPOINT b;
INSERT INTO lich_ban (mssv, thu, gio_bat_dau, gio_ket_thuc) VALUES ('TEST01', 9, '08:00', '09:00');
ROLLBACK TO b;

\echo '4. MSSV không tồn tại -> LỖI khóa ngoại'
SAVEPOINT c;
INSERT INTO lich_ban (mssv, thu, gio_bat_dau, gio_ket_thuc) VALUES ('KHONGCO', 2, '08:00', '09:00');
ROLLBACK TO c;

\echo '5. Giờ bận của TEST01 (mong đợi 1 dòng)'
SELECT thu, gio_bat_dau, gio_ket_thuc, ghi_chu FROM lich_ban WHERE mssv = 'TEST01';

ROLLBACK;

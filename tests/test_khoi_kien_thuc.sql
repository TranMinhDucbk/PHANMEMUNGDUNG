-- Kiểm tra migration 007 (khối kiến thức). Chạy:
--   psql -U postgres -d ktpmud -P pager=off -f tests\test_khoi_kien_thuc.sql
-- Mọi thao tác nằm trong một transaction và ROLLBACK ở cuối: không để lại dữ liệu.
SET client_encoding = 'UTF8';
\set ON_ERROR_STOP off
BEGIN;

\echo '1. Số môn mỗi khối (mong đợi 10 khối, tổng 73 môn: 63 của ET1 + 10 môn mới của ET1-K70)'
SELECT k.thu_tu, k.ten_khoi, count(h.ma_hp) AS so_mon, coalesce(sum(h.so_tc), 0) AS tong_tc
FROM khoi_kien_thuc k LEFT JOIN hoc_phan h ON h.ma_khoi = k.ma_khoi
GROUP BY k.thu_tu, k.ten_khoi ORDER BY k.thu_tu;

\echo '2. Môn TÍNH CPA của ET1, ET1-K70 mà chưa có khối (mong đợi 0 dòng)'
SELECT c.ma_hp
FROM ctdt_hoc_phan c
JOIN nhom_hoc_phan n ON n.ma_ctdt = c.ma_ctdt AND n.ma_nhom = c.ma_nhom
JOIN hoc_phan h      ON h.ma_hp = c.ma_hp
WHERE c.ma_ctdt IN ('ET1', 'ET1-K70') AND n.tinh_cpa AND h.ma_khoi IS NULL;

\echo '3. Môn KHÔNG tính CPA mà có khối (mong đợi 0)'
SELECT count(*) AS so_mon
FROM ctdt_hoc_phan c
JOIN nhom_hoc_phan n ON n.ma_ctdt = c.ma_ctdt AND n.ma_nhom = c.ma_nhom
JOIN hoc_phan h      ON h.ma_hp = c.ma_hp
WHERE c.ma_ctdt = 'ET1' AND NOT n.tinh_cpa AND h.ma_khoi IS NOT NULL;

\echo '4. Gán khối không tồn tại -> LỖI khóa ngoại'
SAVEPOINT a;
UPDATE hoc_phan SET ma_khoi = 'KHONG_CO' WHERE ma_hp = 'MI1111';
ROLLBACK TO a;

\echo '5. Hai khối trùng tên -> LỖI unique'
SAVEPOINT b;
INSERT INTO khoi_kien_thuc VALUES ('TOAN_2', 'Toán', 99);
ROLLBACK TO b;

ROLLBACK;

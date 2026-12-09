-- Kiểm tra migration 008 (CTĐT ET1-K70, điều kiện riêng từng CTĐT). Chạy:
--   psql -U postgres -d ktpmud -P pager=off -f tests\test_ctdt_k70.sql
-- Mọi thao tác nằm trong một transaction và ROLLBACK ở cuối: không để lại dữ liệu.
SET client_encoding = 'UTF8';
\set ON_ERROR_STOP off
BEGIN;

\echo '1. Hai CTĐT của ngành ET1 (mong đợi ET1: 126 TC, đến K69; ET1-K70: 132 TC, từ K70)'
SELECT ma_ctdt, tong_tc, ma_nganh, khoa_tu, khoa_den FROM chuong_trinh ORDER BY ma_ctdt;

\echo '2. TC mỗi nhóm (tc_yeu_cau giống nhau, trừ MO_DUN: 15 / 21)'
SELECT n.ma_nhom, n.ma_ctdt, n.tc_yeu_cau, count(c.ma_hp) AS so_mon, coalesce(sum(h.so_tc), 0) AS tong_tc
FROM nhom_hoc_phan n
LEFT JOIN ctdt_hoc_phan c ON c.ma_ctdt = n.ma_ctdt AND c.ma_nhom = n.ma_nhom
LEFT JOIN hoc_phan h      ON h.ma_hp = c.ma_hp
WHERE n.ma_nhom IN ('TOAN_KHCB', 'CS_COTLOI', 'MO_DUN', 'TOT_NGHIEP')
GROUP BY n.ma_nhom, n.ma_ctdt, n.tc_yeu_cau ORDER BY n.ma_nhom, n.ma_ctdt;

\echo '3. Mỗi mô đun K70 có 7 môn / 21 TC (mong đợi 5 dòng 7 | 21)'
SELECT m.ma_mo_dun, count(*) AS so_mon, sum(h.so_tc) AS tong_tc
FROM mo_dun_hoc_phan m JOIN hoc_phan h ON h.ma_hp = m.ma_hp
WHERE m.ma_ctdt = 'ET1-K70' GROUP BY m.ma_mo_dun ORDER BY m.ma_mo_dun;

\echo '4. Môn chỉ có ở một CTĐT (mong đợi ET1: MI2020, ET3230, ET3241, ET3260; ET1-K70: MI2036, ET3231, ET3242, ET4712 + 6 môn mô đun mới)'
SELECT ma_ctdt, string_agg(ma_hp, ', ' ORDER BY ma_hp) FROM (
  SELECT 'ET1' AS ma_ctdt, ma_hp FROM ctdt_hoc_phan WHERE ma_ctdt = 'ET1'
  EXCEPT SELECT 'ET1', ma_hp FROM ctdt_hoc_phan WHERE ma_ctdt = 'ET1-K70'
  UNION ALL
  (SELECT 'ET1-K70', ma_hp FROM ctdt_hoc_phan WHERE ma_ctdt = 'ET1-K70'
   EXCEPT SELECT 'ET1-K70', ma_hp FROM ctdt_hoc_phan WHERE ma_ctdt = 'ET1')) x
GROUP BY ma_ctdt ORDER BY ma_ctdt;

\echo '5. Điều kiện mỗi CTĐT (mong đợi 28 | 28) và điều kiện đổi mã của K70'
SELECT ma_ctdt, count(*) FROM tien_quyet GROUP BY ma_ctdt ORDER BY ma_ctdt;
SELECT ma_hp, ma_hp_truoc, loai FROM tien_quyet
WHERE ma_ctdt = 'ET1-K70' AND (ma_hp IN ('MI2036', 'ET3231', 'ET3242', 'ET4712') OR ma_hp_truoc IN ('MI2036', 'ET3231', 'ET3242', 'ET4712'))
ORDER BY ma_hp, ma_hp_truoc;

\echo '6. Điều kiện ET1 dùng môn không có trong CTĐT ET1 -> LỖI khóa ngoại'
SAVEPOINT a;
INSERT INTO tien_quyet (ma_ctdt, ma_hp, ma_hp_truoc, loai) VALUES ('ET1', 'ET4070', 'MI2036', 'hoc_truoc');
ROLLBACK TO a;

\echo '7. Cùng điều kiện ở hai CTĐT khác nhau -> được (mỗi CTĐT một bộ)'
SAVEPOINT b;
INSERT INTO tien_quyet (ma_ctdt, ma_hp, ma_hp_truoc, loai) VALUES ('ET1-K70', 'ET3300', 'ET2040', 'hoc_truoc');
INSERT INTO tien_quyet (ma_ctdt, ma_hp, ma_hp_truoc, loai) VALUES ('ET1', 'ET3300', 'ET2040', 'hoc_truoc');
ROLLBACK TO b;

ROLLBACK;

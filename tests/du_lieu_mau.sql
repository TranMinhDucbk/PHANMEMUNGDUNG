-- Dữ liệu mẫu cố định cho backend (KHÔNG rollback)
-- Đáp án đúng: cpa = 3.10, tc_tich_luy = 10
-- Chạy nhiều lần vẫn an toàn nhờ ON CONFLICT DO NOTHING
-- Chạy: psql -U postgres -d ktpmud -f tests\du_lieu_mau.sql

SET client_encoding = 'UTF8';  -- file lưu UTF-8; cmd Windows mặc định WIN1252

INSERT INTO sinh_vien (mssv, ho_dem, ten, ma_ctdt, khoa, cpa_muc_tieu, la_du_lieu_gia)
VALUES ('TEST01', 'Nguyễn Văn', 'A', 'ET1', 69, 3.2, TRUE)
ON CONFLICT (mssv) DO NOTHING;

INSERT INTO ket_qua (mssv, ma_hp, ma_hoc_ky, diem_he_10) VALUES
 ('TEST01', 'MI1111', '20241', 8.7),  -- A
 ('TEST01', 'MI1141', '20241', 3.5),  -- F lần 1
 ('TEST01', 'MI1141', '20242', 7.2),  -- học lại được B
 ('TEST01', 'PH1111', '20241', 5.2),  -- D+
 ('TEST01', 'PE1014', '20241', 9.0)   -- thể chất, không tính CPA
ON CONFLICT DO NOTHING;

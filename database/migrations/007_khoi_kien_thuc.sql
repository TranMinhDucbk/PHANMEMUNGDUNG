-- Migration 007: khối kiến thức (cho ML, chặng 6). Nhóm môn theo NỘI DUNG (Toán, Tín hiệu, Lập trình...),
-- khác nhom_hoc_phan (nhóm theo CTĐT). Dùng cho: khảo sát độ khó, năng lực sinh viên khi sinh dữ liệu giả lập,
-- đặc trưng của mô hình (điểm trung bình theo khối).
-- Chạy:  psql -U postgres -d ktpmud -f database\migrations\007_khoi_kien_thuc.sql
-- Dữ liệu lấy từ seed/khoi_kien_thuc.csv và seed/khoi_hoc_phan_ET1.csv. Chạy lại không lỗi.

SET client_encoding = 'UTF8';

BEGIN;

CREATE TABLE IF NOT EXISTS khoi_kien_thuc (
    ma_khoi   VARCHAR(20)  PRIMARY KEY,
    ten_khoi  VARCHAR(100) NOT NULL UNIQUE,
    thu_tu    SMALLINT     NOT NULL UNIQUE
);

-- NULL = môn không tính CPA (ngoại ngữ, GDQP, GDTC) hoặc môn mới chưa phân khối
ALTER TABLE hoc_phan ADD COLUMN IF NOT EXISTS ma_khoi VARCHAR(20) REFERENCES khoi_kien_thuc(ma_khoi);

INSERT INTO khoi_kien_thuc VALUES ('TOAN', 'Toán', 1) ON CONFLICT (ma_khoi) DO NOTHING;
INSERT INTO khoi_kien_thuc VALUES ('VAT_LY', 'Vật lý', 2) ON CONFLICT (ma_khoi) DO NOTHING;
INSERT INTO khoi_kien_thuc VALUES ('LAP_TRINH', 'Lập trình & phần mềm', 3) ON CONFLICT (ma_khoi) DO NOTHING;
INSERT INTO khoi_kien_thuc VALUES ('MACH_DIEN_TU', 'Mạch & điện tử', 4) ON CONFLICT (ma_khoi) DO NOTHING;
INSERT INTO khoi_kien_thuc VALUES ('TIN_HIEU', 'Tín hiệu & thông tin', 5) ON CONFLICT (ma_khoi) DO NOTHING;
INSERT INTO khoi_kien_thuc VALUES ('TRUONG_SONG', 'Trường - sóng - vô tuyến', 6) ON CONFLICT (ma_khoi) DO NOTHING;
INSERT INTO khoi_kien_thuc VALUES ('MAY_TINH', 'Máy tính - nhúng - mạng', 7) ON CONFLICT (ma_khoi) DO NOTHING;
INSERT INTO khoi_kien_thuc VALUES ('CHINH_TRI', 'Lý luận chính trị - pháp luật', 8) ON CONFLICT (ma_khoi) DO NOTHING;
INSERT INTO khoi_kien_thuc VALUES ('KY_NANG', 'Kỹ năng - bổ trợ', 9) ON CONFLICT (ma_khoi) DO NOTHING;
INSERT INTO khoi_kien_thuc VALUES ('THUC_HANH', 'Thực hành - đồ án', 10) ON CONFLICT (ma_khoi) DO NOTHING;

UPDATE hoc_phan SET ma_khoi = 'TOAN' WHERE ma_hp = 'MI1111';
UPDATE hoc_phan SET ma_khoi = 'TOAN' WHERE ma_hp = 'MI1121';
UPDATE hoc_phan SET ma_khoi = 'TOAN' WHERE ma_hp = 'MI1131';
UPDATE hoc_phan SET ma_khoi = 'TOAN' WHERE ma_hp = 'MI1141';
UPDATE hoc_phan SET ma_khoi = 'TOAN' WHERE ma_hp = 'MI2020';
UPDATE hoc_phan SET ma_khoi = 'TOAN' WHERE ma_hp = 'MI2010';
UPDATE hoc_phan SET ma_khoi = 'VAT_LY' WHERE ma_hp = 'PH1111';
UPDATE hoc_phan SET ma_khoi = 'VAT_LY' WHERE ma_hp = 'PH1122';
UPDATE hoc_phan SET ma_khoi = 'VAT_LY' WHERE ma_hp = 'PH3330';
UPDATE hoc_phan SET ma_khoi = 'LAP_TRINH' WHERE ma_hp = 'IT1110';
UPDATE hoc_phan SET ma_khoi = 'LAP_TRINH' WHERE ma_hp = 'ET2031';
UPDATE hoc_phan SET ma_khoi = 'LAP_TRINH' WHERE ma_hp = 'ET2100';
UPDATE hoc_phan SET ma_khoi = 'LAP_TRINH' WHERE ma_hp = 'ET3260';
UPDATE hoc_phan SET ma_khoi = 'LAP_TRINH' WHERE ma_hp = 'ET3161';
UPDATE hoc_phan SET ma_khoi = 'LAP_TRINH' WHERE ma_hp = 'ET4291';
UPDATE hoc_phan SET ma_khoi = 'LAP_TRINH' WHERE ma_hp = 'ET4245';
UPDATE hoc_phan SET ma_khoi = 'MACH_DIEN_TU' WHERE ma_hp = 'ET2040';
UPDATE hoc_phan SET ma_khoi = 'MACH_DIEN_TU' WHERE ma_hp = 'ET2050';
UPDATE hoc_phan SET ma_khoi = 'MACH_DIEN_TU' WHERE ma_hp = 'ET3220';
UPDATE hoc_phan SET ma_khoi = 'MACH_DIEN_TU' WHERE ma_hp = 'ET3230';
UPDATE hoc_phan SET ma_khoi = 'MACH_DIEN_TU' WHERE ma_hp = 'ET3241';
UPDATE hoc_phan SET ma_khoi = 'MACH_DIEN_TU' WHERE ma_hp = 'ET2080';
UPDATE hoc_phan SET ma_khoi = 'MACH_DIEN_TU' WHERE ma_hp = 'ET4033';
UPDATE hoc_phan SET ma_khoi = 'MACH_DIEN_TU' WHERE ma_hp = 'ET4034';
UPDATE hoc_phan SET ma_khoi = 'MACH_DIEN_TU' WHERE ma_hp = 'ET4340';
UPDATE hoc_phan SET ma_khoi = 'MACH_DIEN_TU' WHERE ma_hp = 'ET4358';
UPDATE hoc_phan SET ma_khoi = 'TIN_HIEU' WHERE ma_hp = 'ET2060';
UPDATE hoc_phan SET ma_khoi = 'TIN_HIEU' WHERE ma_hp = 'ET2072';
UPDATE hoc_phan SET ma_khoi = 'TIN_HIEU' WHERE ma_hp = 'ET4020';
UPDATE hoc_phan SET ma_khoi = 'TIN_HIEU' WHERE ma_hp = 'ET3250';
UPDATE hoc_phan SET ma_khoi = 'TIN_HIEU' WHERE ma_hp = 'ET4263';
UPDATE hoc_phan SET ma_khoi = 'TIN_HIEU' WHERE ma_hp = 'ET3312';
UPDATE hoc_phan SET ma_khoi = 'TRUONG_SONG' WHERE ma_hp = 'ET3210';
UPDATE hoc_phan SET ma_khoi = 'TRUONG_SONG' WHERE ma_hp = 'ET3280';
UPDATE hoc_phan SET ma_khoi = 'TRUONG_SONG' WHERE ma_hp = 'ET3180';
UPDATE hoc_phan SET ma_khoi = 'TRUONG_SONG' WHERE ma_hp = 'ET4331';
UPDATE hoc_phan SET ma_khoi = 'MAY_TINH' WHERE ma_hp = 'ET3300';
UPDATE hoc_phan SET ma_khoi = 'MAY_TINH' WHERE ma_hp = 'ET4361';
UPDATE hoc_phan SET ma_khoi = 'MAY_TINH' WHERE ma_hp = 'ET4364';
UPDATE hoc_phan SET ma_khoi = 'MAY_TINH' WHERE ma_hp = 'ET4070';
UPDATE hoc_phan SET ma_khoi = 'MAY_TINH' WHERE ma_hp = 'ET4230';
UPDATE hoc_phan SET ma_khoi = 'CHINH_TRI' WHERE ma_hp = 'SSH1111';
UPDATE hoc_phan SET ma_khoi = 'CHINH_TRI' WHERE ma_hp = 'SSH1121';
UPDATE hoc_phan SET ma_khoi = 'CHINH_TRI' WHERE ma_hp = 'SSH1131';
UPDATE hoc_phan SET ma_khoi = 'CHINH_TRI' WHERE ma_hp = 'SSH1141';
UPDATE hoc_phan SET ma_khoi = 'CHINH_TRI' WHERE ma_hp = 'SSH1151';
UPDATE hoc_phan SET ma_khoi = 'CHINH_TRI' WHERE ma_hp = 'EM1170';
UPDATE hoc_phan SET ma_khoi = 'KY_NANG' WHERE ma_hp = 'ET2000';
UPDATE hoc_phan SET ma_khoi = 'KY_NANG' WHERE ma_hp = 'ET2022';
UPDATE hoc_phan SET ma_khoi = 'KY_NANG' WHERE ma_hp = 'EM1010';
UPDATE hoc_phan SET ma_khoi = 'KY_NANG' WHERE ma_hp = 'EM1180';
UPDATE hoc_phan SET ma_khoi = 'KY_NANG' WHERE ma_hp = 'ED3280';
UPDATE hoc_phan SET ma_khoi = 'KY_NANG' WHERE ma_hp = 'ED3220';
UPDATE hoc_phan SET ma_khoi = 'KY_NANG' WHERE ma_hp = 'ET3262';
UPDATE hoc_phan SET ma_khoi = 'KY_NANG' WHERE ma_hp = 'CH2021';
UPDATE hoc_phan SET ma_khoi = 'KY_NANG' WHERE ma_hp = 'ME3123';
UPDATE hoc_phan SET ma_khoi = 'KY_NANG' WHERE ma_hp = 'ME3124';
UPDATE hoc_phan SET ma_khoi = 'THUC_HANH' WHERE ma_hp = 'ET2021';
UPDATE hoc_phan SET ma_khoi = 'THUC_HANH' WHERE ma_hp = 'ET3290';
UPDATE hoc_phan SET ma_khoi = 'THUC_HANH' WHERE ma_hp = 'ET4010';
UPDATE hoc_phan SET ma_khoi = 'THUC_HANH' WHERE ma_hp = 'ET3270';
UPDATE hoc_phan SET ma_khoi = 'THUC_HANH' WHERE ma_hp = 'ET4900';
UPDATE hoc_phan SET ma_khoi = 'THUC_HANH' WHERE ma_hp = 'ET4920';

COMMIT;

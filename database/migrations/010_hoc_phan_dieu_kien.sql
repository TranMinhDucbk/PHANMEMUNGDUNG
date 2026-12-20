-- Migration 010: học phần điều kiện dạng TICK (người dùng chốt 19/12/2026).
-- Giáo dục quốc phòng, ngoại ngữ, giáo dục thể chất KHÔNG tính CPA → sinh viên chỉ tick "Đã qua", không nhập điểm.
-- Tiếng Anh: thêm ô "Đã có chứng chỉ / được miễn" (tick → coi như xong cả nhóm ngoại ngữ).
-- Chạy (máy):  psql -U postgres -d ktpmud -f database\migrations\010_hoc_phan_dieu_kien.sql
-- Chạy (Neon): psql "%NEON%" -f database\migrations\010_hoc_phan_dieu_kien.sql   (TRƯỚC khi push code)
-- Chạy lại không lỗi. Không đổi dữ liệu có sẵn.

SET client_encoding = 'UTF8';

BEGIN;

-- Môn điều kiện sinh viên đã tick "Đã qua". Xóa sinh viên thì xóa theo.
CREATE TABLE IF NOT EXISTS danh_dau_hoc_phan (
    mssv       VARCHAR(12) NOT NULL REFERENCES sinh_vien(mssv) ON DELETE CASCADE,
    ma_hp      VARCHAR(10) NOT NULL REFERENCES hoc_phan(ma_hp),
    ngay_tick  TIMESTAMP   NOT NULL DEFAULT now(),
    PRIMARY KEY (mssv, ma_hp)
);

ALTER TABLE sinh_vien ADD COLUMN IF NOT EXISTS co_chung_chi_nn BOOLEAN NOT NULL DEFAULT FALSE;

COMMENT ON TABLE danh_dau_hoc_phan IS 'Học phần điều kiện (GDQP, ngoại ngữ, GDTC) sinh viên tick đã qua, không có điểm';
COMMENT ON COLUMN sinh_vien.co_chung_chi_nn IS 'Đã có chứng chỉ ngoại ngữ / được miễn: coi như xong nhóm ngoại ngữ';

COMMIT;

-- Migration 009: lưu THAM SỐ mô hình ML trong database (chặng 6 bước 5, chốt 15/12/2026).
-- Render không giữ file giữa các lần deploy → hệ số hồi quy, tâm cụm K-Means lưu dạng JSON trong mo_hinh_ml.
-- Web dự đoán chỉ cần đọc JSON và nhân hệ số; admin "train lại" trên web ghi đè JSON (bước 6).
-- Chạy (máy):  psql -U postgres -d ktpmud -f database\migrations\009_mo_hinh_tham_so.sql
-- Chạy (Neon): psql "%NEON%" -f database\migrations\009_mo_hinh_tham_so.sql
-- Chạy lại không lỗi. Không đổi dữ liệu có sẵn.

SET client_encoding = 'UTF8';

BEGIN;

ALTER TABLE mo_hinh_ml ADD COLUMN IF NOT EXISTS tham_so JSONB;

COMMENT ON COLUMN mo_hinh_ml.tham_so IS
    'Tham số mô hình dạng JSON: hồi quy = hệ số + tên đặc trưng; K-Means = tâm cụm, silhouette';

COMMIT;

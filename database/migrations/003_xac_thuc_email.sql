-- Migration 003: xác thực email (mã 6 số) cho đăng ký và quên mật khẩu
-- Chạy trên database đã có:  psql -U postgres -d ktpmud -f database\migrations\003_xac_thuc_email.sql
-- (Số 002 bỏ trống: phương án điểm chữ đã hủy.)

SET client_encoding = 'UTF8';

BEGIN;

-- 1. Email của tài khoản. Cho phép NULL: admin và tài khoản cũ (test01) chưa có email.
--    Tài khoản user tạo MỚI bắt buộc có email: kiểm tra ở tầng service.
ALTER TABLE tai_khoan ADD COLUMN IF NOT EXISTS email VARCHAR(254) UNIQUE;

-- 2. Mã xác thực đã gửi. Không REFERENCES tai_khoan: lúc đăng ký, tài khoản chưa tồn tại.
CREATE TABLE IF NOT EXISTS ma_xac_thuc (
    ma_id       INTEGER      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    email       VARCHAR(254) NOT NULL,
    muc_dich    VARCHAR(20)  NOT NULL CHECK (muc_dich IN ('dang_ky', 'quen_mat_khau')),
    ma_hash     VARCHAR(255) NOT NULL,                  -- mã 6 số đã băm, KHÔNG lưu mã gốc
    het_han     TIMESTAMPTZ  NOT NULL,                  -- thường = lúc gửi + 10 phút
    so_lan_sai  SMALLINT     NOT NULL DEFAULT 0 CHECK (so_lan_sai >= 0),
    da_dung     BOOLEAN      NOT NULL DEFAULT FALSE,    -- dùng xong thì không dùng lại được
    ngay_tao    TIMESTAMPTZ  NOT NULL DEFAULT now()
);

-- Tra "mã mới nhất của email này cho mục đích này" nhanh
CREATE INDEX IF NOT EXISTS idx_ma_xac_thuc_tra_cuu
    ON ma_xac_thuc (email, muc_dich, ngay_tao DESC);

COMMIT;

-- Migration 004: đánh giá / bình luận công khai về ứng dụng
-- Chạy trên database đã có:  psql -U postgres -d ktpmud -f database\migrations\004_nhan_xet.sql

SET client_encoding = 'UTF8';

BEGIN;

CREATE TABLE IF NOT EXISTS nhan_xet (
    ma_nhan_xet       INTEGER       GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    -- UNIQUE: mỗi tài khoản chỉ có 1 đánh giá (viết lại = sửa đánh giá cũ)
    ma_tai_khoan      INTEGER       NOT NULL UNIQUE REFERENCES tai_khoan(ma_tai_khoan) ON DELETE CASCADE,
    so_sao            SMALLINT      NOT NULL CHECK (so_sao BETWEEN 1 AND 5),
    noi_dung          VARCHAR(1000) NOT NULL CHECK (length(btrim(noi_dung)) > 0),
    ngay_tao          TIMESTAMPTZ   NOT NULL DEFAULT now(),
    ngay_sua          TIMESTAMPTZ,                       -- NULL = chưa sửa lần nào
    -- Admin ẩn bình luận xấu thay vì xóa (còn tra lại được)
    dang_hien         BOOLEAN       NOT NULL DEFAULT TRUE,
    -- Trả lời công khai của admin
    phan_hoi_admin    VARCHAR(1000),
    ma_admin_phan_hoi INTEGER       REFERENCES tai_khoan(ma_tai_khoan) ON DELETE SET NULL,
    ngay_phan_hoi     TIMESTAMPTZ,
    -- Có phản hồi thì phải có ngày phản hồi, và ngược lại
    CHECK ((phan_hoi_admin IS NULL) = (ngay_phan_hoi IS NULL))
);

-- Trang bình luận: lấy các bình luận đang hiện, mới nhất trước
CREATE INDEX IF NOT EXISTS idx_nhan_xet_hien_moi ON nhan_xet (dang_hien, ngay_tao DESC);

COMMIT;

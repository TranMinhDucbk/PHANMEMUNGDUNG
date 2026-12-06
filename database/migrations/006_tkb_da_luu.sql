-- Migration 006: lưu thời khóa biểu sinh viên đã chọn (mỗi sinh viên mỗi kỳ 1 TKB, lưu đè được).
-- File TKB của trường KHÔNG được lưu, nên phải lưu kèm lịch học của lớp đã chọn để vẽ lại bảng tuần.
-- Chuẩn 3NF: tkb_lop (lớp đã chọn) — tkb_buoi (mỗi buổi học của lớp đó một dòng).
-- Chạy:  psql -U postgres -d ktpmud -f database\migrations\006_tkb_da_luu.sql

SET client_encoding = 'UTF8';

BEGIN;

CREATE TABLE IF NOT EXISTS tkb_lop (
    ma_tkb_lop  INTEGER      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    mssv        VARCHAR(12)  NOT NULL REFERENCES sinh_vien(mssv) ON DELETE CASCADE,
    ma_hoc_ky   VARCHAR(5)   NOT NULL REFERENCES hoc_ky(ma_hoc_ky),
    ma_hp       VARCHAR(10)  NOT NULL REFERENCES hoc_phan(ma_hp),
    ma_lop      VARCHAR(20)  NOT NULL,              -- mã lớp của trường, ví dụ 169170
    loai        VARCHAR(20)  NOT NULL DEFAULT '',   -- LT, BT, LT+BT, TN, TT...
    ngay_luu    TIMESTAMPTZ  NOT NULL DEFAULT now(),
    UNIQUE (mssv, ma_hoc_ky, ma_lop)                -- một lớp không lưu 2 lần trong cùng kỳ
);
CREATE INDEX IF NOT EXISTS idx_tkb_lop_sv_ky ON tkb_lop (mssv, ma_hoc_ky);

CREATE TABLE IF NOT EXISTS tkb_buoi (
    ma_tkb_buoi   INTEGER      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    -- Xóa lớp đã lưu thì xóa luôn các buổi của nó
    ma_tkb_lop    INTEGER      NOT NULL REFERENCES tkb_lop(ma_tkb_lop) ON DELETE CASCADE,
    thu           SMALLINT     NOT NULL CHECK (thu BETWEEN 2 AND 8),     -- 8 = Chủ nhật
    gio_bat_dau   TIME         NOT NULL,
    gio_ket_thuc  TIME         NOT NULL,
    tuan          VARCHAR(200) NOT NULL DEFAULT '', -- "25-32,34-42" như file trường; '' = cả kỳ
    phong         VARCHAR(50)  NOT NULL DEFAULT '',
    CHECK (gio_bat_dau < gio_ket_thuc)
);
CREATE INDEX IF NOT EXISTS idx_tkb_buoi_lop ON tkb_buoi (ma_tkb_lop);

COMMIT;

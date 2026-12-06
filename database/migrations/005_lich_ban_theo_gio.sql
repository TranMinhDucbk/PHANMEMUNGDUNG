-- Migration 005: lịch bận của sinh viên tính theo GIỜ (khớp file TKB của trường: "0645-0910")
-- Bảng cũ tính theo tiết 1–15, mà file TKB ghi lẫn tiết và giờ ở cột BĐ/KT → đổi sang giờ.
-- Chạy trên database đã có:  psql -U postgres -d ktpmud -f database\migrations\005_lich_ban_theo_gio.sql
--
-- Không xóa dữ liệu: bảng cũ còn dòng nào thì ĐỔI TÊN thành lich_ban_cu (giữ lại),
-- bảng cũ rỗng thì bỏ đi. Sau đó tạo bảng lich_ban mới.

SET client_encoding = 'UTF8';

BEGIN;

DO $$
BEGIN
    -- Chỉ xử lý khi lich_ban còn là bảng kiểu cũ (có cột tiet_bat_dau); chạy lại migration thì bỏ qua
    IF EXISTS (SELECT 1 FROM information_schema.columns
               WHERE table_name = 'lich_ban' AND column_name = 'tiet_bat_dau') THEN
        IF EXISTS (SELECT 1 FROM lich_ban) THEN
            ALTER TABLE lich_ban RENAME TO lich_ban_cu;
            RAISE NOTICE 'lich_ban cũ có dữ liệu: đã đổi tên thành lich_ban_cu';
        ELSE
            DROP TABLE lich_ban;
            RAISE NOTICE 'lich_ban cũ rỗng: đã bỏ';
        END IF;
    END IF;
END $$;

CREATE TABLE IF NOT EXISTS lich_ban (
    ma_lich_ban   INTEGER      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    -- Xóa sinh viên thì xóa luôn lịch bận
    mssv          VARCHAR(12)  NOT NULL REFERENCES sinh_vien(mssv) ON DELETE CASCADE,
    thu           SMALLINT     NOT NULL CHECK (thu BETWEEN 2 AND 8),      -- 8 = Chủ nhật
    gio_bat_dau   TIME         NOT NULL,
    gio_ket_thuc  TIME         NOT NULL,
    ghi_chu       VARCHAR(100),                                           -- ví dụ "đi làm thêm"
    ngay_tao      TIMESTAMPTZ  NOT NULL DEFAULT now(),
    CHECK (gio_bat_dau < gio_ket_thuc)
);

-- Xếp TKB: lấy mọi giờ bận của một sinh viên
CREATE INDEX IF NOT EXISTS idx_lich_ban_mssv ON lich_ban (mssv, thu);

COMMIT;

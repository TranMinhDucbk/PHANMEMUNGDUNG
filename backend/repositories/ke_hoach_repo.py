"""Repository kế hoạch học tập: bảng ke_hoach, ke_hoach_hoc_phan, mô đun, lựa chọn của sinh viên.
Chỉ chạy SQL, không commit (commit do get_connection lo khi khối with kết thúc không lỗi)."""


def lay_mo_dun(conn, mssv):
    """Các mô đun chuyên sâu của CTĐT sinh viên: [{ma_mo_dun, ten_mo_dun, mon: [ma_hp...]}]."""
    rows = conn.execute(
        """
        SELECT md.ma_mo_dun, md.ten_mo_dun, mh.ma_hp
        FROM sinh_vien sv
        JOIN mo_dun md          ON md.ma_ctdt = sv.ma_ctdt
        JOIN mo_dun_hoc_phan mh ON mh.ma_ctdt = md.ma_ctdt AND mh.ma_mo_dun = md.ma_mo_dun
        WHERE sv.mssv = %s
        ORDER BY md.ma_mo_dun, mh.ma_hp
        """,
        (mssv,),
    ).fetchall()
    ket = {}
    for ma, ten, hp in rows:
        ket.setdefault(ma, {"ma_mo_dun": ma, "ten_mo_dun": ten, "mon": []})["mon"].append(hp)
    return list(ket.values())


def lay_thong_tin(conn, mssv):
    """Khóa và mô đun đã chọn (cột sinh_vien.ma_mo_dun)."""
    r = conn.execute("SELECT khoa, ma_mo_dun FROM sinh_vien WHERE mssv = %s", (mssv,)).fetchone()
    return {"khoa": r[0], "ma_mo_dun": r[1]}


def dat_mo_dun(conn, mssv, ma_mo_dun):
    conn.execute("UPDATE sinh_vien SET ma_mo_dun = %s WHERE mssv = %s", (ma_mo_dun, mssv))


def them_hoc_ky_neu_chua_co(conn, ma_hoc_ky):
    """Bảng hoc_ky là lịch học kỳ; kế hoạch có thể kéo tới kỳ chưa có → thêm vào (không trùng)."""
    conn.execute(
        "INSERT INTO hoc_ky (ma_hoc_ky, nam_bat_dau, ky) VALUES (%s, %s, %s) ON CONFLICT DO NOTHING",
        (ma_hoc_ky, int(ma_hoc_ky[:4]), int(ma_hoc_ky[4])),
    )


def dem_ke_hoach(conn, mssv):
    return conn.execute("SELECT count(*) FROM ke_hoach WHERE mssv = %s", (mssv,)).fetchone()[0]


def tao_ke_hoach(conn, mssv, kich_ban):
    """Thêm một kế hoạch, trả mã vừa tạo (RETURNING)."""
    return conn.execute(
        "INSERT INTO ke_hoach (mssv, kich_ban) VALUES (%s, %s) RETURNING ma_ke_hoach",
        (mssv, kich_ban),
    ).fetchone()[0]


def them_mon(conn, ma_ke_hoach, ma_hoc_ky, ma_hp):
    conn.execute(
        "INSERT INTO ke_hoach_hoc_phan (ma_ke_hoach, ma_hoc_ky, ma_hp) VALUES (%s, %s, %s)",
        (ma_ke_hoach, ma_hoc_ky, ma_hp),
    )


def lay_danh_sach(conn, mssv):
    """Các kế hoạch đã lưu, mới nhất trước, kèm số môn, tổng TC, kỳ cuối."""
    rows = conn.execute(
        """
        SELECT k.ma_ke_hoach, k.kich_ban, k.da_chot, k.ngay_tao,
               count(kh.ma_hp), coalesce(sum(h.so_tc), 0), max(kh.ma_hoc_ky)
        FROM ke_hoach k
        LEFT JOIN ke_hoach_hoc_phan kh ON kh.ma_ke_hoach = k.ma_ke_hoach
        LEFT JOIN hoc_phan h           ON h.ma_hp = kh.ma_hp
        WHERE k.mssv = %s
        GROUP BY k.ma_ke_hoach
        ORDER BY k.ngay_tao DESC, k.ma_ke_hoach DESC
        """,
        (mssv,),
    ).fetchall()
    return [{"ma_ke_hoach": r[0], "kich_ban": r[1], "da_chot": r[2], "ngay_tao": r[3],
             "so_mon": r[4], "tong_tc": int(r[5]), "ky_cuoi": r[6]} for r in rows]


def lay_ke_hoach(conn, ma_ke_hoach, mssv):
    """Một kế hoạch CỦA sinh viên này (lọc cả mssv: không xem được kế hoạch người khác). None nếu không có."""
    r = conn.execute(
        "SELECT ma_ke_hoach, kich_ban, da_chot, ngay_tao FROM ke_hoach WHERE ma_ke_hoach = %s AND mssv = %s",
        (ma_ke_hoach, mssv),
    ).fetchone()
    if r is None:
        return None
    mon = conn.execute(
        """
        SELECT kh.ma_hoc_ky, kh.ma_hp, h.ten_hp, h.so_tc
        FROM ke_hoach_hoc_phan kh JOIN hoc_phan h ON h.ma_hp = kh.ma_hp
        WHERE kh.ma_ke_hoach = %s
        ORDER BY kh.ma_hoc_ky, kh.ma_hp
        """,
        (ma_ke_hoach,),
    ).fetchall()
    return {"ma_ke_hoach": r[0], "kich_ban": r[1], "da_chot": r[2], "ngay_tao": r[3],
            "mon": [{"ma_hoc_ky": m[0], "ma_hp": m[1], "ten_hp": m[2], "so_tc": m[3]} for m in mon]}


def chot(conn, ma_ke_hoach, mssv):
    """Chốt một kế hoạch: kế hoạch này da_chot = TRUE, các kế hoạch khác của sinh viên = FALSE."""
    conn.execute("UPDATE ke_hoach SET da_chot = (ma_ke_hoach = %s) WHERE mssv = %s", (ma_ke_hoach, mssv))


def xoa(conn, ma_ke_hoach, mssv):
    """Xóa (ke_hoach_hoc_phan tự xóa theo nhờ ON DELETE CASCADE). Trả số dòng đã xóa."""
    return conn.execute("DELETE FROM ke_hoach WHERE ma_ke_hoach = %s AND mssv = %s",
                        (ma_ke_hoach, mssv)).rowcount


def lay_mon_cua_ky(conn, mssv, ma_hoc_ky):
    """Các môn của MỘT kỳ trong kế hoạch đang chốt (chưa chốt cái nào thì kế hoạch mới nhất).
    Dùng để điền sẵn danh sách môn khi xếp thời khóa biểu."""
    rows = conn.execute(
        """
        SELECT kh.ma_hp
        FROM ke_hoach_hoc_phan kh
        WHERE kh.ma_hoc_ky = %s
          AND kh.ma_ke_hoach = (SELECT ma_ke_hoach FROM ke_hoach WHERE mssv = %s
                                ORDER BY da_chot DESC, ngay_tao DESC, ma_ke_hoach DESC LIMIT 1)
        ORDER BY kh.ma_hp
        """,
        (ma_hoc_ky, mssv),
    ).fetchall()
    return [r[0] for r in rows]

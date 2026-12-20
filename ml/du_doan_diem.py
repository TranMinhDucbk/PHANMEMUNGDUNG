"""Hồi quy DỰ ĐOÁN ĐIỂM một môn (hệ 10, lần học đầu) — chặng 6 bước 4.

Bài toán: biết điểm các môn sinh viên đã học TRƯỚC kỳ học môn m, đoán điểm lần đầu của môn m.
Mỗi mẫu = (sinh viên, môn) có ít nhất một điểm ở kỳ trước. Dữ liệu hiện là GIẢ LẬP (600 sinh viên).

Đặc trưng TỔNG QUÁT (đã chốt: không dùng "điểm MI1111", để thêm CTĐT chỉ cần train lại):
    diem_tb_truoc      điểm TB hệ 10 các môn đã học trước (lấy điểm cao nhất mỗi môn)
    diem_tb_khoi       điểm TB các môn CÙNG KHỐI đã học trước (chưa có → bằng diem_tb_truoc)
    co_khoi            1 nếu đã học môn cùng khối, 0 nếu chưa
    diem_mon_truoc     điểm TB các môn học trước / tiên quyết của m (chưa có → diem_tb_truoc)
    co_mon_truoc       1 / 0
    muc_do_kho         mức K-Means 1–5 của m (bước 3)
    so_tc              số tín chỉ của m
    so_mon_da_hoc      số môn đã có điểm (càng nhiều, ước lượng năng lực càng chắc)

Mô hình so sánh (chia train/test THEO SINH VIÊN 80/20 → test là sinh viên "mới", không lộ đáp án):
    Mốc (baseline)     đoán = diem_tb_khoi (không học gì)
    Linear Regression  hồi quy tuyến tính
    Random Forest      200 cây, sâu tối đa 10
Đo bằng MAE (sai số tuyệt đối trung bình, điểm hệ 10) và RMSE. Chọn mô hình MAE nhỏ nhất; nếu Random Forest chỉ
hơn Linear Regression dưới CHENH_DANG_KE (0,02 điểm) thì chọn Linear (đơn giản, giải thích được bằng hệ số, file
nhỏ vài KB thay vì ~15 MB). Train lại trên toàn bộ dữ liệu.

Lưu mô hình TRONG DATABASE (đã chốt 15/12, migration 009): mo_hinh_ml.tham_so (JSON) = hệ số Linear Regression.
Render không giữ file giữa các lần deploy; web dự đoán chỉ cần nhân hệ số (du_doan_tu_tham_so), không cần
scikit-learn. Random Forest không lưu được dạng hệ số → nếu luật chọn ra Random Forest vẫn lưu Linear Regression
và in cảnh báo (với dữ liệu hiện tại luật chọn Linear).

Chạy:  python -m ml.du_doan_diem --thu   (so sánh, không lưu)
       python -m ml.du_doan_diem         (so sánh + lưu mô hình tốt nhất)
"""
import argparse
import json

import numpy as np

MA_MO_HINH = "du_doan_diem_v1"
DAC_TRUNG = ["diem_tb_truoc", "diem_tb_khoi", "co_khoi", "diem_mon_truoc", "co_mon_truoc", "muc_do_kho",
             "so_tc", "so_mon_da_hoc"]
HAT_GIONG = 42
CHENH_DANG_KE = 0.02


def dac_trung_mot(da_hoc, ma_hp, mon, mon_truoc, muc_do):
    """Đặc trưng để đoán điểm môn ma_hp. da_hoc: {ma_hp: điểm cao nhất trước kỳ đó}.
    mon: {ma_hp: {"khoi", "so_tc"}}; mon_truoc: {ma_hp: [môn học trước]}; muc_do: {ma_hp: 1..5}.
    Dùng chung cho lúc train và lúc dự đoán cho người dùng thật (bước 6)."""
    tb = float(np.mean(list(da_hoc.values())))
    khoi = mon[ma_hp]["khoi"]
    cung_khoi = [d for m, d in da_hoc.items() if m in mon and mon[m]["khoi"] == khoi]
    truoc = [da_hoc[m] for m in mon_truoc.get(ma_hp, []) if m in da_hoc]
    return {"diem_tb_truoc": tb,
            "diem_tb_khoi": float(np.mean(cung_khoi)) if cung_khoi else tb, "co_khoi": int(bool(cung_khoi)),
            "diem_mon_truoc": float(np.mean(truoc)) if truoc else tb, "co_mon_truoc": int(bool(truoc)),
            "muc_do_kho": muc_do.get(ma_hp, 3), "so_tc": mon[ma_hp]["so_tc"], "so_mon_da_hoc": len(da_hoc)}


def tao_mau(lan_hoc, mon, mon_truoc, muc_do):
    """Mọi lần học → (X, y, nhóm = mssv). Chỉ lấy lần học ĐẦU của môn tính CPA, có ít nhất 1 điểm trước đó."""
    theo_sv = {}
    for x in lan_hoc:
        if x["diem"] is not None and x["ma_hp"] in mon:
            theo_sv.setdefault(x["mssv"], []).append(x)
    X, y, nhom = [], [], []
    for mssv, ds in theo_sv.items():
        ds.sort(key=lambda x: x["ma_hoc_ky"])
        da_hoc, da_gap = {}, set()
        i = 0
        while i < len(ds):
            ky = ds[i]["ma_hoc_ky"]
            cung_ky = [x for x in ds[i:] if x["ma_hoc_ky"] == ky]
            for x in cung_ky:                         # đặc trưng chỉ dùng điểm các kỳ TRƯỚC kỳ này
                if x["ma_hp"] not in da_gap and da_hoc:
                    X.append(dac_trung_mot(da_hoc, x["ma_hp"], mon, mon_truoc, muc_do))
                    y.append(float(x["diem"]))
                    nhom.append(mssv)
            for x in cung_ky:
                da_gap.add(x["ma_hp"])
                da_hoc[x["ma_hp"]] = max(da_hoc.get(x["ma_hp"], 0.0), float(x["diem"]))
            i += len(cung_ky)
    return np.array([[r[c] for c in DAC_TRUNG] for r in X], dtype=float), np.array(y), np.array(nhom)


def _do(y, du):
    du = np.clip(du, 0, 10)
    return {"mae": round(float(np.mean(np.abs(y - du))), 3), "rmse": round(float(np.sqrt(np.mean((y - du) ** 2))), 3)}


def cac_mo_hinh():
    from sklearn.ensemble import RandomForestRegressor
    from sklearn.linear_model import LinearRegression
    return {"Linear Regression": LinearRegression(),
            "Random Forest": RandomForestRegressor(n_estimators=200, max_depth=10, min_samples_leaf=5,
                                                   n_jobs=-1, random_state=HAT_GIONG)}


def so_sanh(X, y, nhom):
    """Chia theo sinh viên 80/20, train từng mô hình, đo trên phần test. Trả {tên: chỉ số}."""
    from sklearn.model_selection import GroupShuffleSplit
    tr, te = next(GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=HAT_GIONG).split(X, y, nhom))
    kq = {"Mốc (điểm TB cùng khối)": _do(y[te], X[te, DAC_TRUNG.index("diem_tb_khoi")])}
    for ten, mh in cac_mo_hinh().items():
        mh.fit(X[tr], y[tr])
        kq[ten] = _do(y[te], mh.predict(X[te]))
        if ten == "Linear Regression":
            kq[ten].update(tach_sai_so(y[te] - np.clip(mh.predict(X[te]), 0, 10), nhom[te]))
    kq["_so_mau"] = {"train": int(len(tr)), "test": int(len(te)),
                     "so_sv_test": int(len(set(nhom[te])))}
    return kq


def tach_sai_so(sai, nhom):
    """Tách sai số dự đoán trên tập test thành 2 phần (chặng 6 bước 6c, để tính xác suất đạt CPA):
        sai(sv, môn) = lệch_sv (mô hình đánh giá cả người đó cao / thấp hơn thật, CHUNG mọi môn)
                     + lệch_môn (riêng từng môn, độc lập)
    do_lech_sv  = độ lệch chuẩn của sai số TB mỗi sinh viên, trừ phần nhiễu do lấy trung bình ít môn
    do_lech_mon = độ lệch chuẩn của sai số sau khi trừ TB của sinh viên đó.
    Nếu coi mọi môn độc lập (bỏ lệch_sv) thì 30+ môn bù trừ nhau → xác suất gần 0 hoặc 1, quá tự tin."""
    tb, trong, n = [], [], []
    for g in np.unique(nhom):
        r = sai[nhom == g]
        tb.append(r.mean())
        trong.append(r - r.mean())
        n.append(len(r))
    trong = np.concatenate(trong)
    do_lech_mon = float(np.std(trong, ddof=1))
    var_sv = float(np.var(tb, ddof=1)) - do_lech_mon ** 2 * float(np.mean(1 / np.array(n)))
    return {"do_lech_sv": round(max(var_sv, 0.0) ** 0.5, 3), "do_lech_mon": round(do_lech_mon, 3)}


def chon_mo_hinh(kq):
    """MAE nhỏ nhất; Random Forest phải hơn Linear Regression ít nhất CHENH_DANG_KE mới đáng dùng."""
    lr, rf = kq["Linear Regression"]["mae"], kq["Random Forest"]["mae"]
    return "Random Forest" if rf < lr - CHENH_DANG_KE else "Linear Regression"


def he_so(mo_hinh):
    """Hệ số của Linear Regression theo tên đặc trưng (để giải thích trong báo cáo)."""
    return {"chan": round(float(mo_hinh.intercept_), 3),
            **{c: round(float(v), 3) for c, v in zip(DAC_TRUNG, mo_hinh.coef_)}}


def du_doan(mo_hinh, dac_trung_list):
    """[dict đặc trưng] → [điểm dự đoán 0–10, làm tròn 1 chữ số]."""
    X = np.array([[r[c] for c in DAC_TRUNG] for r in dac_trung_list], dtype=float)
    return [round(float(v), 1) for v in np.clip(mo_hinh.predict(X), 0, 10)]


# ======================= PHẦN DATABASE =======================

def doc_du_lieu(conn, ma_ctdt=None):
    """Lần học, thông tin môn (khối, TC), môn học trước, mức độ khó K-Means.
    ma_ctdt = None (mặc định, sửa 19/12): môn tính CPA của MỌI CTĐT (ET1 + ET1-K70…) để Train lại trên web học cả
    điểm thật các môn riêng của K70. Điều kiện học trước gộp mọi CTĐT, bỏ trùng."""
    from ml.do_kho import MA_MO_HINH as MA_DO_KHO
    loc = "" if ma_ctdt is None else " AND c.ma_ctdt = %(ma)s"
    lan_hoc = [{"mssv": r[0], "ma_hp": r[1], "ma_hoc_ky": r[2], "diem": r[3]} for r in conn.execute(
        "SELECT mssv, ma_hp, ma_hoc_ky, diem_he_10 FROM ket_qua WHERE diem_he_10 IS NOT NULL").fetchall()]
    mon = {r[0]: {"khoi": r[1] or "KHAC", "so_tc": r[2]} for r in conn.execute(
        """SELECT DISTINCT c.ma_hp, h.ma_khoi, h.so_tc FROM ctdt_hoc_phan c JOIN hoc_phan h ON h.ma_hp = c.ma_hp
           JOIN nhom_hoc_phan n ON n.ma_ctdt = c.ma_ctdt AND n.ma_nhom = c.ma_nhom
           WHERE n.tinh_cpa""" + loc, {"ma": ma_ctdt}).fetchall()}
    mon_truoc = {}
    for r in conn.execute("SELECT DISTINCT ma_hp, ma_hp_truoc FROM tien_quyet c WHERE loai <> 'song_hanh'" + loc,
                          {"ma": ma_ctdt}).fetchall():
        mon_truoc.setdefault(r[0], []).append(r[1])
    muc_do = {r[0]: r[1] for r in conn.execute(
        "SELECT ma_hp, muc_do FROM do_kho_hoc_phan WHERE ma_mo_hinh = %s", (MA_DO_KHO,)).fetchall()}
    return lan_hoc, mon, mon_truoc, muc_do


def tham_so_tu_mo_hinh(mo_hinh, chi_so):
    """Linear Regression đã train → JSON lưu database (giữ đủ chữ số; chỉ làm tròn khi in)."""
    return {"loai": "linear_regression", "dac_trung": DAC_TRUNG, "chan": float(mo_hinh.intercept_),
            **{c: float(v) for c, v in zip(DAC_TRUNG, mo_hinh.coef_)}, "chi_so": chi_so}


def du_doan_tu_tham_so(tham_so, dac_trung_list):
    """Dự đoán chỉ bằng hệ số trong JSON (web dùng hàm này, không cần scikit-learn)."""
    kq = []
    for r in dac_trung_list:
        v = tham_so["chan"] + sum(tham_so[c] * float(r[c]) for c in tham_so["dac_trung"])
        kq.append(round(min(10.0, max(0.0, v)), 1))
    return kq


def luu(conn, chi_so, tham_so):
    conn.execute(
        """INSERT INTO mo_hinh_ml (ma_mo_hinh, loai, thuat_toan, chi_so_danh_gia, tham_so)
           VALUES (%s, 'du_doan_diem', 'Linear Regression', %s, %s)
           ON CONFLICT (ma_mo_hinh) DO UPDATE SET thuat_toan = EXCLUDED.thuat_toan, ngay_huan_luyen = now(),
               chi_so_danh_gia = EXCLUDED.chi_so_danh_gia, tham_so = EXCLUDED.tham_so""",
        (MA_MO_HINH, f"MAE={chi_so['mae']}; RMSE={chi_so['rmse']} (test theo sinh vien, du lieu gia lap)",
         json.dumps(tham_so)))


def tai_tham_so(conn):
    """Tham số mô hình đã lưu, hoặc None nếu chưa train."""
    r = conn.execute("SELECT tham_so FROM mo_hinh_ml WHERE ma_mo_hinh = %s", (MA_MO_HINH,)).fetchone()
    return r[0] if r and r[0] else None


def chay(conn, in_ra=print):
    """Toàn bộ bước 4 trên một kết nối (pipeline gọi hàm này). Trả (tên chọn, chỉ số, tham số)."""
    lan_hoc, mon, mon_truoc, muc_do = doc_du_lieu(conn)
    if not muc_do:
        raise SystemExit("Chưa có mức độ khó: chạy python -m ml.do_kho trước")
    X, y, nhom = tao_mau(lan_hoc, mon, mon_truoc, muc_do)
    kq = so_sanh(X, y, nhom)
    sm = kq.pop("_so_mau")
    in_ra(f"[DỮ LIỆU GIẢ LẬP] {len(y)} mẫu; train {sm['train']}, test {sm['test']} ({sm['so_sv_test']} sinh viên mới)")
    in_ra(f"{'Mô hình':<28}{'MAE':>7}{'RMSE':>7}")
    for ten, v in kq.items():
        in_ra(f"{ten:<28}{v['mae']:>7.3f}{v['rmse']:>7.3f}")
    lr = kq["Linear Regression"]
    in_ra(f"Sai số Linear Regression: lệch chung mỗi sinh viên {lr['do_lech_sv']:.3f}, riêng mỗi môn {lr['do_lech_mon']:.3f}")
    ten = chon_mo_hinh(kq)
    in_ra(f"Chọn: {ten}")
    if ten != "Linear Regression":
        in_ra("Cảnh báo: Random Forest không lưu được dạng hệ số → vẫn lưu Linear Regression")
    mh = cac_mo_hinh()["Linear Regression"].fit(X, y)     # train lại trên toàn bộ dữ liệu
    ts = tham_so_tu_mo_hinh(mh, kq["Linear Regression"])
    in_ra("Hệ số: " + ", ".join(f"{c} {ts[c]:.3f}" for c in ["chan"] + DAC_TRUNG))
    return ten, kq, ts


def main():
    p = argparse.ArgumentParser(description="Hồi quy dự đoán điểm môn học")
    p.add_argument("--thu", action="store_true", help="chỉ so sánh mô hình, không lưu")
    a = p.parse_args()
    from backend.core.database import get_connection
    with get_connection() as conn:
        _, kq, ts = chay(conn)
        if a.thu:
            print("(Chạy thử: không lưu)")
            return
        luu(conn, kq["Linear Regression"], ts)
    print(f"Đã lưu mô hình {MA_MO_HINH} (hệ số trong bảng mo_hinh_ml)")


if __name__ == "__main__":
    main()

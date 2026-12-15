"""Test hồi quy dự đoán điểm (ml/du_doan_diem.py), KHÔNG cần database.
Chạy: python -m pytest tests/test_du_doan_diem.py -v"""
import numpy as np

from ml.du_doan_diem import DAC_TRUNG, dac_trung_mot, du_doan, so_sanh, tao_mau

MON = {"T1": {"khoi": "TOAN", "so_tc": 4}, "T2": {"khoi": "TOAN", "so_tc": 3},
       "L1": {"khoi": "LAP_TRINH", "so_tc": 2}, "M1": {"khoi": "MACH", "so_tc": 3}}
TRUOC = {"T2": ["T1"]}
MUC = {"T1": 2, "T2": 4, "L1": 1, "M1": 5}


def test_dac_trung_mot():
    d = dac_trung_mot({"T1": 8.0, "L1": 6.0}, "T2", MON, TRUOC, MUC)
    assert d == {"diem_tb_truoc": 7.0, "diem_tb_khoi": 8.0, "co_khoi": 1, "diem_mon_truoc": 8.0,
                 "co_mon_truoc": 1, "muc_do_kho": 4, "so_tc": 3, "so_mon_da_hoc": 2}
    d = dac_trung_mot({"L1": 6.0}, "M1", MON, TRUOC, {})
    assert d["co_khoi"] == 0 and d["diem_tb_khoi"] == 6.0 and d["co_mon_truoc"] == 0 and d["muc_do_kho"] == 3


def test_tao_mau_chi_dung_diem_ky_truoc():
    lh = [{"mssv": "S", "ma_hp": "T1", "ma_hoc_ky": "20241", "diem": 3.0},
          {"mssv": "S", "ma_hp": "L1", "ma_hoc_ky": "20241", "diem": 9.0},
          {"mssv": "S", "ma_hp": "T1", "ma_hoc_ky": "20242", "diem": 8.0},   # học lại: không phải mẫu
          {"mssv": "S", "ma_hp": "T2", "ma_hoc_ky": "20242", "diem": 7.0},
          {"mssv": "S", "ma_hp": "M1", "ma_hoc_ky": "20251", "diem": 6.0},
          {"mssv": "S", "ma_hp": "XX", "ma_hoc_ky": "20251", "diem": 5.0}]   # ngoài CTĐT: bỏ
    X, y, nhom = tao_mau(lh, MON, TRUOC, MUC)
    assert list(y) == [7.0, 6.0] and list(nhom) == ["S", "S"]   # kỳ đầu không có lịch sử → không thành mẫu
    t2 = dict(zip(DAC_TRUNG, X[0]))
    assert t2["diem_mon_truoc"] == 3.0                          # T2 ở 20242: chỉ biết T1 = 3,0 (lần học lại cùng kỳ chưa tính)
    m1 = dict(zip(DAC_TRUNG, X[1]))
    assert m1["diem_tb_truoc"] == 8.0                           # 20251: T1 cao nhất 8,0; L1 9,0; T2 7,0 → TB 8,0
    assert m1["so_mon_da_hoc"] == 3


def test_so_sanh_va_du_doan():
    """Điểm tạo theo đúng công thức tuyến tính của đặc trưng → hai mô hình đều tốt hơn mốc."""
    rng = np.random.default_rng(0)
    n = 1500
    X = np.column_stack([rng.uniform(5, 9, n), rng.uniform(5, 9, n), rng.integers(0, 2, n), rng.uniform(5, 9, n),
                         rng.integers(0, 2, n), rng.integers(1, 6, n), rng.integers(2, 5, n), rng.integers(1, 30, n)])
    y = np.clip(0.5 * X[:, 0] + 0.4 * X[:, 3] - 0.3 * (X[:, 5] - 3) + 0.8 + rng.normal(0, 0.2, n), 0, 10)
    nhom = np.array([f"S{i // 10}" for i in range(n)])
    kq = so_sanh(X, y, nhom)
    assert kq["Linear Regression"]["mae"] < 0.25 < kq["Mốc (điểm TB cùng khối)"]["mae"]
    assert kq["Random Forest"]["mae"] < kq["Mốc (điểm TB cùng khối)"]["mae"]
    assert kq["_so_mau"]["so_sv_test"] == 30                    # chia theo sinh viên: 20% của 150

    from sklearn.linear_model import LinearRegression
    mh = LinearRegression().fit(X, y)
    d = du_doan(mh, [dict(zip(DAC_TRUNG, X[0])), dict(zip(DAC_TRUNG, [10, 10, 1, 10, 1, 1, 3, 30]))])
    assert abs(d[0] - y[0]) < 1 and 0 <= d[1] <= 10


def test_chon_mo_hinh_don_gian_khi_chenh_it():
    from ml.du_doan_diem import chon_mo_hinh
    assert chon_mo_hinh({"Linear Regression": {"mae": 0.66}, "Random Forest": {"mae": 0.65}}) == "Linear Regression"
    assert chon_mo_hinh({"Linear Regression": {"mae": 0.70}, "Random Forest": {"mae": 0.60}}) == "Random Forest"


def test_du_doan_tu_tham_so_giong_scikit_learn():
    """Web dự đoán bằng hệ số JSON (không cần scikit-learn) phải ra đúng như mô hình gốc."""
    import json
    from sklearn.linear_model import LinearRegression
    from ml.du_doan_diem import du_doan_tu_tham_so, tham_so_tu_mo_hinh
    rng = np.random.default_rng(3)
    X = rng.uniform(1, 9, (200, len(DAC_TRUNG)))
    y = X @ rng.uniform(-0.5, 0.5, len(DAC_TRUNG)) + 5
    mh = LinearRegression().fit(X, y)
    ts = json.loads(json.dumps(tham_so_tu_mo_hinh(mh, {"mae": 0.1, "rmse": 0.2})))   # qua JSON như database
    hang = [dict(zip(DAC_TRUNG, x)) for x in X[:20]]
    assert du_doan_tu_tham_so(ts, hang) == du_doan(mh, hang)

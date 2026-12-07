"""Test phần chuẩn bị deploy (chặng 7): kết nối bằng DATABASE_URL, trình duyệt không dùng file giao diện cũ.
Chạy: python -m pytest tests/test_trien_khai.py -v"""
from fastapi.testclient import TestClient

from backend.core import config, database
from backend.main import app

client = TestClient(app)


def test_co_database_url_thi_dung_chuoi_ket_noi(monkeypatch):
    goi = {}
    monkeypatch.setattr(config, "DATABASE_URL", "postgresql://u:p@may-chu/ktpmud?sslmode=require")
    monkeypatch.setattr(database.psycopg, "connect", lambda *a, **k: goi.update(a=a, k=k))
    database.get_connection()
    assert goi == {"a": ("postgresql://u:p@may-chu/ktpmud?sslmode=require",), "k": {}}


def test_khong_co_database_url_thi_dung_db_rieng_le(monkeypatch):
    goi = {}
    monkeypatch.setattr(config, "DATABASE_URL", "")
    monkeypatch.setattr(database.psycopg, "connect", lambda *a, **k: goi.update(k=k))
    database.get_connection()
    assert set(goi["k"]) == {"host", "port", "dbname", "user", "password"}


def test_file_giao_dien_khong_dung_ban_cu():
    for duong_dan in ("/", "/dang-nhap.html", "/js/api.js", "/css/style.css"):
        r = client.get(duong_dan)
        assert r.status_code == 200 and r.headers["cache-control"] == "no-cache"


def test_api_khong_bi_dat_no_cache():
    r = client.get("/api")
    assert r.status_code == 200 and "cache-control" not in r.headers


def test_hoi_lai_khong_doi_thi_304():
    r = client.get("/js/api.js")
    r2 = client.get("/js/api.js", headers={"If-None-Match": r.headers["etag"]})
    assert r2.status_code == 304

"""Integration tests for FastAPI endpoints, upload, filtering, table, exports, and ML."""


def test_empty_state_returns_unloaded(client):
    resp = client.get("/api/data/status")
    assert resp.status_code == 200
    assert resp.json()["loaded"] is False

    ov = client.get("/api/analysis/overview")
    assert ov.status_code == 404


def test_upload_analyze_filter_and_export(client, sample_csv_path):
    with open(sample_csv_path, "rb") as f:
        up = client.post("/api/data/upload", files={"file": ("test_accidents.csv", f, "text/csv")})
    assert up.status_code == 200
    payload = up.json()
    assert payload["status"]["loaded"] is True
    assert payload["status"]["rows"] == 80

    # Check overview with and without filter
    ov = client.get("/api/analysis/overview")
    assert ov.status_code == 200
    assert ov.json()["kpis"]["total_accidents"] == 80

    ov_filtered = client.get("/api/analysis/overview?severity=Fatal")
    assert ov_filtered.status_code == 200
    assert ov_filtered.json()["kpis"]["total_accidents"] == 16

    # Invalid year filter returns 400
    bad_filter = client.get("/api/analysis/overview?year=notayear")
    assert bad_filter.status_code == 400

    # Data quality & table
    qual = client.get("/api/data/quality")
    assert qual.status_code == 200
    assert qual.json()["duplicate_rows"] == 2

    tbl = client.get("/api/data/table?page=1&page_size=10&search=Downtown")
    assert tbl.status_code == 200
    assert tbl.json()["total_rows"] == 16
    assert len(tbl.json()["rows"]) == 10

    # Exports
    exp_csv = client.get("/api/data/export/filtered?severity=Fatal")
    assert exp_csv.status_code == 200
    assert "text/csv" in exp_csv.headers["content-type"]

    exp_md = client.get("/api/data/export/summary")
    assert exp_md.status_code == 200
    assert "Traffic Accident Data Analysis" in exp_md.text

    # ML endpoints
    ml_train = client.post("/api/ml/train")
    assert ml_train.status_code == 200
    assert ml_train.json()["available"] is True


def test_upload_invalid_file_rejected(client):
    resp = client.post(
        "/api/data/upload",
        files={"file": ("bad.txt", b"hello world", "text/plain")},
    )
    assert resp.status_code == 400
    assert "Unsupported file format" in resp.json()["detail"]

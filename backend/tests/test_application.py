from pathlib import Path

from fastapi.testclient import TestClient

from archive_of_small_alibis.main import create_app


def test_api_starts_without_a_frontend_build(tmp_path: Path) -> None:
    with TestClient(create_app(tmp_path / "dist")) as client:
        response = client.get("/health/live")

        assert response.status_code == 200
        assert response.json() == {"status": "ok"}
        assert client.get("/health/ready").status_code == 503
        assert client.get("/").status_code == 503
        assert client.get("/assets/entry.js").status_code == 404


def test_application_serves_its_frontend_on_the_api_origin(tmp_path: Path) -> None:
    dist = tmp_path / "dist"
    assets = dist / "assets"
    assets.mkdir(parents=True)
    html = '<script type="module" src="/assets/entry.js"></script>'
    script = 'document.title = "Archive of Small Alibis";'
    (dist / "index.html").write_text(html, encoding="utf-8")
    (assets / "entry.js").write_text(script, encoding="utf-8")
    (dist / "server-only.txt").write_text("unpublished", encoding="utf-8")

    with TestClient(create_app(dist)) as client:
        response = client.get("/")

        assert response.status_code == 200
        assert client.get("/health/ready").status_code == 200
        assert response.headers["content-type"].startswith("text/html")
        assert response.headers["cache-control"] == "no-cache"
        assert response.text == html
        assert client.get("/assets/entry.js").text == script
        assert client.get("/api/unknown").status_code == 404
        assert client.get("/server-only.txt").status_code == 404


def test_readiness_keeps_liveness_when_store_is_unavailable(tmp_path: Path) -> None:
    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text("Case file")
    with TestClient(create_app(tmp_path, check_store=lambda: False)) as client:
        assert client.get("/health/live").status_code == 200
        assert client.get("/health/ready").status_code == 503

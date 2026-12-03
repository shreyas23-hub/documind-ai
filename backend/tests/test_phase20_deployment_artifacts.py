from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_deployment_files_exist():
    expected = [
        ROOT / "backend" / "Dockerfile",
        ROOT / "frontend" / "Dockerfile",
        ROOT / "docker-compose.yml",
        ROOT / "Caddyfile",
        ROOT / "docs" / "PHASE_20_DEPLOYMENT.md",
        ROOT / ".env.production.example",
        ROOT / "backend" / ".env.production.example",
    ]
    assert all(path.is_file() for path in expected)


def test_backend_is_not_published_directly_by_compose():
    compose = (ROOT / "docker-compose.yml").read_text()
    backend_block = compose.split("  backend:", 1)[1].split("  frontend:", 1)[0]
    assert "expose:" in backend_block
    assert "ports:" not in backend_block


def test_production_compose_routes_through_caddy():
    caddy = (ROOT / "Caddyfile").read_text()
    assert "reverse_proxy backend:8000" in caddy
    assert "reverse_proxy frontend:3000" in caddy

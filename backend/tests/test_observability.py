from fastapi.testclient import TestClient
from app.main import app
from app.core.observability import RequestMetrics

client = TestClient(app)


def test_health_reports_current_phase():
    response = client.get('/health')
    assert response.status_code == 200
    assert response.json()['phase'] == 29


def test_metrics_registry_emits_low_cardinality_prometheus_text():
    registry = RequestMetrics()
    registry.observe('GET', '/health', 200, 0.025)
    output = registry.prometheus()
    assert 'documind_http_requests_total' in output
    assert 'method="GET"' in output
    assert 'status_group="2xx"' in output
    assert '0.025000' in output


def test_metrics_endpoint_is_hidden_without_token(monkeypatch):
    from app.api.routes import health
    class Settings:
        monitoring_metrics_token = None
    monkeypatch.setattr(health, 'get_settings', lambda: Settings())
    response = client.get('/internal/metrics')
    assert response.status_code == 404


def test_metrics_endpoint_requires_correct_bearer_token(monkeypatch):
    from app.api.routes import health
    class Settings:
        monitoring_metrics_token = 'test-secret-token'
    monkeypatch.setattr(health, 'get_settings', lambda: Settings())
    assert client.get('/internal/metrics', headers={'Authorization': 'Bearer wrong'}).status_code == 404
    response = client.get('/internal/metrics', headers={'Authorization': 'Bearer test-secret-token'})
    assert response.status_code == 200
    assert 'text/plain' in response.headers['content-type']

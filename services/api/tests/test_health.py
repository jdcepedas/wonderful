from tests.conftest import make_test_client


def test_health() -> None:
    with make_test_client() as client:
        r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_v1_meta() -> None:
    with make_test_client() as client:
        r = client.get("/v1/meta")
    assert r.status_code == 200
    assert r.json() == {"service": "api"}

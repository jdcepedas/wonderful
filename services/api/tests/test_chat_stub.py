from tests.conftest import make_test_client


def test_chat_stub_empty_db() -> None:
    with make_test_client([]) as client:
        r = client.post(
            "/v1/chat",
            json={"messages": [{"role": "user", "content": "back pain in Bucharest"}]},
        )
    assert r.status_code == 200
    body = r.json()
    assert "ingest" in body["message"].lower()


def test_chat_stub_with_rows() -> None:
    rows = [
        {
            "id": 1,
            "first_name": "Moris",
            "last_name": "Johnson",
            "location": "Bucharest",
            "speciality": "Orthopedics",
        }
    ]
    with make_test_client(rows) as client:
        r = client.post(
            "/v1/chat",
            json={"messages": [{"role": "user", "content": "Moris Bucharest"}]},
        )
    assert r.status_code == 200
    assert "Moris" in r.json()["message"]

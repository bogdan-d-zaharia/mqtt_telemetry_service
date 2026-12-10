from fastapi.testclient import TestClient


def test_health_check(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_fridge_track_and_readings_flow(client: TestClient) -> None:
    track_resp = client.post("/tracks", json={"topic_filter": "home/kitchen/fridge/temp"})
    assert track_resp.status_code == 201
    track = track_resp.json()
    assert track["topic_filter"] == "home/kitchen/fridge/temp"

    r1 = client.post(
        "/readings",
        json={"topic": "home/kitchen/fridge/temp", "value": 4.2},
    )
    r2 = client.post(
        "/readings",
        json={"topic": "home/kitchen/fridge/temp", "value": 3.9},
    )
    assert r1.status_code == 201
    assert r2.status_code == 201

    history = client.get("/readings", params={"topic": "home/kitchen/fridge/temp"})
    assert history.status_code == 200
    values = [item["value"] for item in history.json()]
    assert values == [3.9, 4.2]


def test_wildcard_track_matches_multiple_topics(client: TestClient) -> None:
    track_resp = client.post(
        "/tracks", json={"topic_filter": "garden/camera/+/movement-intervals"}
    )
    assert track_resp.status_code == 201
    track_id = track_resp.json()["id"]

    r_front = client.post(
        "/readings",
        json={"topic": "garden/camera/front/movement-intervals", "value": 1.0},
    )
    r_back = client.post(
        "/readings",
        json={"topic": "garden/camera/back/movement-intervals", "value": 2.0},
    )
    assert r_front.status_code == 201
    assert r_back.status_code == 201

    history = client.get("/readings", params={"track_id": track_id})
    assert history.status_code == 200
    topics = {item["topic"] for item in history.json()}
    assert topics == {
        "garden/camera/front/movement-intervals",
        "garden/camera/back/movement-intervals",
    }


def test_untracked_topic_and_duplicate_track_errors(client: TestClient) -> None:
    untracked = client.post(
        "/readings", json={"topic": "home/garage/door/open", "value": 1.0}
    )
    assert untracked.status_code == 404

    first = client.post("/tracks", json={"topic_filter": "home/kitchen/fridge/temp"})
    duplicate = client.post("/tracks", json={"topic_filter": "home/kitchen/fridge/temp"})
    assert first.status_code == 201
    assert duplicate.status_code == 409

    invalid = client.post(
        "/readings", json={"topic": "home/kitchen/fridge/temp", "value": "not-a-number"}
    )
    assert invalid.status_code == 422


def test_delete_track_and_missing_track(client: TestClient) -> None:
    created = client.post("/tracks", json={"topic_filter": "home/kitchen/fridge/temp"})
    track_id = created.json()["id"]

    deleted = client.delete(f"/tracks/{track_id}")
    assert deleted.status_code == 204
    assert client.get("/tracks").json() == []

    missing = client.delete(f"/tracks/{track_id}")
    assert missing.status_code == 404


def test_device_config_get_and_put(client: TestClient) -> None:
    assert client.get("/config").status_code == 404

    created = client.put(
        "/config",
        json={
            "broker_host": "192.168.1.50",
            "broker_port": 1883,
            "broker_username": "iAmTheChosenOne",
            "broker_password": "secret",
        },
    )
    assert created.status_code == 200
    body = created.json()
    assert body["broker_host"] == "192.168.1.50"
    assert body["broker_username"] == "iAmTheChosenOne"
    assert "broker_password" not in body

    updated = client.put(
        "/config",
        json={"broker_host": "192.168.1.50", "broker_port": 1884, "broker_username": "iAmTheChosenOne"},
    )
    assert updated.status_code == 200
    assert updated.json()["broker_port"] == 1884

    fetched = client.get("/config")
    assert fetched.status_code == 200
    assert fetched.json()["broker_port"] == 1884
    assert "broker_password" not in fetched.json()

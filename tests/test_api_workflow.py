def test_registration_filtering_alerts_and_probe(client):
    router = {
        "device_id": "RTR-101",
        "name": "Branch Router",
        "device_type": "router",
        "ip_address": "192.168.10.1",
        "status": "online",
    }
    switch = {
        "device_id": "SW-102",
        "name": "Floor Switch",
        "device_type": "switch",
        "ip_address": "192.168.10.2",
    }
    assert client.post("/devices", json=router).status_code == 201
    assert client.post("/devices", json=switch).status_code == 201
    assert client.post("/devices", json=router).status_code == 409
    assert client.get("/devices/unknown").status_code == 404
    assert client.post("/devices", json={**router, "ip_address": "invalid"}).status_code == 422

    for _ in range(2):
        response = client.patch(
            "/devices/RTR-101/status",
            json={"status": "offline"},
            headers={"X-Request-ID": "test-trace-101"},
        )
        assert response.status_code == 200
        assert response.headers["X-Request-ID"] == "test-trace-101"
    assert len(client.get("/alerts").json()) == 1
    assert client.get("/devices/RTR-101/probe").json() == {
        "device_id": "RTR-101",
        "reachable": True,
        "simulated": True,
    }
    assert len(client.get("/alerts").json()) == 1
    assert client.get("/devices/RTR-101").json()["status"] == "offline"
    assert client.get("/devices/summary").json() == {
        "total_devices": 2,
        "online_count": 1,
        "offline_count": 1,
        "device_types": ["router", "switch"],
    }
    results = client.get("/devices?search=branch&status=offline&device_type=router").json()
    assert [device["device_id"] for device in results] == ["RTR-101"]
    assert client.get("/devices?limit=101").status_code == 422
    assert client.get("/devices?offset=-1").status_code == 422

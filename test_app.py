import app as rewind

rewind.USE_CAMERA = False


# every test starts empty and writes to a temp file, not the real last_seen.json
def fresh_client(tmp_path):
    rewind.MEMORY_FILE = tmp_path / "last_seen.json"
    rewind.last_seen.clear()
    rewind.events.clear()
    rewind.motion = False
    return rewind.app.test_client()


def test_angle_is_mirrored():
    assert rewind.angle_for(0.0) == 180
    assert rewind.angle_for(0.5) == 90
    assert rewind.angle_for(1.0) == 0


def test_find_unknown_item_never_seen(tmp_path):
    client = fresh_client(tmp_path)
    r = client.post("/api/find", json={"item": "cup", "device": "test"})
    assert r.status_code == 200
    assert r.get_json() == {"found": False}
    assert rewind.events[-1]["outcome"] == "never seen"


def test_seen_then_find_points_servo(tmp_path):
    client = fresh_client(tmp_path)
    client.post("/api/seen", json={"item": "phone", "x": 0.25})
    answer = client.post("/api/find", json={"item": "phone"}).get_json()
    assert answer["found"] is True
    assert answer["angle"] == 135
    assert answer["ago_s"] >= 0
    assert (tmp_path / "last_seen.json").exists()


def test_bad_requests_get_400(tmp_path):
    client = fresh_client(tmp_path)
    assert client.post("/api/find", json={"item": "banana"}).status_code == 400
    assert client.post("/api/find", data="not json").status_code == 400
    assert client.post("/api/motion", json={"state": "maybe"}).status_code == 400
    assert client.post("/api/seen", json={"item": "phone", "x": 7}).status_code == 400


def test_motion_updates_status_and_history(tmp_path):
    client = fresh_client(tmp_path)
    assert client.post("/api/motion", json={"state": "start"}).status_code == 201
    assert client.get("/api/status").get_json()["motion"] is True
    client.post("/api/motion", json={"state": "stop"})
    history = client.get("/api/events").get_json()
    assert [e["event"] for e in history] == ["MOTION start", "MOTION stop"]
    assert set(history[0]) == {"id", "time", "device", "event", "action", "outcome"}


# 0.50 -> 0.52 is the same spot, 0.90 is a real move
def test_camera_only_logs_news(tmp_path):
    fresh_client(tmp_path)
    assert rewind.camera_saw("cup", 0.50, "/photos/a.jpg") is True
    assert rewind.camera_saw("cup", 0.52, "/photos/b.jpg") is False
    assert rewind.camera_saw("cup", 0.90, "/photos/c.jpg") is True
    assert [e["event"] for e in rewind.events] == ["SEEN cup", "SEEN cup"]
    assert rewind.last_seen["cup"]["photo"] == "/photos/c.jpg"


def test_items_lists_all_three(tmp_path):
    client = fresh_client(tmp_path)
    data = client.get("/api/items").get_json()
    assert set(data) == {"phone", "bottle", "cup"}

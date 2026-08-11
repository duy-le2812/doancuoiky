import urllib.request
import json

BASE_URL = "http://localhost:8000"

def make_request(url, method="GET", data=None):
    req = urllib.request.Request(url, method=method)
    if data:
        json_data = json.dumps(data).encode("utf-8")
        req.add_header("Content-Type", "application/json")
    else:
        json_data = None

    try:
        with urllib.request.urlopen(req, data=json_data) as response:
            res_body = response.read().decode("utf-8")
            return response.status, json.loads(res_body) if res_body else {}
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8")
        return e.code, json.loads(err_body) if err_body else {}

def run_tests():
    print("==================================================")
    print("RUNNING AUTOMATED VERIFICATION FOR TASK 004")
    print("==================================================")

    # 1. Test Config Endpoint
    status_code, data = make_request(f"{BASE_URL}/api/config/maps-key")
    print(f"\n1. GET /api/config/maps-key -> Status: {status_code}")
    print("   Response:", json.dumps(data, indent=2))
    assert status_code == 200, f"Expected 200, got {status_code}"
    assert "google_maps_api_key" in data, "Missing google_maps_api_key"

    # 2. Create Session
    status_code, data = make_request(f"{BASE_URL}/api/session/create", method="POST", data={"host_id": 1})
    print(f"\n2. POST /api/session/create -> Status: {status_code}")
    session_code = data["session_code"]
    print(f"   Created Session Code: {session_code}")
    assert status_code == 201

    # 3. Add 3 Participants
    participants_input = [
        {"nickname": "Alice", "latitude": 10.7769, "longitude": 106.7009},
        {"nickname": "Bob", "latitude": 10.7800, "longitude": 106.6950},
        {"nickname": "Charlie", "latitude": 10.7700, "longitude": 106.7050}
    ]

    for p in participants_input:
        s, res = make_request(f"{BASE_URL}/api/session/{session_code}/join", method="POST", data=p)
        assert s == 201, f"Failed to join {p['nickname']}"
        print(f"   + Joined Participant: {p['nickname']} at ({p['latitude']}, {p['longitude']})")

    # 4. Query Participants List for Maps Visualization
    status_code, data = make_request(f"{BASE_URL}/api/session/{session_code}/participants")
    print(f"\n4. GET /api/session/{session_code}/participants -> Status: {status_code}")
    print("   Response Payload for Map Markers:")
    print(json.dumps(data, indent=2))
    assert status_code == 200
    assert len(data) == 3, f"Expected 3 participants, got {len(data)}"

    print("\n==================================================")
    print("ALL TASK 004 AUTOMATED VERIFICATIONS PASSED 100%!")
    print("==================================================")

if __name__ == "__main__":
    run_tests()

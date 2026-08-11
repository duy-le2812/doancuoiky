import urllib.request
import json
import time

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
    print("RUNNING AUTOMATED API TESTS FOR TASK 003")
    print("==================================================")

    # 1. Test Create Session
    status_code, data = make_request(f"{BASE_URL}/api/session/create", method="POST", data={"host_id": 1})
    print(f"\n1. POST /api/session/create -> Status: {status_code}")
    print("   Response:", json.dumps(data, indent=2))
    assert status_code == 201, f"Expected 201, got {status_code}"
    assert "session_code" in data, "Missing session_code"
    session_code = data["session_code"]
    assert session_code.startswith("GM-"), "session_code should start with GM-"

    # 2. Test Get Session Info
    status_code, data = make_request(f"{BASE_URL}/api/session/{session_code}")
    print(f"\n2. GET /api/session/{session_code} -> Status: {status_code}")
    print("   Response:", json.dumps(data, indent=2))
    assert status_code == 200, f"Expected 200, got {status_code}"
    assert data["session_code"] == session_code

    # 3. Test Join Session (Dave)
    dave_payload = {"nickname": "Dave", "latitude": 10.762622, "longitude": 106.682255}
    status_code, data = make_request(f"{BASE_URL}/api/session/{session_code}/join", method="POST", data=dave_payload)
    print(f"\n3. POST /api/session/{session_code}/join (Dave) -> Status: {status_code}")
    print("   Response:", json.dumps(data, indent=2))
    assert status_code == 201, f"Expected 201, got {status_code}"
    assert data["nickname"] == "Dave"

    # 4. Test Join Session (Eve)
    eve_payload = {"nickname": "Eve", "latitude": 10.772500, "longitude": 106.698000}
    status_code, data = make_request(f"{BASE_URL}/api/session/{session_code}/join", method="POST", data=eve_payload)
    print(f"\n4. POST /api/session/{session_code}/join (Eve) -> Status: {status_code}")
    print("   Response:", json.dumps(data, indent=2))
    assert status_code == 201, f"Expected 201, got {status_code}"
    assert data["nickname"] == "Eve"

    # 5. Test Duplicate Nickname Validation (409 Conflict)
    status_code, data = make_request(f"{BASE_URL}/api/session/{session_code}/join", method="POST", data=dave_payload)
    print(f"\n5. POST /api/session/{session_code}/join (Duplicate Dave) -> Status: {status_code}")
    print("   Response:", json.dumps(data, indent=2))
    assert status_code == 409, f"Expected 409 Conflict, got {status_code}"

    # 6. Test Empty Nickname Validation (400 Bad Request)
    bad_payload = {"nickname": "  ", "latitude": 10.76, "longitude": 106.68}
    status_code, data = make_request(f"{BASE_URL}/api/session/{session_code}/join", method="POST", data=bad_payload)
    print(f"\n6. POST /api/session/{session_code}/join (Empty Nickname) -> Status: {status_code}")
    print("   Response:", json.dumps(data, indent=2))
    assert status_code in (400, 422), f"Expected 400 or 422, got {status_code}"

    # 7. Test Non-existent Session Code (404 Not Found)
    status_code, data = make_request(f"{BASE_URL}/api/session/GM-INVALID999")
    print(f"\n7. GET /api/session/GM-INVALID999 -> Status: {status_code}")
    print("   Response:", json.dumps(data, indent=2))
    assert status_code == 404, f"Expected 404 Not Found, got {status_code}"

    # 8. Test Get Participants List
    status_code, data = make_request(f"{BASE_URL}/api/session/{session_code}/participants")
    print(f"\n8. GET /api/session/{session_code}/participants -> Status: {status_code}")
    print("   Response:", json.dumps(data, indent=2))
    assert status_code == 200, f"Expected 200, got {status_code}"
    assert len(data) == 2, f"Expected 2 participants, got {len(data)}"

    print("\n==================================================")
    print("ALL TASK 003 AUTOMATED API TESTS PASSED 100%!")
    print("==================================================")

if __name__ == "__main__":
    run_tests()

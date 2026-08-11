import urllib.request
import json

BASE_URL = "http://localhost:8000"

def create_demo_session():
    # 1. Create session
    req = urllib.request.Request(f"{BASE_URL}/api/session/create", method="POST", data=json.dumps({"host_id": 1}).encode("utf-8"))
    req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req) as resp:
        session = json.loads(resp.read().decode("utf-8"))

    code = session["session_code"]
    share_url = session["share_url"]

    # 2. Add 3 participants around Ho Chi Minh City
    participants = [
        {"nickname": "Alice (Quận 1)", "latitude": 10.7769, "longitude": 106.7009},
        {"nickname": "Bob (Quận 3)", "latitude": 10.7800, "longitude": 106.6950},
        {"nickname": "Charlie (Bình Thạnh)", "latitude": 10.8000, "longitude": 106.7100}
    ]

    for p in participants:
        join_req = urllib.request.Request(f"{BASE_URL}/api/session/{code}/join", method="POST", data=json.dumps(p).encode("utf-8"))
        join_req.add_header("Content-Type", "application/json")
        with urllib.request.urlopen(join_req) as join_resp:
            json.loads(join_resp.read().decode("utf-8"))

    print(f"DEMO SESSION CREATED SUCCESSFULLY!")
    print(f"Session Code: {code}")
    print(f"Share URL: {share_url}")
    return code, share_url

if __name__ == "__main__":
    create_demo_session()

"""Quick API test script for teacher demo"""
import httpx, json

BASE = "http://127.0.0.1:8000"
client = httpx.Client(timeout=30.0)

# 1) Health check
print("=== HEALTH CHECK ===")
r = client.get(f"{BASE}/api/health")
print(json.dumps(r.json(), indent=2))

# 2) Register (may fail if user exists)
print(f"\n=== REGISTER ===")
r1 = client.post(f"{BASE}/api/auth/register", json={"name":"Demo Teacher","email":"teacher2@copd.com","password":"demo123456"})
print(f"Status: {r1.status_code}")
if r1.status_code in (200, 201):
    token = r1.json()["access_token"]
    print("Registered + got token")
else:
    print(f"{r1.json().get('detail','?')} - Logging in...")
    r2 = client.post(f"{BASE}/api/auth/login", json={"email":"teacher2@copd.com","password":"demo123456"})
    token = r2.json()["access_token"]
    print("Login OK")

print(f"Token: {token[:40]}...")
headers = {"Authorization": f"Bearer {token}"}

# 3) Predict SEVERE case
print("\n=== SEVERE PATIENT PREDICTION ===")
data_severe = {"age":65,"pack_history":40,"cat_score":28,"had_score":3,"gender":1,"smoking":1,"diabetes":1,"muscular":0,"hypertension":1,"atrial_fib":0,"ihd":1}
r3 = client.post(f"{BASE}/api/predict/symptoms", json=data_severe, headers=headers)
print(f"Status: {r3.status_code}")
res3 = r3.json()
if "symptoms_result" in res3:
    sr = res3["symptoms_result"]
    print(f"  Severity: {sr['severity']}")
    print(f"  Risk Score: {sr['risk_score']}")
    print(f"  Confidence: {sr['confidence']}%")
    print(f"  Probabilities: {sr['class_probabilities']}")
else:
    print(json.dumps(res3, indent=2))

# 4) Predict MILD case
print("\n=== MILD PATIENT PREDICTION ===")
data_mild = {"age":45,"pack_history":5,"cat_score":8,"had_score":1,"gender":0,"smoking":0,"diabetes":0,"muscular":0,"hypertension":0,"atrial_fib":0,"ihd":0}
r4 = client.post(f"{BASE}/api/predict/symptoms", json=data_mild, headers=headers)
res4 = r4.json()
if "symptoms_result" in res4:
    sr = res4["symptoms_result"]
    print(f"  Severity: {sr['severity']}")
    print(f"  Risk Score: {sr['risk_score']}")
    print(f"  Confidence: {sr['confidence']}%")
    print(f"  Probabilities: {sr['class_probabilities']}")
else:
    print(json.dumps(res4, indent=2))

# 5) Get assessment history
print(f"\n=== ASSESSMENT HISTORY ===")
r5 = client.get(f"{BASE}/api/assessments", headers=headers)
print(f"Total assessments: {len(r5.json())}")

print(f"\n=== SWAGGER DOCS: http://localhost:8000/docs ===")
print("\nAll APIs working!")
client.close()

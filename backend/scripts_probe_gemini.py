"""Probe the Gemini key: list models, then try each candidate model."""
import json
import os
import urllib.error
import urllib.request

from dotenv import load_dotenv

load_dotenv()
KEY = os.environ.get("GEMINI_API_KEY", "").strip()
BASE = "https://generativelanguage.googleapis.com/v1beta"
HEAD = {"x-goog-api-key": KEY, "Content-Type": "application/json"}


def get(url, data=None):
    req = urllib.request.Request(url, data=data, headers=HEAD, method="POST" if data else "GET")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")


status, body = get(f"{BASE}/models?pageSize=100")
print("models list:", status)
if status == 200:
    names = [m["name"].split("/")[-1] for m in json.loads(body).get("models", [])]
    print("available:", ", ".join(names[:25]))

for model in ["gemini-3.8-flash", "gemini-3.5-flash-lite", "gemini-2.5-flash", "gemini-2.5-flash-lite"]:
    payload = json.dumps({"contents": [{"parts": [{"text": "Say hello"}]}]}).encode()
    code, text = get(f"{BASE}/models/{model}:generateContent", payload)
    short = text
    try:
        short = json.loads(text)["error"]["message"]
    except Exception:
        pass
    print(f"{model:24} -> {code}: {str(short)[:150]}")

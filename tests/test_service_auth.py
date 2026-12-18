# 18 Dec 2026 (loan-precheck Week 17, ADR-017): 1A's service token. Hosted, 1A is private AND needs this token.
import pytest
from fastapi.testclient import TestClient
from app import service_auth
from app.api import app

TOKEN = "t" * 40
c = TestClient(app)

def test_without_a_token_set_the_api_is_open_as_before(monkeypatch):
    monkeypatch.delenv(service_auth.TOKEN, raising=False)
    assert c.post("/v1/mask", json={"text": "Rahul Sharma"}).status_code == 200
    assert c.get("/v1/health").json()["service_token"] == "off"

def test_with_a_token_every_route_but_health_needs_it(monkeypatch):
    monkeypatch.setenv(service_auth.TOKEN, TOKEN)
    checked = 0
    for route in app.routes:
        path, methods = getattr(route, "path", ""), getattr(route, "methods", None) or set()
        if path in service_auth.OPEN or not methods:
            continue
        url = path.replace("{rule_id}", "DB-HL-001")
        for m in methods - {"HEAD", "OPTIONS"}:
            r = c.request(m, url, json={})
            assert r.status_code == 401 and r.headers["www-authenticate"] == "Bearer", (m, path)
            checked += 1
    assert checked >= 5                                            # retrieve, answer, rules, rule, mask
    assert c.get("/v1/health").status_code == 200 and c.get("/v1/health").json()["service_token"] == "required"

def test_wrong_token_refused_right_token_works(monkeypatch):
    monkeypatch.setenv(service_auth.TOKEN, TOKEN)
    body = {"text": "Rahul Sharma"}
    assert c.post("/v1/mask", json=body, headers={"Authorization": "Bearer " + TOKEN[:-1]}).status_code == 401
    assert c.post("/v1/mask", json=body, headers={"Authorization": "Bearer " + TOKEN + "x"}).status_code == 401
    assert c.post("/v1/mask", json=body, headers={"X-Service-Token": "nope"}).status_code == 401
    assert c.post("/v1/mask", json=body, headers={"Authorization": "Bearer " + TOKEN}).status_code == 200
    assert c.post("/v1/mask", json=body, headers={"X-Service-Token": TOKEN}).status_code == 200

def test_a_refused_answer_call_never_reaches_the_model(monkeypatch):
    import app.api as api
    monkeypatch.setenv(service_auth.TOKEN, TOKEN)
    called = []
    monkeypatch.setattr(api, "_retrieve", lambda *a, **k: called.append(1))
    r = c.post("/v1/answer", json={"query": "What is the maximum LTV?", "product": "home_loan"})
    assert r.status_code == 401 and called == []

@pytest.mark.parametrize("env, why", [({"ONEA_REQUIRE_TOKEN": "1"}, "refusing to start"),
                                      ({"ONEA_REQUIRE_TOKEN": "1", "ONEA_SERVICE_TOKEN": ""}, "refusing to start"),
                                      ({"ONEA_SERVICE_TOKEN": "short"}, "shorter than 32")])
def test_config_refused(env, why):
    with pytest.raises(RuntimeError, match=why):
        service_auth.check_config(env)

def test_config_accepted():
    service_auth.check_config({})
    service_auth.check_config({"ONEA_REQUIRE_TOKEN": "1", "ONEA_SERVICE_TOKEN": TOKEN})

def test_hosted_1a_does_not_start_without_a_token():
    """Start the API module the way the container does (ONEA_REQUIRE_TOKEN=1, set in the Dockerfile) with no token."""
    import os, pathlib, subprocess, sys
    root = pathlib.Path(__file__).resolve().parent.parent
    env = {k: v for k, v in os.environ.items() if k != service_auth.TOKEN} | {service_auth.REQUIRE: "1"}
    r = subprocess.run([sys.executable, "-c", "import app.api"], cwd=root, env=env, capture_output=True, text=True)
    assert r.returncode != 0 and "refusing to start" in r.stderr
    env[service_auth.TOKEN] = TOKEN
    assert subprocess.run([sys.executable, "-c", "import app.api"], cwd=root, env=env).returncode == 0

# ----------------------------------------------------------------- masking loaded at start (cold-start fix, 18 Dec 2026)
def test_preload_only_when_asked(monkeypatch):
    import app.api as api
    calls = []
    monkeypatch.setattr(api, "mask", lambda t: calls.append(t) or (t, []))
    assert api.preload_masking({}) is None and calls == []
    assert api.preload_masking({"ONEA_PRELOAD_MASKING": "1"}) >= 0 and len(calls) == 1

def test_preload_failure_is_logged_not_fatal(monkeypatch, caplog):
    import app.api as api
    def boom(t):
        raise OSError("model missing")
    monkeypatch.setattr(api, "mask", boom)
    assert api.preload_masking({"ONEA_PRELOAD_MASKING": "1"}) is None
    assert "masking preload failed: OSError" in caplog.text

def test_preload_runs_at_startup_and_health_says_loaded(monkeypatch):
    import app.api as api
    monkeypatch.setenv("ONEA_PRELOAD_MASKING", "1")
    monkeypatch.delenv(service_auth.TOKEN, raising=False)
    api.pii_ner._nlp.cache_clear()                           # other tests may have loaded it in this process
    assert TestClient(api.app).get("/v1/health").json()["masking_loaded"] is False     # no startup handlers run
    with TestClient(api.app) as client:                       # the context manager runs the startup handlers
        assert client.get("/v1/health").json()["masking_loaded"] is True

from io import BytesIO
from types import SimpleNamespace
from urllib.error import HTTPError, URLError

from gevent import sleep

from multivisor import circus
from multivisor.multivisor import Supervisor
from multivisor.server.web import app


def make_supervisor(*names):
    supervisor = Supervisor.__new__(Supervisor)
    supervisor.name = "display-name"
    supervisor.host = "Mixed-Case-Lab.lab"
    supervisor.url = "tcp://Mixed-Case-Lab.lab:9002"
    supervisor.update(name=supervisor.name, host=supervisor.host)
    supervisor.server = SimpleNamespace(
        getPID=lambda: 10,
        getIdentification=lambda: "fixture",
        getAPIVersion=lambda: "3.0",
        getSupervisorVersion=lambda: "4.2",
        getAllProcessInfo=lambda: [
            dict(name=name, group="test", state=20, statename="RUNNING") for name in names
        ],
    )
    return supervisor


def test_registry_links_are_serialized_without_cross_origin_access(monkeypatch):
    monkeypatch.setenv("MULTIVISOR_CIRCUS_URL", "http://registry.test/")
    requests = []

    def registry(request, timeout):
        assert timeout == circus.REQUEST_TIMEOUT
        requests.append((request.get_method(), request.full_url, request.data))
        if request.full_url.endswith("/supervisor"):
            assert request.get_header("Content-type") == "application/json"
            return BytesIO(b'{"id": 7, "url": "http://scheduler.test:18087/"}')
        return BytesIO(b'{"name": "Scheduler UI", "description": "Display scheduled jobs"}')

    monkeypatch.setattr(circus, "urlopen", registry)
    info = make_supervisor("scheduler").read_info()
    multivisor = SimpleNamespace(
        safe_config={"supervisors": {info["name"]: info}},
        use_authentication=False,
    )
    monkeypatch.setattr(app, "multivisor", multivisor, raising=False)

    response = app.test_client().get("/api/data", headers={"Origin": "http://elsewhere.test"})
    assert response.status_code == 200
    assert "Access-Control-Allow-Origin" not in response.headers
    process = response.json["supervisors"]["display-name"]["processes"]["display-name:test:scheduler"]
    assert process["name"] == "scheduler"
    assert process["statename"] == "RUNNING"
    assert process["circus_id"] == 7
    assert process["gui_url"] == "http://scheduler.test:18087/"
    assert process["gui_name"] == "Scheduler UI"
    assert process["gui_desc"] == "Display scheduled jobs"
    assert requests == [
        (
            "POST",
            "http://registry.test/services/supervisor",
            b'{"host": "Mixed-Case-Lab.lab", "process": "scheduler"}',
        ),
        ("GET", "http://registry.test/services/7", None),
    ]


def test_disabled_registry_preserves_process_data(monkeypatch):
    monkeypatch.delenv("MULTIVISOR_CIRCUS_URL", raising=False)

    def unexpected_lookup(*args, **kwargs):
        raise AssertionError("disabled Circus registry was queried")

    monkeypatch.setattr(circus, "enrich_processes", unexpected_lookup)
    (process,) = make_supervisor("scheduler").read_info()["processes"].values()
    assert process["running"]
    assert "gui_url" not in process


def test_missing_malformed_and_partial_registry_responses(monkeypatch):
    monkeypatch.setenv("MULTIVISOR_CIRCUS_URL", "http://registry.test")

    def registry(request, timeout):
        if request.get_method() == "GET":
            raise URLError(TimeoutError("details timed out"))
        if b'"unmapped"' in request.data:
            raise HTTPError(request.full_url, 404, "No mapping", {}, None)
        if b'"invalid"' in request.data:
            return BytesIO(b'{"id": 7, "url": "javascript:void(0)"}')
        if b'"malformed"' in request.data:
            return BytesIO(b"<html>unavailable</html>")
        return BytesIO(b'{"id": 7, "url": "http://scheduler.test:18087/"}')

    monkeypatch.setattr(circus, "urlopen", registry)
    info = make_supervisor("unmapped", "invalid", "malformed", "partial").read_info()
    processes = {process["name"]: process for process in info["processes"].values()}
    assert all(process["running"] for process in processes.values())
    assert all("gui_url" not in processes[name] for name in ("unmapped", "invalid", "malformed"))
    assert processes["partial"]["gui_url"] == "http://scheduler.test:18087/"
    assert "gui_desc" not in processes["partial"]


def test_lookup_budget_keeps_every_process_and_ready_mapping(monkeypatch):
    monkeypatch.setenv("MULTIVISOR_CIRCUS_URL", "http://registry.test")
    monkeypatch.setattr(circus, "SUPERVISOR_TIMEOUT", 0.05)
    cancelled = []

    def registry(request, timeout):
        if request.data and b'"slow"' in request.data:
            try:
                sleep(10)
            finally:
                cancelled.append(True)
        if request.get_method() == "POST":
            return BytesIO(b'{"id": 7, "url": "http://scheduler.test:18087/"}')
        return BytesIO(b'{"name": "Scheduler UI"}')

    monkeypatch.setattr(circus, "urlopen", registry)
    info = make_supervisor("slow", "fast").read_info()
    processes = {process["name"]: process for process in info["processes"].values()}
    assert info["running"]
    assert cancelled == [True]
    assert all(process["running"] for process in processes.values())
    assert "gui_url" not in processes["slow"]
    assert processes["fast"]["gui_name"] == "Scheduler UI"

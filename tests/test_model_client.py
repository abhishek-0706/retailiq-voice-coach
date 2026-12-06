import pytest
from backend import config, model_client
from backend.live_relay import _live_config
from backend.main import health


@pytest.mark.parametrize("live,location,version", [(False,"global","v1"),(True,"us-central1","v1beta1")])
def test_vertex_routes_to_project_without_api_key(monkeypatch,live,location,version):
    monkeypatch.setattr(config,"GEMINI_BACKEND","vertex")
    monkeypatch.setattr(config,"GOOGLE_CLOUD_PROJECT","credited-project")
    monkeypatch.setattr(config,"GOOGLE_CLOUD_LOCATION","global")
    monkeypatch.setattr(config,"GOOGLE_CLOUD_LIVE_LOCATION","us-central1")
    monkeypatch.setattr(config,"GEMINI_API_KEY","must-not-be-used")
    calls=[]
    monkeypatch.setattr(model_client.genai,"Client",lambda **kw:calls.append(kw) or object())
    model_client.create_client(live=live)
    assert calls==[dict(vertexai=True,project="credited-project",location=location,http_options={"api_version":version})]


def test_vertex_failure_never_falls_back_to_key(monkeypatch):
    monkeypatch.setattr(config,"GEMINI_BACKEND","vertex")
    monkeypatch.setattr(config,"GOOGLE_CLOUD_PROJECT","credited-project")
    monkeypatch.setattr(config,"GEMINI_API_KEY","must-not-be-used")
    calls=[]
    def fail(**kw):
        calls.append(kw)
        raise RuntimeError("Vertex unavailable")
    monkeypatch.setattr(model_client.genai,"Client",fail)
    with pytest.raises(RuntimeError):model_client.create_client()
    assert len(calls)==1 and "api_key" not in calls[0]


def test_vertex_missing_project_is_configuration_error(monkeypatch):
    monkeypatch.setattr(config,"GEMINI_BACKEND","vertex")
    monkeypatch.setattr(config,"GOOGLE_CLOUD_PROJECT","")
    monkeypatch.setattr(config,"GEMINI_API_KEY","unused")
    assert not config.model_configured()
    with pytest.raises(ValueError):model_client.create_client()


def test_keyless_vertex_health_and_supported_live_config(monkeypatch):
    monkeypatch.setattr(config,"GEMINI_BACKEND","vertex")
    monkeypatch.setattr(config,"GOOGLE_CLOUD_PROJECT","credited-project")
    monkeypatch.setattr(config,"GEMINI_API_KEY","")
    result=health()
    assert result["model_configured"] and not result["gemini_key_set"]
    assert result["model_backend"]=="vertex" and result["model_project"]=="credited-project"
    assert _live_config("Hello").thinking_config is None

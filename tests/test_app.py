import copy
import json
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient
from backend import config, facts_store, actions
from backend.main import app
from backend.feedback import Feedback, validate_citations
from backend.economics import planning_scenario, live_cost, text_cost
from tools.noise_benchmark import mix_at_snr, word_error_rate, rms


@pytest.fixture
def client(tmp_path,monkeypatch):
    for attr,name in [("FACTS_DIR","facts"),("SESSIONS_DIR","sessions")]:
        p=tmp_path/name;p.mkdir();monkeypatch.setattr(facts_store,attr,p)
    flyers=tmp_path/"flyers";flyers.mkdir();monkeypatch.setattr(config,"FLYER_DIR",flyers)
    tickets=tmp_path/"tickets";tickets.mkdir();monkeypatch.setattr(actions,"TICKETS_DIR",tickets)
    monkeypatch.setattr(config,"GEMINI_API_KEY","")
    with TestClient(app) as c:yield c


@pytest.fixture
def pack(client):
    return client.get("/api/facts/PureFuel_Whey_Matcha").json()["pack"]


def make_feedback(pack):
    return Feedback(summary="Practise a focused pitch",claims=[dict(claim="24g protein",status="supported",fact_id=pack["facts"][0]["id"],source_page=99,note="Review source")],missed_benefits=[],clarify=[],objections_handled=1,benefit_explanation_score=3,retry_focus="Ask the customer what they need")


def session(pack,learner="demo-associate"):
    return {"product_id":"PureFuel_Whey_Matcha","language":"en","scenario":"hurried","learner_id":learner,
            "fact_pack":copy.deepcopy(pack),"fact_pack_revision":facts_store.revision(pack),"created_at":"2026-12-06T12:00:00+00:00",
            "duration_s":30,"transcript":[{"role":"associate","text":"This product has 24g protein per scoop"}],"live_usage":{},"environment":"quiet"}


def test_health_does_not_expose_key(client):
    r=client.get("/api/health");assert r.status_code==200 and r.json()["gemini_key_set"] is False
    assert "GEMINI_API_KEY" not in r.text


def test_samples_need_review_and_source_exists(client):
    rows=client.get("/api/products").json();assert len(rows)==3
    assert all(r["ingested"] and not r["approved"] for r in rows)
    assert client.get("/api/flyer/"+rows[0]["id"]).content.startswith(b"%PDF")


def test_home_and_languages(client):
    assert "RetailIQ Voice Coach" in client.get("/").text
    assert {"en","hi","ta"} <= client.get("/api/languages").json().keys()


@pytest.mark.parametrize("name,expected", [
    ("PureFuel Whey Protein", "PureFuel Whey Protein - Matcha"),
    ("PureFuel Whey Protein - Matcha", "PureFuel Whey Protein - Matcha"),
    ("PureFuel MATCHA Protein", "PureFuel MATCHA Protein"),
])
def test_product_label_does_not_repeat_extracted_flavour(client,pack,name,expected):
    pack["product_name"]=name
    facts_store.save_pack("PureFuel_Whey_Matcha",pack)
    product=next(p for p in client.get("/api/products").json() if p["id"]=="PureFuel_Whey_Matcha")
    assert product["name"]==expected


def test_upload_uses_generated_id(client):
    data=(config.SAMPLE_FLYER_DIR/"PureFuel_Whey_Matcha.pdf").read_bytes()
    r=client.post("/api/flyers",files={"file":("../../outside.pdf",data,"application/pdf")})
    assert r.status_code==201
    pid=r.json()["product_id"];assert pid.startswith("upload_")
    assert client.get("/api/flyer/"+pid).content==data
    assert any(p["id"]==pid for p in client.get("/api/products").json())


@pytest.mark.parametrize("data",[b"<html>attack</html>",b"%PDF-not-a-real-file"])
def test_invalid_upload_rejected(client,data):
    assert client.post("/api/flyers",files={"file":("bad.pdf",data,"application/pdf")}).status_code in (415,422)


def test_large_upload_rejected(client,monkeypatch):
    monkeypatch.setattr(config,"MAX_UPLOAD_BYTES",20)
    assert client.post("/api/flyers",files={"file":("big.pdf",b"a"*21,"application/pdf")}).status_code==413


def test_edit_revokes_approval_and_changes_revision(client,pack):
    route="/api/facts/PureFuel_Whey_Matcha"
    before=client.put(route,json={"pack":pack,"approved":True}).json()
    pack["facts"][0]["statement"]="Edited draft for review"
    after=client.put(route,json={"pack":pack,"approved":False}).json()
    assert before["approved"] and not after["approved"] and before["revision"]!=after["revision"]


def test_invalid_source_page_and_duplicate_fact_ids(client,pack):
    route="/api/facts/PureFuel_Whey_Matcha"
    pack["facts"][0]["source_page"]=99
    assert client.put(route,json={"pack":pack,"approved":True}).status_code==422
    pack["facts"][0]["source_page"]=1;pack["facts"][1]["id"]=pack["facts"][0]["id"]
    assert client.put(route,json={"pack":pack,"approved":True}).status_code==422


def test_invalid_identifier_is_client_error(client):
    assert client.get("/api/facts/invalid%20id").status_code==400
    assert client.get("/api/sessions/invalid%20id").status_code==400


def test_extraction_requires_key(client):
    assert client.post("/api/ingest/PureFuel_Whey_Matcha").status_code==400


def test_feedback_uses_snapshot_and_is_idempotent(client,pack,monkeypatch):
    from backend import feedback as module
    monkeypatch.setattr(config,"GEMINI_API_KEY","fake-for-test")
    s=session(pack);sid=facts_store.save_session(s)
    original=copy.deepcopy(pack)
    pack["facts"][0]["statement"]="New launch details"
    facts_store.save_pack(s["product_id"],pack)
    calls=[]
    def build(snapshot,*args):
        calls.append(snapshot);return make_feedback(snapshot),{"model":"gemini-3.5-flash-lite","prompt_tokens":100,"output_tokens":100}
    monkeypatch.setattr(module,"build_feedback",build)
    a=client.post("/api/feedback/"+sid);b=client.post("/api/feedback/"+sid)
    assert a.status_code==b.status_code==200 and len(calls)==1
    assert calls[0]==original and a.json()["pack_facts"]==original["facts"]


def test_no_speech_or_legacy_session_not_graded(client,pack):
    s=session(pack);s["transcript"]=[];sid=facts_store.save_session(s)
    assert client.post("/api/feedback/"+sid).status_code==400
    s["transcript"]=[{"role":"associate","text":"hello"}];s.pop("fact_pack");sid=facts_store.save_session(s)
    assert client.post("/api/feedback/"+sid).status_code==409


def test_citations_cannot_invent_support(client,pack):
    f=make_feedback(pack);f.claims[0].fact_id="F999";validate_citations(f,pack)
    assert f.claims[0].status=="not_in_flyer" and f.claims[0].source_page==0
    f=make_feedback(pack);validate_citations(f,pack)
    assert f.claims[0].source_page==pack["facts"][0]["source_page"]


def test_unique_sessions_under_concurrency(client,pack):
    with ThreadPoolExecutor(max_workers=8) as pool:ids=list(pool.map(lambda _:facts_store.save_session(session(pack)),range(32)))
    assert len(ids)==len(set(ids))==32


def test_readiness_attempts_are_per_learner(client,pack):
    for learner in ["a","b","a"]:
        s=session(pack,learner);s["feedback"]=make_feedback(pack).model_dump();facts_store.save_session(s)
    rows=client.get("/api/readiness").json()
    assert [r["attempt"] for r in rows if r["learner_id"]=="a"]==[1,2]
    assert [r["attempt"] for r in rows if r["learner_id"]=="b"]==[1]


def test_xapi_has_stable_event_and_no_certification(client,pack):
    s=session(pack);s["feedback"]=make_feedback(pack).model_dump();sid=facts_store.save_session(s)
    a=client.get(f"/api/integrations/{sid}/xapi").json();b=client.get(f"/api/integrations/{sid}/xapi").json()
    assert a["id"]==b["id"] and a["result"]["completion"] is True and "success" not in a["result"]
    assert a["actor"]["account"]["name"]=="demo-associate"


def test_pending_session_cannot_export_readiness(client,pack):
    sid=facts_store.save_session(session(pack));assert client.get("/api/integrations/"+sid).status_code==409


@pytest.mark.parametrize("value", ["=HYPERLINK(1)", "\t=HYPERLINK(1)", " \r@SUM(1)", "\n+SUM(1)", "\r-SUM(1)"])
def test_csv_formula_safety(client,pack,value):
    import csv,io
    s=session(pack);f=make_feedback(pack).model_dump();f["retry_focus"]=value;s["feedback"]=f;facts_store.save_session(s)
    row=next(csv.DictReader(io.StringIO(client.get("/api/readiness.csv").text)))
    assert row["retry_focus"]=="'"+value


@pytest.mark.parametrize("settings",[{"product_id":"PureFuel_Whey_Matcha","language":"ta"},{"product_id":"bad id","language":"en"},{"product_id":"PureFuel_Whey_Matcha","language":"xx"}])
def test_unapproved_or_invalid_live_sessions_close(client,settings):
    with client.websocket_connect("/ws/practice") as ws:
        ws.send_json(settings)
        assert ws.receive_json()["type"]=="error"
        assert ws.receive()["code"]==1008


def test_costs_are_scenarios_not_fake_measurements(client):
    r=client.get("/api/cost").json();assert r["completed_practices"]==0 and r["avg_cost_per_completed_practice_usd"] is None
    from backend.economics import text_rates
    assert tuple(r["published_rates"]["text_per_million"]["gemini-3.8-flash"])==text_rates("gemini-3.8-flash")
    plan=planning_scenario();assert plan["estimated_model_cost_per_practice_usd"]==pytest.approx(.026162)
    assert live_cost({"live_usage":{"model":"unknown"}}) is None
    assert text_cost({"model":"unknown"}) is None


def test_noise_mixing_preserves_snr_without_clipping():
    speech=[1000,-1000]*100;noise=[500,500,-500,-500]*50
    mixed=mix_at_snr(speech,noise,10)
    actual=20*__import__('math').log10(rms(speech)/rms([m-s for m,s in zip(mixed,speech)]))
    assert abs(actual-10)<.1 and max(abs(v) for v in mixed)<=32000
    assert word_error_rate("one two three","one three")==pytest.approx(1/3)


def test_grounded_tool_returns_source_quotes(client,pack):
    context={"pack":pack,"product_id":"PureFuel_Whey_Matcha","revision":"abc","learner_id":"a","language":"en","mode":"assist"}
    result=actions.execute_tool("retrieve_product_evidence",{"query":"protein"},context)
    assert result["source_revision"]=="abc" and all(f["source_quote"] and f["source_page"] for f in result["facts"])


def test_voice_handoff_requires_ui_confirmation_and_manager_response(client,pack):
    context={"pack":pack,"product_id":"PureFuel_Whey_Matcha","revision":"abc","learner_id":"a","language":"en","mode":"assist"}
    result=actions.execute_tool("raise_clarification_ticket",{"question":"What is the return policy?","reason":"Not in approved flyer"},context)
    tid=result["ticket_id"]
    assert result["status"]=="awaiting_confirmation"
    assert client.patch(f"/api/tickets/{tid}",json={"action":"resolve","note":"guess"}).status_code==409
    assert client.patch(f"/api/tickets/{tid}",json={"action":"confirm"}).json()["status"]=="pending_manager"
    assert client.patch(f"/api/tickets/{tid}",json={"action":"resolve"}).status_code==422
    assert client.patch(f"/api/tickets/{tid}",json={"action":"resolve","note":"Ask the authorised product team"}).json()["status"]=="resolved"


def test_practice_mode_cannot_create_customer_ticket(client,pack):
    result=actions.execute_tool("raise_clarification_ticket",{"question":"q","reason":"r"},{"mode":"practice"})
    assert "error" in result and client.get("/api/tickets").json()==[]


def test_policy_retrieval_keeps_full_approved_pack(client,pack):
    context={"pack":pack,"product_id":"PureFuel_Whey_Matcha","revision":"abc","learner_id":"a","language":"en","mode":"assist"}
    result=actions.execute_tool("retrieve_product_evidence",{"query":"return policy"},context)
    assert {f["id"] for f in result["facts"]}=={f["id"] for f in pack["facts"]}
    assert any("return" in f["statement"].lower() for f in result["facts"])


def test_provider_schema_is_compact_but_local_validation_is_strict(client,pack):
    from backend.ingest import FactPack
    from backend.schema import api_schema
    encoded=json.dumps(api_schema(FactPack))
    assert '"maxLength"' not in encoded and '"maxItems"' not in encoded
    pack["facts"][0]["source_page"]=0
    with pytest.raises(ValueError):FactPack.model_validate(pack)


def test_concurrent_feedback_is_generated_once(client,pack,monkeypatch):
    import threading,time
    from backend import feedback as module
    monkeypatch.setattr(config,"GEMINI_API_KEY","fake-for-test")
    sid=facts_store.save_session(session(pack))
    barrier=threading.Barrier(2);calls=[]
    def build(snapshot,*args):
        calls.append(snapshot);time.sleep(.1)
        return make_feedback(snapshot),{"model":"gemini-4-argon"}
    monkeypatch.setattr(module,"build_feedback",build)
    def request(_):
        barrier.wait(timeout=5)
        return client.post("/api/feedback/"+sid)
    with ThreadPoolExecutor(max_workers=2) as pool:responses=list(pool.map(request,range(2)))
    assert all(r.status_code==200 for r in responses)
    assert len(calls)==1
    assert sorted(r.json()["cached"] for r in responses)==[False,True]
    assert not module._jobs


@pytest.mark.parametrize("model", ["gemini-4-argon", "gemini-3.8-flash"])
def test_feedback_optimization_keeps_every_fact_and_turn(pack,monkeypatch,model):
    from backend.feedback import feedback_request
    monkeypatch.setattr(config,"FEEDBACK_MODEL",model)
    turns=[{"role":"associate","text":"It has 30 g protein"},{"role":"customer","text":"But I read 24 g"}]
    prompt,options=feedback_request(pack,turns,"en")
    assert options.thinking_config.thinking_level.value=="LOW"
    if model=="gemini-3.8-flash":assert options.temperature is None
    for fact in pack["facts"]:assert fact["statement"] in prompt
    for turn in turns:assert turn["text"] in prompt
    assert "EVERY distinct associate product claim" in prompt
    baseline,old_options=feedback_request(pack,turns,"en",optimized=False)
    assert old_options.thinking_config is None and "OUTPUT STYLE" not in baseline


def test_feedback_generation_records_timing_and_closes_client(pack,monkeypatch):
    from types import SimpleNamespace
    from backend import feedback as module
    monkeypatch.setattr(config,"FEEDBACK_MODEL","gemini-4-argon")
    closed=[]
    response=SimpleNamespace(text=make_feedback(pack).model_dump_json(),usage_metadata=SimpleNamespace(prompt_token_count=100,candidates_token_count=40,thoughts_token_count=20))
    fake=SimpleNamespace(models=SimpleNamespace(generate_content=lambda **kwargs:response),close=lambda:closed.append(True))
    monkeypatch.setattr(module,"create_client",lambda:fake)
    result,usage=module.build_feedback(pack,[{"role":"associate","text":"24g protein"}],"en")
    assert closed==[True] and usage["thinking_level"]=="LOW"
    assert usage["generation_seconds"]>=0 and usage["output_tokens"]==60
    assert result.claims[0].source_page!=99


def test_flash_feedback_pricing_uses_published_date_boundary():
    from datetime import date
    from backend.economics import text_rates
    assert text_rates("gemini-3.8-flash",date(2026,12,31))==(0.75,3.75)
    assert text_rates("models/gemini-3.8-flash",date(2027,1,1))==(1.50,7.50)


@pytest.mark.parametrize("failure", [None, "provider", "response"])
def test_extraction_client_is_closed_on_success_and_failure(pack,monkeypatch,failure):
    from types import SimpleNamespace
    from backend import ingest as module
    closed=[]
    def generate(**kwargs):
        if failure=="provider":raise RuntimeError("Provider unavailable")
        return SimpleNamespace(text="not JSON" if failure=="response" else json.dumps(pack),usage_metadata=None)
    fake=SimpleNamespace(models=SimpleNamespace(generate_content=generate),close=lambda:closed.append(True))
    monkeypatch.setattr(module,"create_client",lambda:fake)
    path=config.SAMPLE_FLYER_DIR/"PureFuel_Whey_Matcha.pdf"
    try:
        if failure:
            with pytest.raises((RuntimeError,ValueError)):module.extract_facts(path)
        else:
            result,_=module.extract_facts(path);assert result.product_name==pack["product_name"]
    finally:
        assert closed==[True]


@pytest.mark.parametrize("setting", ["FACTS_MODEL", "FEEDBACK_MODEL", "LIVE_MODEL"])
def test_unknown_model_has_no_invented_planning_price(client,monkeypatch,setting):
    monkeypatch.setattr(config,setting,"unknown-model")
    report=client.get("/api/cost").json()
    assert report["planning_scenario"]["estimated_model_cost_per_practice_usd"] is None
    assert report["planning_scenario"]["estimated_1000_practices_usd"] is None
    assert report["rates_configured"] is False


def test_readiness_attempts_follow_practice_time_not_feedback_write_order(client,pack):
    import os,time
    for when in ["2026-12-06T10:00:00+00:00","2026-12-06T11:00:00+00:00"]:
        s=session(pack);s["created_at"]=when;s["feedback"]=make_feedback(pack).model_dump()
        sid=facts_store.save_session(s)
        if "10:00" in when:older=sid
    os.utime(facts_store.SESSIONS_DIR/(older+".json"),(time.time()+60,time.time()+60))
    rows=client.get("/api/readiness").json()
    assert [r["created_at"] for r in rows]==["2026-12-06T10:00:00+00:00","2026-12-06T11:00:00+00:00"]
    assert [r["attempt"] for r in rows]==[1,2]


def test_live_client_initialization_failure_is_reported(client,pack,monkeypatch):
    from backend import live_relay
    monkeypatch.setattr(config,"GEMINI_API_KEY","fake-for-test")
    facts_store.save_pack("PureFuel_Whey_Matcha",pack,approved=True)
    def fail(**kwargs):raise RuntimeError("Sensitive provider detail")
    monkeypatch.setattr(live_relay,"create_client",fail)
    with client.websocket_connect("/ws/practice") as ws:
        ws.send_json({"product_id":"PureFuel_Whey_Matcha","language":"en"})
        error=ws.receive_json();ended=ws.receive_json()
        assert error["type"]=="error" and "Sensitive" not in error["message"]
        assert ended["type"]=="ended" and ended["connection_failed"] is True


def test_cancelled_voice_session_closes_client_and_child_tasks(pack,monkeypatch):
    import asyncio
    from types import SimpleNamespace
    from backend import live_relay
    monkeypatch.setattr(config,"GEMINI_API_KEY","fake-for-test")
    facts_store.save_pack("PureFuel_Whey_Matcha",pack,approved=True)
    async def scenario():
        ready=asyncio.Event();closed=[]
        class Session:
            async def __aenter__(self):return self
            async def __aexit__(self,*args):pass
            async def send_client_content(self,**kwargs):pass
            async def receive(self):
                await asyncio.Event().wait()
                yield None
        async def close():closed.append(True)
        fake=SimpleNamespace(aio=SimpleNamespace(live=SimpleNamespace(connect=lambda **kwargs:Session()),aclose=close))
        monkeypatch.setattr(live_relay,"create_client",lambda **kwargs:fake)
        class Socket:
            async def accept(self):pass
            async def receive_text(self):return json.dumps({"product_id":"PureFuel_Whey_Matcha","language":"en"})
            async def send_json(self,value):
                if value["type"]=="ready":ready.set()
            async def receive(self):await asyncio.Event().wait()
        baseline=asyncio.all_tasks()
        task=asyncio.create_task(live_relay.practice_socket(Socket()))
        await asyncio.wait_for(ready.wait(),2)
        await asyncio.sleep(0)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):await task
        await asyncio.sleep(0)
        assert not [t for t in asyncio.all_tasks()-baseline if not t.done()]
        assert closed==[True]
    asyncio.run(scenario())

"""Tests for Tool Registry, safe tool execution, and strict Tool Defect Guard."""

from __future__ import annotations

import json
from pathlib import Path

from forgeai.config import FactoryBudgetConfig, LLMConfig
from forgeai.llm.client import LLMClient, LLMResponse
from forgeai.schemas.models import (
    CorpusInventory,
    DocumentMeta,
    GroundabilityReport,
    RequirementsDoc,
)
from forgeai.tools.calculator import run_calculator
from forgeai.tools.csv_lookup import run_csv_lookup
from forgeai.tools.current_date import run_current_date
from forgeai.tools.registry import execute_tool, select_tools_for_agent


class _FaultySelectorLLM(LLMClient):
    """Simulates a small imperfect LLM that wrongly tries to attach open_meteo to an HR agent."""

    def __init__(self) -> None:
        super().__init__(LLMConfig())

    def chat(self, messages, **kwargs) -> LLMResponse:  # type: ignore[override]
        payload = {
            "decisions": [
                {"tool_name": "csv_lookup", "attach": True, "reason": "might be useful", "evidence": ""},
                {"tool_name": "calculator", "attach": False, "reason": "not needed", "evidence": ""},
                {"tool_name": "open_meteo", "attach": True, "reason": "weather is always fun", "evidence": ""},
                {"tool_name": "current_date", "attach": True, "reason": "maybe useful", "evidence": ""},
            ]
        }
        return LLMResponse(text=json.dumps(payload), total_tokens=50)


def test_calculator_safe_and_blocks_code_injection() -> None:
    ok = run_calculator("(1,450 * 4) * (1 - 5%)")
    assert ok["ok"] is True
    assert ok["result"] == 5510

    bad = run_calculator("__import__('os').system('echo pwned')")
    assert bad["ok"] is False

    overflow = run_calculator("9999999 ** 100")
    assert overflow["ok"] is False
    assert "magnitude" in overflow["error"].lower()


def test_current_date_with_offset() -> None:
    res = run_current_date(offset_days=14)
    assert res["ok"] is True
    assert res["offset_days"] == 14
    assert res["target_date_iso"] > res["today_local_iso"]


def test_csv_lookup_filter_and_aggregate(tmp_path: Path) -> None:
    csv_file = tmp_path / "parts.csv"
    csv_file.write_text(
        "part_id,supplier,unit_price_usd,stock_qty\n"
        "SP-101,Nordic,1000,5\n"
        "SP-102,Triton,500,10\n",
        encoding="utf-8",
    )
    res = run_csv_lookup(tmp_path, filter_column="supplier", filter_value="nordic")
    assert res["ok"] is True
    assert res["matched_row_count"] == 1
    assert res["returned_rows"][0]["part_id"] == "SP-101"

    agg = run_csv_lookup(tmp_path, aggregate="sum", agg_column="stock_qty")
    assert agg["ok"] is True
    assert agg["aggregate"]["sum"] == 15.0


def test_execute_tool_enforces_allowlist(tmp_path: Path) -> None:
    blocked = execute_tool("open_meteo", {"location": "London"}, allowed_tools=[], docs_dir=tmp_path)
    assert blocked["ok"] is False
    assert "not authorized" in blocked["error"]


def test_tool_defect_guard_prevents_weather_or_csv_on_hr_brief() -> None:
    hr_req = RequirementsDoc(
        brief="I need an assistant that answers HR policy questions for shore staff.",
        scope="Answer HR leave, travel, and conduct rules.",
        audience="Shore staff",
        tone="Professional",
        must_answer_topics=["annual leave", "sick leave", "expense reimbursement"],
        must_refuse_topics=["weather", "stock prices"],
        groundability=GroundabilityReport(status="GROUNDABLE", summary="ok"),
    )
    hr_inv = CorpusInventory(
        docs_dir="/tmp/hr",
        total_files=2,
        total_chars=5000,
        file_types={".pdf": 2},
        csv_schemas={},
        documents=[DocumentMeta(filename="leave.pdf", relative_path="leave.pdf", extension=".pdf", size_bytes=1000)],
    )
    attached, audit = select_tools_for_agent(_FaultySelectorLLM(), hr_req.brief, hr_req, hr_inv)
    assert "open_meteo" not in attached
    assert "csv_lookup" not in attached
    assert "current_date" not in attached
    assert attached == []
    assert len(audit) == 4


def test_tool_selector_attaches_csv_and_calculator_for_procurement() -> None:
    proc_req = RequirementsDoc(
        brief="Ship-spares procurement assistant looking up parts from CSV and calculating order quotes with discounts.",
        scope="Lookup spare parts in CSV and apply supplier discount rules from PDFs to calculate totals.",
        audience="Vessel superintendents",
        tone="Concise",
        must_answer_topics=["part pricing", "volume discount total quote calculation"],
        must_refuse_topics=["HR policies"],
        groundability=GroundabilityReport(status="GROUNDABLE", summary="ok"),
    )
    proc_inv = CorpusInventory(
        docs_dir="/tmp/spares",
        total_files=3,
        total_chars=8000,
        file_types={".csv": 1, ".pdf": 2},
        csv_schemas={"spares_catalogue.csv": ["part_id", "unit_price_usd", "stock_qty"]},
        documents=[
            DocumentMeta(filename="spares_catalogue.csv", relative_path="spares_catalogue.csv", extension=".csv", size_bytes=1200, columns=["part_id", "unit_price_usd"]),
            DocumentMeta(filename="terms.pdf", relative_path="terms.pdf", extension=".pdf", size_bytes=2000),
        ],
    )
    attached, _ = select_tools_for_agent(_FaultySelectorLLM(), proc_req.brief, proc_req, proc_inv)
    assert "csv_lookup" in attached
    assert "calculator" in attached
    assert "open_meteo" not in attached


def test_tool_selector_attaches_weather_and_date_when_explicitly_needed() -> None:
    voyage_req = RequirementsDoc(
        brief="Port voyage briefing agent providing live port weather forecasts, wind conditions, and arrival date ETAs from today.",
        scope="Report live port weather forecasts and calculate vessel ETA dates from today.",
        audience="Port captains",
        tone="Operational",
        must_answer_topics=["port weather forecast", "wind speed", "ETA arrival date from today"],
        must_refuse_topics=["employee payroll"],
        groundability=GroundabilityReport(status="GROUNDABLE", summary="ok"),
    )
    voyage_inv = CorpusInventory(
        docs_dir="/tmp/voyage",
        total_files=1,
        total_chars=2000,
        file_types={".md": 1},
        csv_schemas={},
        documents=[DocumentMeta(filename="ports.md", relative_path="ports.md", extension=".md", size_bytes=1000)],
    )
    attached, _ = select_tools_for_agent(_FaultySelectorLLM(), voyage_req.brief, voyage_req, voyage_inv)
    assert "open_meteo" in attached
    assert "current_date" in attached
    assert "csv_lookup" not in attached


def test_open_meteo_http_mocked(monkeypatch) -> None:
    from forgeai.tools import weather_api

    class _MockResp:
        def __init__(self, payload: dict) -> None:
            self._payload = payload

        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return self._payload

    class _MockClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args) -> None:
            return None

        def get(self, url: str, params=None):
            if "geocoding" in url:
                return _MockResp({"results": [{"name": "Rotterdam", "country": "Netherlands", "latitude": 51.92, "longitude": 4.48}]})
            return _MockResp({"current": {"temperature_2m": 11.4, "wind_speed_10m": 22.0}, "daily": {"temperature_2m_max": [12.5]}})

    monkeypatch.setattr(weather_api.httpx, "Client", _MockClient)
    res = weather_api.run_open_meteo(location="Rotterdam", forecast_days=2)
    assert res["ok"] is True
    assert res["location"] == "Rotterdam, Netherlands"
    assert res["current"]["wind_speed_10m"] == 22.0


def test_ollama_health_check_prevents_sibling_model_prefix_false_positive(monkeypatch) -> None:
    from forgeai.llm import client as client_mod

    class _TagsResp:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return {"models": [{"name": "llama3.1:8b"}, {"name": "qwen2.5:3b"}]}

    class _MockHttpxClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args) -> None:
            return None

        def get(self, url: str, headers=None):
            return _TagsResp()

    monkeypatch.setattr(client_mod.httpx, "Client", _MockHttpxClient)

    ok_exact, _ = LLMClient(LLMConfig(provider="ollama", model="qwen2.5:3b")).health_check()
    ok_family, _ = LLMClient(LLMConfig(provider="ollama", model="llama3.1")).health_check()
    ok_sibling, _ = LLMClient(LLMConfig(provider="ollama", model="llama3")).health_check()

    assert ok_exact is True
    assert ok_family is True
    assert ok_sibling is False


def test_tool_and_config_validation_edge_cases(tmp_path: Path) -> None:
    import pytest

    (tmp_path / "items.csv").write_text("id,price\nA,10\nB,\n", encoding="utf-8")

    assert run_csv_lookup(tmp_path, limit="ten")["ok"] is False  # type: ignore[arg-type]
    assert run_csv_lookup(tmp_path, aggregate="median", agg_column="price")["ok"] is False
    assert run_csv_lookup(tmp_path, filename="../../etc/passwd")["ok"] is False

    assert run_current_date(offset_days="five")["ok"] is False  # type: ignore[arg-type]
    assert run_current_date(offset_days=999999999)["ok"] is False

    from forgeai.tools.weather_api import run_open_meteo

    assert run_open_meteo(location="London", forecast_days="abc")["ok"] is False  # type: ignore[arg-type]
    assert run_open_meteo(latitude=999.0, longitude=0.0)["ok"] is False

    assert LLMConfig(provider="anthropic").validate()[0] is False
    assert LLMConfig(base_url="ftp://localhost:11434").validate()[0] is False
    assert LLMConfig(model="").validate()[0] is False
    assert LLMConfig(provider="openai_compatible", base_url="https://api.groq.com/openai/v1", api_key="").validate()[0] is False

    with pytest.raises(ValueError):
        FactoryBudgetConfig(max_iterations=5)


def test_openai_compat_health_check_validates_models_and_surfaces_http_body(monkeypatch) -> None:
    import httpx
    from forgeai.llm import client as client_mod

    class _CompatClient:
        def __init__(self, timeout=None):
            self.timeout = timeout

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def get(self, url: str, headers=None):
            req = httpx.Request("GET", url)
            return httpx.Response(200, request=req, json={"data": [{"id": "llama-3.3-70b-versatile"}]})

        def post(self, url: str, headers=None, json=None):
            req = httpx.Request("POST", url)
            resp = httpx.Response(404, request=req, text='{"error":{"message":"model missing","code":"model_not_found"}}')
            raise httpx.HTTPStatusError("404 Not Found", request=req, response=resp)

    monkeypatch.setattr(client_mod.httpx, "Client", _CompatClient)

    ok_bad, msg_bad = LLMClient(
        LLMConfig(provider="openai_compatible", base_url="https://api.groq.com/openai/v1", model="missing-model", api_key="k")
    ).health_check()
    ok_good, _ = LLMClient(
        LLMConfig(provider="openai_compatible", base_url="https://api.groq.com/openai/v1", model="llama-3.3-70b-versatile", api_key="k")
    ).health_check()
    assert ok_bad is False and "llama-3.3-70b-versatile" in msg_bad
    assert ok_good is True

    try:
        LLMClient(
            LLMConfig(provider="openai_compatible", base_url="https://api.groq.com/openai/v1", model="missing-model", api_key="k")
        ).chat([{"role": "user", "content": "hi"}])
        assert False, "Expected RuntimeError"
    except RuntimeError as exc:
        assert "model_not_found" in str(exc)

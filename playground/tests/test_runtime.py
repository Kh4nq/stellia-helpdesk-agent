from dataclasses import replace
import subprocess
from unittest.mock import Mock

import pytest

from playground import runtime, scenarios


@pytest.fixture(autouse=True)
def no_live(monkeypatch):
    def blocked(*args, **kwargs):
        pytest.fail("Offline test attempted an HTTP connection")
    monkeypatch.setattr(runtime.llm, "HTTPSConnection", blocked)


@pytest.mark.parametrize("case", scenarios.CASES, ids=lambda c: c.name)
def test_scenario(case):
    outcome = scenarios.check(case)
    assert outcome.status == "Pass"
    assert outcome.run.result.mode == ("scripted" if case.script else "offline")
    assert outcome.milliseconds >= 0
    assert outcome.run.result.turns <= case.budget


def test_scenario_fail_and_error_are_distinct(monkeypatch):
    case = scenarios.CASES[0]
    assert scenarios.check(replace(case, stop="wrong")).status == "Fail"
    monkeypatch.setattr(scenarios, "execute", Mock(side_effect=RuntimeError("private")))
    failure = scenarios.check(case)
    assert failure.status == "Error"
    assert "private" not in repr(failure)


def test_configuration_fails_closed(monkeypatch):
    monkeypatch.setattr(runtime.llm, "load_config", lambda: None)
    monkeypatch.setenv("LLM_MODEL", runtime.MODEL)
    monkeypatch.setenv("LLM_API_KEY", "dummy")
    monkeypatch.setenv("LLM_BASE_URL", "https://example.invalid")
    with pytest.raises(ValueError):
        runtime.execute("Any Star tickets?", 2, live_confirmed=True)
    monkeypatch.setenv("LLM_BASE_URL", "https://openrouter.ai/api/v1")
    assert runtime.configured()
    monkeypatch.setenv("LLM_API_KEY", "")
    assert not runtime.configured()


def test_suite_timeout_and_duplicate_guard(monkeypatch):
    command = Mock(side_effect=subprocess.TimeoutExpired("pytest", 90))
    monkeypatch.setattr(runtime.subprocess, "run", command)
    with runtime._suite_lock:
        assert runtime.regression().status == "Busy"
        command.assert_not_called()
    monkeypatch.setenv("LLM_API_KEY", "dummy")
    assert runtime.regression().status == "Error"
    params = command.call_args.kwargs
    assert params["timeout"] == 90 and params["shell"] is False
    assert "LLM_API_KEY" not in params["env"]
    assert command.call_args.args[0][-1] == "tests"


def test_suite_failure_excludes_arbitrary_output(monkeypatch):
    proc = subprocess.CompletedProcess([], 1, "F. [100%]\\nprivate output\\n1 failed, 1 passed in 0.2s", "private")
    monkeypatch.setattr(runtime.subprocess, "run", lambda *a, **k: proc)
    result = runtime.regression()
    assert result.status == "Fail" and result.counts == {"passed": 1, "failed": 1}
    assert "private" not in result.output

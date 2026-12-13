"""Server-side execution, with no Streamlit dependency."""
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from threading import Lock
from time import perf_counter

from helpdesk import llm
from helpdesk.agent import Result, run_agent
from helpdesk.fake import fake_chat

ROOT = Path(__file__).resolve().parents[1]
MODEL = "openai/gpt-4o-mini"
_suite_lock = Lock()


def configured() -> bool:
    """Only expose readiness for the approved endpoint and model."""
    try:
        llm.load_config()
    except (OSError, ValueError):
        return False
    return (
        os.getenv("LLM_BASE_URL", "").rstrip("/") == "https://openrouter.ai/api/v1"
        and os.getenv("LLM_MODEL") == MODEL
        and bool(os.getenv("LLM_API_KEY", "").strip())
    )


@dataclass
class Run:
    result: Result
    budget: int
    model: str
    milliseconds: float


def execute(question: str, budget: int, *, live_confirmed=False, script=None) -> Run:
    if live_confirmed:
        if not configured() or script is not None:
            raise ValueError("Invalid live configuration")
        chat, model = llm.chat, MODEL
    else:
        chat, model = (fake_chat, "Stellia Fake") if script is None else (script, "Scripted")
    start = perf_counter()
    result = run_agent(question, budget=budget, chat=chat)
    return Run(result, budget, model, (perf_counter() - start) * 1000)


@dataclass
class Suite:
    status: str
    counts: dict
    output: str
    seconds: float


def regression() -> Suite:
    """Run only the original tests, never the UI tests that exercise this control."""
    if not _suite_lock.acquire(blocking=False):
        return Suite("Busy", {}, "Another regression run is in progress.", 0)
    start = perf_counter()
    try:
        env = {k: v for k, v in os.environ.items()
               if not k.upper().startswith(("LLM_", "PYTEST_", "OPENROUTER_", "OPENAI_"))}
        env["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "--tb=no", "--disable-warnings", "tests"],
            cwd=ROOT, env=env, capture_output=True, text=True, errors="replace",
            timeout=90, shell=False,
        )
        # Only publish pytest progress and aggregate counts, never stderr or test locals.
        lines = proc.stdout.splitlines()
        summary = lines[-1] if lines else ""
        counts = {k: int(n) for n, k in re.findall(
            r"(\d+) (passed|failed|skipped|errors?|xfailed|xpassed)\b", summary
        )}
        safe = [s for s in lines if re.fullmatch(r"[.FsExX \[\]\d%]+", s)]
        if re.fullmatch(r"[\d .,=]+(?:passed|failed|skipped|errors?|xfailed|xpassed)(?:, \d+ \w+)* in [\d.]+s", summary):
            safe.append(summary)
        status = {0: "Pass", 1: "Fail"}.get(proc.returncode, "Error")
        output = "\n".join(safe) or f"pytest exited with code {proc.returncode}. Check locally."
    except subprocess.TimeoutExpired:
        status, counts, output = "Error", {}, "pytest timed out after 90 seconds."
    except OSError:
        status, counts, output = "Error", {}, "Could not start pytest."
    finally:
        _suite_lock.release()
    return Suite(status, counts, output, perf_counter() - start)

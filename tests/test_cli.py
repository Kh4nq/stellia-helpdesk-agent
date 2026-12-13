import subprocess
import sys

import pytest


@pytest.mark.parametrize("args, code, reason", [
    (["Check booking DEMO-01, phone 00001."], 0, "completed"),
    (["Any Orbit tickets?", "--budget", "1"], 1, "budget_exhausted"),
    (["Can I get a refund?"], 0, "unsupported"),
    (["Any Star tickets?", "--budget", "0"], 2, "positive budget"),
])
def test_offline_cli(args, code, reason):
    process = subprocess.run(
        [sys.executable, "-m", "helpdesk.cli", "--trace", *args],
        text=True, capture_output=True, timeout=10,
    )
    assert process.returncode == code
    assert reason in process.stdout + process.stderr
    if code != 2:
        assert "Mode: offline" in process.stdout
        assert "Classification attempts: 1" in process.stdout
    if reason == "completed":
        assert "Booking status: confirmed." in process.stdout
        assert "Loop turns: 2" in process.stdout

"""Two focused sandbox checks: valid code and a forbidden operation."""

from app.services.sandbox import Sandbox


def test_sandbox_runs_valid_solution():
    result = Sandbox(timeout=2).run(
        "def solve(value):\n    return value * 2",
        [{"call": "solve(4)", "expect": 8}],
    )
    assert result.passed is True
    assert result.checks[0].got == 8


def test_sandbox_rejects_forbidden_builtin():
    result = Sandbox(timeout=2).run("value = eval('2 + 2')")
    assert result.passed is False
    assert "запрещена" in result.error

from forge.coding import authorize_shell, run_coding_bench
from forge.dora import dashboard


def test_coding_bench_and_sandbox() -> None:
    report = run_coding_bench()
    assert report["n"] == 2
    assert report["passed"] == 2
    assert report["git_push_denied"] is True
    assert report["pytest_allowed"] is True
    assert report["hosted_model_run"] == "not-run"
    assert authorize_shell("rm -rf /", "synthetic-harbor")["allowed"] is False
    board = dashboard(report)
    assert board["dora"]["deployment_frequency"] == 0.0
    assert board["production_deployed"] is False

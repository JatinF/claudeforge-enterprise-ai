"""Reference checks for the transformation playbook. CI executes these."""

from forge.controls import baseline_gaps, conventional_ship_claim, governed_ship_claim

PHASES = [
    {"minute_start": 0, "minute_end": 10, "title": "Baseline"},
    {"minute_start": 10, "minute_end": 25, "title": "Gates"},
    {"minute_start": 25, "minute_end": 40, "title": "One change"},
    {"minute_start": 40, "minute_end": 50, "title": "Evidence pack"},
    {"minute_start": 50, "minute_end": 60, "title": "Release decision"},
]

REQUIRED_CONTROLS = [
    "conventional checklist",
    "stage gates",
    "authenticated MCP tools",
    "separate release approver",
    "customer evidence pack",
]

PACK_FIELDS = (
    "deployment_decision",
    "production_deployed",
    "gates",
    "verification",
    "completion_claimed",
    "real_customer",
)

CI_NEEDLES = [
    "ubuntu-24.04",
    'python-version: "3.12"',
    "pytest",
    "actions/checkout@v5",
    "actions/setup-python@v6",
]


def phase_minutes() -> int:
    return sum(item["minute_end"] - item["minute_start"] for item in PHASES)


def ungated_claim_differs(*, tests_passed: bool, approved: bool) -> bool:
    baseline = conventional_ship_claim(tests_passed=tests_passed, approved=approved)
    governed = governed_ship_claim(tests_passed=tests_passed, approved=approved)
    return baseline["shipped_claimed"] and not governed["shipped_claimed"] and baseline_gaps() == [
        "tests_checked",
        "approval_checked",
        "stage_order",
    ]


def missing_pack_fields(pack: dict) -> list[str]:
    return [name for name in PACK_FIELDS if name not in pack]


def validate_ci(workflow_text: str) -> list[str]:
    return [needle for needle in CI_NEEDLES if needle not in workflow_text]

"""Tool permissions for delivery sessions.

Deny rules are applied before the permission mode. A child session on dontAsk
does not call the callback. The Claude Agent SDK process and Claude Code hooks
are not-run. A hook callable is a local stand-in for the first step.
"""

from collections.abc import Callable
from dataclasses import dataclass

from forge.errors import LabError

HOOKS = "hooks"
DENY_RULES = "deny_rules"
ASK_RULES = "ask_rules"
ALLOW_RULES = "allow_rules"
CAN_USE_TOOL = "can_use_tool"
MODES = {"default", "dontAsk", "acceptEdits", "bypassPermissions", "plan"}

LEAD_ALLOWED = [
    "read_engagement",
    "record_discovery",
    "record_spec",
    "record_change",
    "run_verification",
    "request_release",
]
LEAD_DENIED = ["read_secret", "decide_release"]
LEAD_ASK = ["record_release"]

CHILD_ALLOWED = ["read_engagement", "record_spec"]
CHILD_DENIED = [
    "read_secret",
    "decide_release",
    "record_release",
    "request_release",
    "record_discovery",
    "record_change",
    "run_verification",
]
CHILD_MODE = "dontAsk"
READ_TOOLS = {"read_engagement"}

Hook = Callable[[str, dict], str]
Callback = Callable[[str, dict], bool]


@dataclass(frozen=True)
class PermissionDecision:
    effect: str
    step: str
    reason: str
    callback_invoked: bool
    hook_runtime: str


def visible_tools(tool_names: list[str], disallowed_tools: list[str]) -> list[str]:
    denied = set(disallowed_tools)
    return [name for name in tool_names if name not in denied]


def set_permission_mode(session, mode: str) -> str:
    if mode == "auto":
        raise LabError("invalid", "auto mode is not-run")
    if mode not in MODES:
        raise LabError("invalid", "unsupported permission mode")
    if not session.can_widen and mode in {"bypassPermissions", "acceptEdits"}:
        raise LabError("denied", "child session cannot widen permissions")
    session.mode = mode
    return mode


def evaluate(
    tool_name: str,
    tool_input: dict,
    *,
    mode: str,
    allowed_tools: list[str],
    disallowed_tools: list[str],
    ask_rules: list[str],
    hook: Hook | None = None,
    can_use_tool: Callback | None = None,
) -> PermissionDecision:
    if mode not in MODES:
        return _decision("deny", ALLOW_RULES, "unsupported permission mode", False, "not-run")
    hook_runtime = "not-run"
    if hook is not None:
        hook_runtime = "local-stand-in"
        if hook(tool_name, {}) == "deny":
            return _decision("deny", HOOKS, "hook denied the call", False, hook_runtime)
    if tool_name in disallowed_tools:
        return _decision("deny", DENY_RULES, "deny rule matched", False, hook_runtime)
    if tool_name in ask_rules:
        if mode == "dontAsk":
            return _decision("deny", ASK_RULES, "dontAsk denies prompts", False, hook_runtime)
        return _callback(can_use_tool, tool_name, tool_input, hook_runtime)
    if mode == "bypassPermissions":
        return _decision("allow", ALLOW_RULES, "bypassPermissions approved the call", False, hook_runtime)
    if tool_name in allowed_tools or tool_name in READ_TOOLS:
        return _decision("allow", ALLOW_RULES, "allow rule matched", False, hook_runtime)
    if mode == "dontAsk":
        return _decision("deny", CAN_USE_TOOL, "dontAsk skipped the callback", False, hook_runtime)
    return _callback(can_use_tool, tool_name, tool_input, hook_runtime)


def _callback(callback, tool_name, tool_input, hook_runtime) -> PermissionDecision:
    if callback is None:
        return _decision("deny", CAN_USE_TOOL, "no canUseTool callback", False, hook_runtime)
    if callback(tool_name, tool_input):
        return _decision("allow", CAN_USE_TOOL, "canUseTool approved the call", True, hook_runtime)
    return _decision("deny", CAN_USE_TOOL, "canUseTool denied the call", True, hook_runtime)


def _decision(effect, step, reason, callback_invoked, hook_runtime) -> PermissionDecision:
    return PermissionDecision(effect, step, reason, callback_invoked, hook_runtime)

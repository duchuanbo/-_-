from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from types import MappingProxyType
from typing import Any, Mapping


class ToolKind(str, Enum):
    READ_ONLY = "read_only"
    PHYSICAL_PROPOSAL = "physical_proposal"
    PHYSICAL_COMMIT = "physical_commit"
    EMBODIED_OUTPUT = "embodied_output"
    SAFETY_CONTROL = "safety_control"
    CRITICAL_STOP = "critical_stop"
    CRITICAL_REARM = "critical_rearm"


def freeze_value(value: Any) -> Any:
    if isinstance(value, Mapping):
        return MappingProxyType({key: freeze_value(item) for key, item in value.items()})
    if isinstance(value, list):
        return tuple(freeze_value(item) for item in value)
    if isinstance(value, tuple):
        return tuple(freeze_value(item) for item in value)
    return value


@dataclass(frozen=True)
class ApprovalPolicy:
    requires_approval: bool
    reason: str = ""


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    parameters: Mapping[str, Any]
    kind: ToolKind
    approval_policy: ApprovalPolicy
    timeout_ms: int
    idempotency_key_fields: tuple[str, ...] = ()
    allowed_callers: tuple[str, ...] = ("agent",)
    handler: str = ""

    def __post_init__(self):
        object.__setattr__(self, "parameters", freeze_value(self.parameters))
        if not isinstance(self.kind, ToolKind):
            object.__setattr__(self, "kind", ToolKind(self.kind))

"""Estado de prontidão da aplicação."""

from dataclasses import dataclass
from typing import Literal

NotReadyReason = Literal["starting", "ollama_unavailable", "model_missing", "indexing_failed"]


@dataclass(frozen=True, slots=True)
class ReadinessSnapshot:
    status: Literal["ready", "not_ready"]
    reason: NotReadyReason | None = None
    message: str | None = None
    command: str | None = None


class Readiness:
    def __init__(self) -> None:
        self.current = ReadinessSnapshot("not_ready", "starting", "A aplicação está iniciando.")

    def mark_ready(self) -> None:
        self.current = ReadinessSnapshot("ready")

    def mark_not_ready(
        self, reason: NotReadyReason, message: str, command: str | None = None
    ) -> None:
        self.current = ReadinessSnapshot("not_ready", reason, message, command)

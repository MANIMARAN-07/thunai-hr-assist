from __future__ import annotations

from dataclasses import dataclass, field

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage

SYSTEM_CONTEXT = SystemMessage(
    content=(
        "You are Thunai-HR Assist, an HR Policy Assistant that answers employee "
        "questions strictly from the retrieved HR policy chunks with citations."
    )
)


@dataclass
class PolicyConversationMemory:

    max_turns: int = 6
    messages: list[BaseMessage] = field(default_factory=lambda: [SYSTEM_CONTEXT])

    def add_user(self, text: str) -> None:
        self.messages.append(HumanMessage(content=text))
        self._trim()

    def add_ai(self, text: str) -> None:
        self.messages.append(AIMessage(content=text))
        self._trim()

    def clear(self) -> None:
        self.messages = [SYSTEM_CONTEXT]

    def _trim(self) -> None:
        keep_count = self.max_turns * 2
        if len(self.messages) - 1 > keep_count:
            self.messages = [self.messages[0], *self.messages[-keep_count:]]

    def recent_summary(self, limit: int = 4) -> str:
        history = [m for m in self.messages if not isinstance(m, SystemMessage)][-limit:]
        if not history:
            return "(No prior conversation.)"
        lines = []
        for msg in history:
            role = "User" if isinstance(msg, HumanMessage) else "Assistant"
            lines.append(f"{role}: {msg.content}")
        return "\n".join(lines)

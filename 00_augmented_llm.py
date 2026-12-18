"""Building Block: Augmented LLM for Frosty Scoop Customer Care.

Uses:
1. Retrieval - Policy lookup (`retrieve_policy`)
2. Tools     - Order status (`lookup_order`) & flavor check (`check_flavor_info`)
3. Memory    - Rolling conversation history across turns
"""

from dataclasses import dataclass, field
from typing import List

from shared_shop import (
    check_flavor_info,
    generate_text,
    lookup_order,
    retrieve_policy,
)


@dataclass
class ConversationMemory:
    messages: List[dict] = field(default_factory=list)
    max_turns: int = 6

    def add(self, role: str, content: str) -> None:
        self.messages.append({"role": role, "content": content})
        if len(self.messages) > self.max_turns * 2:
            self.messages = self.messages[-(self.max_turns * 2) :]

    def render(self) -> str:
        if not self.messages:
            return "(no prior messages)"
        return "\n".join(f"{m['role'].upper()}: {m['content']}" for m in self.messages)


class FrostyScoopAgent:
    def __init__(self) -> None:
        self.memory = ConversationMemory()
        self.tools = [lookup_order, check_flavor_info]

    def ask(self, user_message: str) -> str:
        policies = retrieve_policy(user_message)
        policy_block = "\n".join(f"- {p}" for p in policies) if policies else "(none)"

        system_prompt = (
            "You are a warm, helpful customer care agent for Frosty Scoop ice cream shop. "
            "Use the retrieved policies and available tools to answer accurately."
        )
        prompt = (
            f"Conversation Memory:\n{self.memory.render()}\n\n"
            f"Retrieved Shop Policies:\n{policy_block}\n\n"
            f"Customer: {user_message}"
        )
        reply = generate_text(prompt=prompt, system=system_prompt, tools=self.tools)
        self.memory.add("customer", user_message)
        self.memory.add("assistant", reply)
        return reply


if __name__ == "__main__":
    agent = FrostyScoopAgent()
    q1 = "Where is my order FS-101, and is Mango Sorbet vegan?"
    print(f"Customer: {q1}\nAgent: {agent.ask(q1)}\n")

    q2 = "If that order arrived melted, what are my options?"
    print(f"Customer: {q2}\nAgent: {agent.ask(q2)}")

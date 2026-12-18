"""Workflow 2: Routing for Frosty Scoop Customer Care.

Classifies incoming customer messages and routes each to a specialized prompt & model tier.
"""

from typing import Literal

from pydantic import BaseModel, Field

from shared_shop import (
    DEFAULT_FAST_MODEL,
    DEFAULT_SMART_MODEL,
    SHOP_POLICIES,
    generate_structured,
    generate_text,
)


class CustomerRoute(BaseModel):
    category: Literal["menu_allergen", "order_issue", "catering"] = Field(
        description="Best-matching customer care queue."
    )
    complexity: Literal["simple", "complex"] = Field(
        description="Simple FAQ vs. multi-step/sensitive request."
    )
    reasoning: str


PROMPTS = {
    "menu_allergen": (
        "You are a Frosty Scoop allergen & menu specialist. "
        "Be careful and clear about dairy and tree-nut allergens."
    ),
    "order_issue": (
        "You are a Frosty Scoop order recovery specialist. "
        "Empathize, ask for Order ID if missing, and cite the 2-hour melted delivery policy."
    ),
    "catering": (
        "You are a Frosty Scoop events & catering planner. "
        "Mention the 48-hour notice rule for 4L bulk tubs and suggest practical next steps."
    ),
}


def handle_message(customer_message: str) -> dict:
    decision = generate_structured(
        prompt=f"Classify this ice cream shop customer message:\n\n{customer_message}",
        schema=CustomerRoute,
        system="Route each customer message to the correct Frosty Scoop support queue.",
        model=DEFAULT_FAST_MODEL,
    )

    model_used = DEFAULT_SMART_MODEL if decision.complexity == "complex" else DEFAULT_FAST_MODEL
    policy_text = "\n".join(f"- {p}" for p in SHOP_POLICIES)

    reply = generate_text(
        prompt=f"Shop Policies:\n{policy_text}\n\nCustomer: {customer_message}",
        system=PROMPTS[decision.category],
        model=model_used,
    )
    return {
        "route": decision.category,
        "complexity": decision.complexity,
        "model": model_used,
        "reply": reply,
    }


if __name__ == "__main__":
    queries = [
        "Does your Roasted Pistachio contain nuts or dairy?",
        "My delivery arrived completely melted 30 minutes ago! Can I get a refund?",
        "We need 4L tubs for 60 guests at a college farewell next Saturday—how should we plan flavors and cones?",
    ]
    for q in queries:
        print(f"=== Customer: {q} ===")
        res = handle_message(q)
        print(f"[Route: {res['route']} | Complexity: {res['complexity']} | Model: {res['model']}]")
        print(res["reply"], "\n")

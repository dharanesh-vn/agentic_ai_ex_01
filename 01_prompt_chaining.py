"""Workflow 1: Prompt Chaining for Frosty Scoop Promo Messages.

Step 1: Draft English promo for a flavor
Gate:   Programmatically check shop name + word count
Step 2: Translate approved promo into Tamil for local customers
"""

from typing import Tuple

from shared_shop import generate_text


def gate_check_promo(text: str, shop_name: str = "Frosty Scoop") -> Tuple[bool, str]:
    words = text.strip().split()
    if len(words) < 12:
        return False, "Promo too short (needs at least 12 words)."
    if shop_name.lower() not in text.lower():
        return False, f"Promo is missing shop name '{shop_name}'."
    return True, "Gate passed."


def run_promo_chain(flavor: str, offer: str, target_language: str = "Tamil") -> dict:
    draft = generate_text(
        prompt=(
            f"Write a cheerful 2-sentence promotional message for Frosty Scoop "
            f"featuring '{flavor}' with this offer: {offer}."
        ),
        system="You write appetizing, concise social promos for an ice cream shop.",
    )

    passed, reason = gate_check_promo(draft)
    if not passed:
        return {"status": "halted_at_gate", "reason": reason, "english": draft, "translated": None}

    translated = generate_text(
        prompt=(
            f"Translate this ice cream shop promo into natural {target_language}. "
            f"Return only the translation.\n\n{draft}"
        ),
        system="You are a fluent marketing translator.",
    )
    return {"status": "completed", "reason": reason, "english": draft, "translated": translated}


if __name__ == "__main__":
    out = run_promo_chain(
        flavor="Mango Sorbet",
        offer="Buy 1 scoop, get 1 mini scoop free this weekend",
        target_language="Tamil",
    )
    print(f"Status: {out['status']} ({out['reason']})\n")
    print(f"Step 1 (English):\n{out['english']}\n")
    if out["translated"]:
        print(f"Step 2 (Tamil):\n{out['translated']}")

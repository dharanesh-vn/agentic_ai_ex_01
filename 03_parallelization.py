"""Workflow 3: Parallelization for Frosty Scoop.

1. Sectioning - Create Instagram caption, counter sign, and staff reminder concurrently.
2. Voting     - 3 independent reviewers vote on whether a promo claim is safe/honest.
"""

import asyncio
from typing import List

from pydantic import BaseModel, Field

from shared_shop import agenerate_structured, agenerate_text


async def create_flavor_launch_kit(flavor: str) -> dict:
    prompts = {
        "instagram_caption": f"Write a fun 2-line Instagram caption for Frosty Scoop's new '{flavor}' flavor.",
        "counter_sign": f"Write a punchy 10-word counter sign tagline for '{flavor}'.",
        "staff_note": f"Write a 2-bullet reminder for staff serving '{flavor}' (mention checking allergens).",
    }
    keys = list(prompts.keys())
    outputs = await asyncio.gather(*(agenerate_text(prompts[k]) for k in keys))
    return dict(zip(keys, outputs))


class PromoVote(BaseModel):
    approved: bool = Field(description="True only if the claim is safe, honest, and appropriate.")
    reason: str


async def review_promo_claim(claim: str) -> dict:
    reviewers = [
        "You are a food-safety reviewer watching for allergen or medical claims.",
        "You are a brand-trust reviewer checking for exaggeration or false guarantees.",
        "You are a general customer-care manager checking tone.",
    ]
    votes: List[PromoVote] = await asyncio.gather(
        *(
            agenerate_structured(
                prompt=f"Evaluate this ice cream promo claim:\n\n{claim}",
                schema=PromoVote,
                system=persona,
            )
            for persona in reviewers
        )
    )
    yes_count = sum(1 for v in votes if v.approved)
    return {
        "passed": yes_count >= 2,
        "score": f"{yes_count}/{len(votes)}",
        "votes": [v.model_dump() for v in votes],
    }


async def main() -> None:
    print("=== Sectioning: Flavor Launch Kit ===")
    kit = await create_flavor_launch_kit("Salted Caramel")
    for k, v in kit.items():
        print(f"\n--- {k.upper()} ---\n{v}")

    print("\n=== Voting: Promo Claim Safety Check ===")
    risky = "Our new ice cream cures headaches and is 100% allergen-free for everyone!"
    verdict = await review_promo_claim(risky)
    print(f"Approved: {verdict['passed']} ({verdict['score']})")
    for i, v in enumerate(verdict["votes"], 1):
        print(f"  Reviewer {i}: approved={v['approved']} — {v['reason']}")


if __name__ == "__main__":
    asyncio.run(main())

"""Workflow 5: Evaluator-Optimizer for Frosty Scoop Customer Care Replies.

Drafts an apology/refund reply for a melted delivery, evaluates it against a strict
rubric, and refines it in a bounded loop until it passes or hits max_iterations.
"""

from typing import Literal

from pydantic import BaseModel, Field

from shared_shop import generate_structured, generate_text


class ReplyEvaluation(BaseModel):
    status: Literal["PASS", "FAIL"]
    feedback: str


def optimize_reply(situation: str, rubric: str, max_iterations: int = 3) -> dict:
    draft = ""
    history = []

    for attempt in range(1, max_iterations + 1):
        if attempt == 1:
            prompt = f"Customer Situation:\n{situation}\n\nRubric:\n{rubric}"
        else:
            prompt = (
                f"Customer Situation:\n{situation}\n\n"
                f"Rubric:\n{rubric}\n\n"
                f"Previous Draft:\n{draft}\n\n"
                f"Critique to Fix:\n{history[-1]['feedback']}\n\n"
                f"Rewrite the reply so it satisfies every single rubric item."
            )

        draft = generate_text(
            prompt=prompt,
            system="You are a customer care representative for Frosty Scoop ice cream shop.",
        )
        evaluation = generate_structured(
            prompt=f"Evaluate this reply against the rubric.\n\nRubric:\n{rubric}\n\nReply:\n{draft}",
            schema=ReplyEvaluation,
            system="You are a strict QA evaluator for customer support replies.",
        )
        history.append({"attempt": attempt, "status": evaluation.status, "feedback": evaluation.feedback})
        if evaluation.status == "PASS":
            break

    return {"final_reply": draft, "history": history}


if __name__ == "__main__":
    situation = "Order FS-101 arrived melted 45 minutes ago; customer is upset."
    rubric = (
        "1. Must apologize sincerely in the first sentence. "
        "2. Must mention Order ID 'FS-101'. "
        "3. Must offer BOTH a free replacement tub OR a full refund (2-hour policy). "
        "4. Must be 60 words or fewer."
    )
    out = optimize_reply(situation, rubric, max_iterations=3)
    for h in out["history"]:
        print(f"Attempt {h['attempt']}: {h['status']} — {h['feedback']}")
    print(f"\nFinal Reply ({len(out['final_reply'].split())} words):\n{out['final_reply']}")

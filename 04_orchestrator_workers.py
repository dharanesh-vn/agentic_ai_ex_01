"""Workflow 4: Orchestrator-Workers for Frosty Scoop Party Catering.

An orchestrator breaks a custom party order request into 2-4 subtasks,
specialist workers handle them concurrently, and a synthesizer builds one final plan.
"""

import asyncio
from typing import List

from pydantic import BaseModel, Field

from shared_shop import agenerate_structured, agenerate_text


class SubTask(BaseModel):
    title: str
    instructions: str


class PartyPlan(BaseModel):
    summary: str
    subtasks: List[SubTask] = Field(min_length=2, max_length=4)


async def plan_ice_cream_party(request: str) -> dict:
    plan = await agenerate_structured(
        prompt=(
            f"Break this Frosty Scoop party catering request into 2 to 4 parallel subtasks "
            f"(e.g., flavor quantities, allergen safety, logistics):\n\n{request}"
        ),
        schema=PartyPlan,
        system="You are the catering manager at Frosty Scoop ice cream shop.",
    )

    async def run_worker(task: SubTask) -> dict:
        out = await agenerate_text(
            prompt=f"Subtask: {task.title}\nInstructions: {task.instructions}",
            system="You are a Frosty Scoop specialist staff member. Be practical and concise.",
        )
        return {"title": task.title, "output": out}

    results = await asyncio.gather(*(run_worker(t) for t in plan.subtasks))

    combined = "\n\n".join(f"## {r['title']}\n{r['output']}" for r in results)
    final_plan = await agenerate_text(
        prompt=(
            f"Customer Request: {request}\n\n"
            f"Merge these specialist notes into one clean customer-ready catering plan:\n\n{combined}"
        ),
        system="You are a friendly Frosty Scoop catering coordinator.",
    )
    return {"plan": plan.model_dump(), "workers": results, "final_plan": final_plan}


if __name__ == "__main__":
    req = "Birthday party for 25 kids (3 are dairy-free, 2 have nut allergies) on Sunday evening."
    output = asyncio.run(plan_ice_cream_party(req))
    print("Planned subtasks:", [t["title"] for t in output["plan"]["subtasks"]])
    print("\n=== Final Catering Plan ===\n")
    print(output["final_plan"])

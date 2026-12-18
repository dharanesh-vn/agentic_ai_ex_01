# AI Systems Engineering for Agentic Workflows Laboratory - Exercise 01
# Frosty Scoop — Ice Cream Shop Customer Care Agent (All 5 Workflows)

All 5 agentic workflow patterns + the foundational Augmented LLM applied to **one single, simple agent**: customer care for **Frosty Scoop**, an ice cream shop.

## Files & What Each Teaches
1. `shared_shop.py` — Shared Gemini client with retry/backoff (`429`/`503`), concurrency cap, mock menu/orders/KB, and helper functions.
2. `00_augmented_llm.py` — **Building Block:** Single LLM call augmented with **retrieval** (shop policies), **tools** (`lookup_order`, `check_flavor_info`), and **memory**.
3. `01_prompt_chaining.py` — **Prompt Chaining:** Draft promo message -> programmatic **gate** (checks shop name + allergen/length rules) -> format SMS + Tamil translation.
4. `02_routing.py` — **Routing:** Classifies customer message (`menu_allergen`, `order_issue`, `catering`) and routes to a specialized prompt and model tier.
5. `03_parallelization.py` — **Parallelization:**
   - *Sectioning:* Generates flavor highlight, social caption, and store reminder concurrently.
   - *Voting:* 3 independent reviewers vote on whether a customer promo claim is safe/accurate.
6. `04_orchestrator_workers.py` — **Orchestrator-Workers:** Breaks a custom birthday ice cream party request into subtasks, runs specialist workers in parallel, and merges the final plan.
7. `05_evaluator_optimizer.py` — **Evaluator-Optimizer:** Drafts an empathetic refund/apology reply for a melted delivery, evaluates it against a strict rubric, and revises in a bounded loop.

## Quickstart (Windows CMD)
```bat
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
notepad .env
```
Then run any script:
```bat
python 00_augmented_llm.py
python 01_prompt_chaining.py
python 02_routing.py
python 03_parallelization.py
python 04_orchestrator_workers.py
python 05_evaluator_optimizer.py
```

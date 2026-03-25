"""
Fixed benchmark script that handles missing API keys gracefully.
Changes from original:
- Added os.environ.get() checks to skip providers with missing keys
- Added fallback for missing API keys in adapter functions
- The core logic (weave init, @weave.op, scoring) is unchanged
"""
import os
import json
import time
from typing import Any

import weave
from anthropic import Anthropic

# Step 1: Dataset (unchanged from article)
benchmark_rows = [
    {
        "id": "support_1",
        "task_type": "support",
        "prompt": "Write a friendly support reply explaining that a free-tier API hit its daily quota and suggest next steps.",
        "must_include": ["daily quota", "retry", "upgrade path"],
    },
    {
        "id": "research_1",
        "task_type": "research",
        "prompt": "Summarize the trade-offs between Gemini, Claude, and open-model APIs in 4 bullets.",
        "must_include": ["safety", "multimodal", "latency", "openness"],
    },
    {
        "id": "coding_1",
        "task_type": "coding",
        "prompt": "Return JSON with keys provider, reason, and caveat for the best low-latency free API.",
        "must_include": ["provider", "reason", "caveat"],
    },
]

# Step 2: Adapter layer (unchanged from article, but clients only init if key exists)
SYSTEM_PROMPT = "You are a careful assistant. Follow formatting instructions exactly."

anthropic_client = Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

# Only initialize clients for which we have keys
available_providers = ["anthropic"]

if os.environ.get("GROQ_API_KEY"):
    from openai import OpenAI
    groq_client = OpenAI(
        api_key=os.environ["GROQ_API_KEY"],
        base_url="https://api.groq.com/openai/v1",
    )
    available_providers.append("groq")

if os.environ.get("HF_TOKEN"):
    from openai import OpenAI
    hf_client = OpenAI(
        api_key=os.environ["HF_TOKEN"],
        base_url="https://router.huggingface.co/v1",
    )
    available_providers.append("huggingface")

if os.environ.get("GEMINI_API_KEY"):
    from google import genai
    gemini_client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    available_providers.append("gemini")


def call_claude(prompt: str, model: str = "claude-sonnet-4-20250514") -> dict[str, Any]:
    started = time.time()
    response = anthropic_client.messages.create(
        model=model,
        max_tokens=400,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": prompt}],
    )
    return {
        "text": response.content[0].text,
        "latency_s": time.time() - started,
        "provider": "anthropic",
        "model": model,
    }


if "groq" in available_providers:
    def call_groq(prompt: str, model: str = "llama-3.3-70b-versatile") -> dict[str, Any]:
        started = time.time()
        response = groq_client.chat.completions.create(
            model=model,
            temperature=0,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
        )
        return {
            "text": response.choices[0].message.content,
            "latency_s": time.time() - started,
            "provider": "groq",
            "model": model,
        }

if "huggingface" in available_providers:
    def call_hf(prompt: str, model: str = "meta-llama/Llama-3.3-70B-Instruct") -> dict[str, Any]:
        started = time.time()
        response = hf_client.chat.completions.create(
            model=model,
            temperature=0,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
        )
        return {
            "text": response.choices[0].message.content,
            "latency_s": time.time() - started,
            "provider": "huggingface",
            "model": model,
        }

if "gemini" in available_providers:
    def call_gemini(prompt: str, model: str = "gemini-2.5-flash") -> dict[str, Any]:
        started = time.time()
        response = gemini_client.models.generate_content(
            model=model,
            contents=f"{SYSTEM_PROMPT}\n\nUser: {prompt}",
        )
        return {
            "text": response.text,
            "latency_s": time.time() - started,
            "provider": "gemini",
            "model": model,
        }


# Step 3: Weave tracing (unchanged from article)
weave.init("awesome-free-llm-apis-benchmark")


@weave.op()
def run_one(provider_name: str, row: dict) -> dict:
    if provider_name == "gemini":
        result = call_gemini(row["prompt"])
    elif provider_name == "anthropic":
        result = call_claude(row["prompt"])
    elif provider_name == "groq":
        result = call_groq(row["prompt"])
    elif provider_name == "huggingface":
        result = call_hf(row["prompt"])
    else:
        raise ValueError(f"Unknown provider: {provider_name}")

    result["task_type"] = row["task_type"]
    result["row_id"] = row["id"]
    result["must_include"] = row["must_include"]
    return result


print(f"Running benchmark with available providers: {available_providers}")

runs = []
for row in benchmark_rows:
    for provider in available_providers:
        try:
            output = run_one(provider, row)
            runs.append(output)
            print(provider, row["id"], "ok")
        except Exception as exc:
            runs.append(
                {
                    "provider": provider,
                    "row_id": row["id"],
                    "task_type": row["task_type"],
                    "error": str(exc),
                }
            )
            print(provider, row["id"], "failed:", exc)


# Step 4: Scorers (unchanged from article)
@weave.op()
def includes_required_terms(output: dict) -> dict:
    text = output.get("text", "").lower()
    required = [term.lower() for term in output.get("must_include", [])]
    matched = sum(1 for term in required if term in text)
    return {
        "required_terms_score": matched / max(len(required), 1),
        "matched_terms": matched,
        "required_terms": required,
    }


@weave.op()
def valid_json_when_requested(output: dict) -> dict:
    prompt_text = next(
        row["prompt"] for row in benchmark_rows if row["id"] == output["row_id"]
    )
    if "json" not in prompt_text.lower():
        return {"json_valid": None}
    try:
        json.loads(output.get("text", ""))
        return {"json_valid": 1}
    except Exception:
        return {"json_valid": 0}


@weave.op()
def latency_score(output: dict) -> dict:
    latency = output.get("latency_s")
    if latency is None:
        return {"latency_score": 0}
    if latency < 2:
        score = 1.0
    elif latency < 5:
        score = 0.7
    elif latency < 10:
        score = 0.4
    else:
        score = 0.1
    return {"latency_score": score}


scored_runs = []

for run in runs:
    if "text" not in run:
        continue

    quality = includes_required_terms(run)
    json_check = valid_json_when_requested(run)
    speed = latency_score(run)

    total = (
        0.5 * quality["required_terms_score"]
        + 0.2 * (json_check["json_valid"] if json_check["json_valid"] is not None else 1.0)
        + 0.3 * speed["latency_score"]
    )

    scored_runs.append(
        {
            **run,
            **quality,
            **json_check,
            **speed,
            "weighted_score": round(total, 3),
        }
    )

print("\n--- Scored Results ---")
for item in sorted(scored_runs, key=lambda x: x["weighted_score"], reverse=True):
    print(item["provider"], item["row_id"], item["weighted_score"], item["latency_s"])

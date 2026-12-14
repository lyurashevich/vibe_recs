"""Send the same wish prompt to every provider/model in benchmarks/providers.toml and save how
each did (answered, how fast, tokens, valid JSON, which movies) to benchmarks/results.{json,md}.

Keys come from .env. A one-off tool to compare free LLMs, kept apart from the app's own llm.py.
"""

import json
import time
import tomllib
from pathlib import Path

import openai
from dotenv import dotenv_values

from vibe_recs.embeddings import load_embeddings
from vibe_recs.movie_texts import movie_texts
from vibe_recs.movielens import load_genome_matrix, load_movies
from vibe_recs.search import hybrid_similar_movies
from vibe_recs.wishes import Candidate, build_messages, parse_answer

HERE = Path(__file__).resolve().parent.parent / "benchmarks"
CREEP = 136602
WISH = "пожутче и без юмора"
TIMEOUT = 90
MAX_TOKENS = 4000


def creep_messages() -> tuple[list[dict], list[Candidate]]:
    """The wish prompt for Creep (the same for every model) and the candidates it lists."""
    titles = load_movies().set_index("movieId").title
    texts = movie_texts()
    found = hybrid_similar_movies(load_genome_matrix(), load_embeddings(), CREEP, top_n=50)
    candidates = [Candidate(i, titles[i], texts[i]) for i in found.index]
    return build_messages(titles[CREEP], texts[CREEP], WISH, candidates), candidates


def run_one(
    base_url: str, api_key: str, model: str, messages: list[dict], candidates: list[Candidate]
) -> dict:
    """Ask one model and measure it. Never raises: a failure is recorded in the result."""
    client = openai.OpenAI(
        base_url=base_url, api_key=api_key or "none", timeout=TIMEOUT, max_retries=0
    )
    started = time.monotonic()
    try:
        response = client.chat.completions.create(
            model=model, messages=messages, max_tokens=MAX_TOKENS
        )
    except Exception as error:  # noqa: BLE001 - any failure is a benchmark result, not a crash
        return {
            "ok": False,
            "seconds": round(time.monotonic() - started, 1),
            "error": f"{type(error).__name__}: {str(error)[:160]}",
        }
    seconds = round(time.monotonic() - started, 1)
    text = (response.choices[0].message.content or "") if response.choices else ""
    usage = response.usage
    result = {
        "ok": True,
        "seconds": seconds,
        "answered_model": response.model,
        "prompt_tokens": usage.prompt_tokens if usage else None,
        "completion_tokens": usage.completion_tokens if usage else None,
    }
    try:
        picks = parse_answer(text, candidates)
        result["picks"] = len(picks)
        result["first_pick"] = f"{picks[0].title}: {picks[0].why}" if picks else ""
    except Exception as error:  # noqa: BLE001
        result["picks"] = 0
        result["json_error"] = f"{type(error).__name__}: {str(error)[:120]}"
        result["raw"] = text[:200]
    return result


def main() -> None:
    providers = tomllib.load((HERE / "providers.toml").open("rb"))["provider"]
    env = dotenv_values(".env")
    account_id = env.get("CLOUDFLARE_ACCOUNT_ID")
    messages, candidates = creep_messages()

    rows = []
    for provider in providers:
        base_url = provider["base_url"]
        if "{account_id}" in base_url:
            if not account_id:
                for model in provider["models"]:
                    rows.append(
                        {
                            "provider": provider["name"],
                            "model": model,
                            "ok": False,
                            "error": "set CLOUDFLARE_ACCOUNT_ID in .env",
                        }
                    )
                continue
            base_url = base_url.format(account_id=account_id)
        api_key = env.get(provider.get("key_env", ""), "")
        for model in provider["models"]:
            print(f"{provider['name']} / {model} ...", flush=True)
            row = {"provider": provider["name"], "model": model}
            row.update(run_one(base_url, api_key, model, messages, candidates))
            print(
                f"  {'ok' if row['ok'] else 'FAIL'} {row.get('seconds', '')}s "
                f"picks={row.get('picks', '-')} {row.get('error', row.get('json_error', ''))}",
                flush=True,
            )
            rows.append(row)

    (HERE / "results.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), "utf-8")

    def sort_key(r: dict) -> tuple:
        return (not r.get("ok"), r.get("picks", 0) == 0, r.get("seconds", 1e9))

    lines = [
        "# LLM benchmark",
        "",
        f"Same wish prompt (*Creep* + «{WISH}», ~5k tokens) to each model. "
        "`picks` is how many valid movie numbers it returned (0 = no usable JSON).",
        "",
        "| provider | model | status | sec | tokens (in/out) | picks | first pick |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in sorted(rows, key=sort_key):
        status = "ok" if r.get("ok") else "fail"
        toks = (
            f"{r.get('prompt_tokens', '?')}/{r.get('completion_tokens', '?')}"
            if r.get("ok")
            else ""
        )
        note = str(r.get("first_pick") or r.get("json_error") or r.get("error") or "").replace(
            "|", "/"
        )[:70]
        lines.append(
            f"| {r['provider']} | {r['model']} | {status} | {r.get('seconds', '')} "
            f"| {toks} | {r.get('picks', '-')} | {note} |"
        )
    (HERE / "results.md").write_text("\n".join(lines) + "\n", "utf-8")
    ok = sum(r.get("ok") and r.get("picks", 0) > 0 for r in rows)
    print(f"\ndone: {ok}/{len(rows)} models answered with usable picks. See {HERE}/results.md")


if __name__ == "__main__":
    main()

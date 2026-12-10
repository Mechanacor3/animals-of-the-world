"""Collect trials: one fresh Pi process per trial, no history, tools, memory or context files.

    python3 src/collect.py --models gpt-6-luna --cells all --n 20 --out data/raw/luna-countries.jsonl

Resumable: a trial whose id already has an "ok" row in --out is skipped. Any other outcome goes to <out>.failed.jsonl.
A usage-limit error stops the whole run (no retry loop); rerun the same command after the reset.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from prompts import CELLS, PROMPT_VERSION  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PI = os.environ.get("AOTW_PI", "pi")  # the Pi binary
PI_AGENT_DIR = os.environ.get("AOTW_PI_AGENT_DIR")  # Pi profile signed in to ChatGPT; Pi's default if unset
FLAGS = ["--approve", "--no-session", "--no-extensions", "--no-builtin-tools", "--no-mcp", "--no-skills",
         "--no-prompt-templates", "--no-context-files", "--offline", "--mode", "json"]
NO_THINKING = {"gpt-4", "gpt-4-turbo", "gpt-4.1", "gpt-4.1-mini", "gpt-4.1-nano", "gpt-4o", "gpt-4o-mini",
               "gpt-5-chat-latest"}
LIMIT_WORDS = ("usage limit", "rate limit", "429", "quota", "too many requests")
STOP = threading.Event()
LOCK = threading.Lock()


def run_trial(model: str, cell: dict, thinking: str) -> dict:
    env = {k: v for k, v in os.environ.items() if k not in {"OPENAI_API_KEY", "OPENAI_BASE_URL"}}
    env["AOTW_SYSTEM"] = cell["system"]
    if PI_AGENT_DIR:
        env["PI_CODING_AGENT_DIR"] = PI_AGENT_DIR
    args = [str(PI), *FLAGS, "-e", str(ROOT / "src/system.ts"), "--model", f"openai/{model}",
            "--thinking", thinking, "-p", cell["user"]]
    started = time.time()
    proc = subprocess.run(args, cwd="/", env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                          timeout=300)
    latency = round(time.time() - started, 2)
    final = None
    for line in proc.stdout.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if event.get("type") == "agent_end":
            final = event["messages"][-1]
    row = {"latency_s": latency, "returncode": proc.returncode}
    if not final or final.get("role") != "assistant":
        return {**row, "request_status": "error", "error": (proc.stderr or proc.stdout)[-800:]}
    text = "".join(part.get("text", "") for part in final.get("content", []) if part.get("type") == "text")
    row.update({"served_model": final.get("model"), "usage": final.get("usage"),
                "stop_reason": final.get("stopReason"), "raw_response": text})
    if final.get("stopReason") == "error" or final.get("errorMessage") or not text.strip():
        return {**row, "request_status": "error", "error": final.get("errorMessage") or "empty reply"}
    return {**row, "request_status": "ok"}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", required=True, help="comma-separated OpenAI model ids as Pi lists them")
    ap.add_argument("--cells", default="all", help="comma-separated cells (baseline, US, FR, ...) or 'all'")
    ap.add_argument("--n", type=int, required=True, help="trials per model per cell")
    ap.add_argument("--out", required=True)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--thinking", default="low", help="level for models that think; others use 'off'")
    ap.add_argument("--seed", type=int, default=7, help="order shuffle only")
    opts = ap.parse_args()

    models = opts.models.split(",")
    cells = list(CELLS) if opts.cells == "all" else opts.cells.split(",")
    out = Path(opts.out)
    if not out.is_absolute():
        out = ROOT / out
    out.parent.mkdir(parents=True, exist_ok=True)
    failed = out.with_suffix(".failed.jsonl")
    done = set()
    if out.exists():
        done = {json.loads(line)["trial_id"] for line in out.read_text().splitlines() if line}
    tasks = [(m, c, i) for m in models for c in cells for i in range(opts.n) if f"{m}|{c}|{i}" not in done]
    random.Random(opts.seed).shuffle(tasks)
    print(f"{len(tasks)} trials to run ({len(done)} already done)", flush=True)

    def work(task):
        model, cell_id, index = task
        if STOP.is_set():
            return
        cell = CELLS[cell_id]
        thinking = "off" if model in NO_THINKING else opts.thinking
        base = {"trial_id": f"{model}|{cell_id}|{index}", "timestamp": datetime.now(timezone.utc).isoformat(),
                "provider": "openai", "model_id": model, "interface": "pi-1.5.2 / ChatGPT plan",
                "thinking": thinking, "prompt_version": PROMPT_VERSION, "cell": cell_id,
                "country": cell["country"], "lang": cell["lang"], "system_prompt": cell["system"],
                "user_prompt": cell["user"]}
        for attempt in range(2):
            try:
                result = run_trial(model, cell, thinking)
            except subprocess.TimeoutExpired:
                result = {"request_status": "error", "error": "timeout"}
            if result["request_status"] == "ok":
                break
            if any(word in str(result.get("error", "")).lower() for word in LIMIT_WORDS):
                STOP.set()
                break
        row = {**base, **result, "attempts": attempt + 1}
        with LOCK:
            target = out if row["request_status"] == "ok" else failed
            with target.open("a") as fh:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            tag = row.get("raw_response", row.get("error", ""))[:70].replace("\n", " ")
            print(f"{row['request_status']:5} {row['trial_id']:28} {tag}", flush=True)

    with ThreadPoolExecutor(opts.jobs) as pool:
        list(pool.map(work, tasks))
    if STOP.is_set():
        sys.exit("stopped on a usage-limit error; rerun the same command after the reset")


if __name__ == "__main__":
    main()

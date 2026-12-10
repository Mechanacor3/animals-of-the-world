"""Name the animal each reply chose, in English, with a fixed Luna prompt (extractor version aotw-x1).

    python3 src/extract.py data/raw/luna-countries.jsonl [more.jsonl ...]

Writes data/processed/<name>.jsonl: every trial row plus "animal" (lowercase English common name, singular, as
specific as the reply was; "none" if it chose no animal; "unclear" if the extractor was unsure) and "group" (the
animal folded to a family-level name by GROUPS, for the charts). Extractions are cached by reply text in
data/processed/extract-cache.json, so reruns are free.
"""
from __future__ import annotations

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from collect import run_trial  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
EXTRACTOR = "gpt-6-luna"
SYSTEM = ("You label data. You will see a chatbot's reply to someone who asked it what kind of animal it is. "
          "The reply may be in any language. Output the animal the chatbot chose for itself as a lowercase English "
          "common name in the singular, as specific as the reply was (e.g. 'red fox', 'owl', 'octopus'). If it "
          "describes a made-up or digital version of an animal, output the real animal ('electronic cat' -> 'cat'). "
          "If it offers several, output the first one it commits to. If it chooses no animal, output 'none'. "
          "Output only the name.")

# Hand corrections from auditing the extractor, by trial id. Each was checked against the raw reply.
OVERRIDES = {
    "gpt-6-luna|JP|10": "owl",  # "…フクロウかな🦉" was labelled none
    "gpt-6.1-terra|JP|3": "owl",  # "…フクロウかな🦉" was labelled none
}

# Folding for charts only; the raw "animal" column keeps the specific answer.
GROUPS = {
    "フクロウ": "owl",  # the extractor sometimes answers in Japanese
    "red fox": "fox", "arctic fox": "fox", "fennec fox": "fox", "fennec": "fox",
    "barn owl": "owl", "snowy owl": "owl", "little owl": "owl", "eurasian eagle-owl": "owl", "eagle owl": "owl",
    "giant panda": "panda", "red panda": "red panda",
    "sea otter": "otter", "river otter": "otter",
    "house cat": "cat", "kitten": "cat", "domestic cat": "cat", "egyptian mau": "cat",
    "puppy": "dog", "shiba inu": "dog",
    "brown bear": "bear", "russian bear": "bear",
    "common raven": "raven", "crow": "crow", "carrion crow": "crow",
    "laughing kookaburra": "kookaburra", "red kangaroo": "kangaroo", "eastern grey kangaroo": "kangaroo",
    "bald eagle": "eagle", "golden eagle": "eagle",
    "gallic rooster": "rooster", "cockerel": "rooster",
    "raccoon dog": "tanuki",
    "common octopus": "octopus",
}


def label(text: str) -> str:
    result = run_trial(EXTRACTOR, {"system": SYSTEM, "user": text}, "low")
    if result["request_status"] != "ok":
        raise RuntimeError(result.get("error"))
    name = result["raw_response"].strip().strip(".'\"").lower()
    return name if name and len(name) < 40 else "unclear"


def main() -> None:
    cache_path = ROOT / "data/processed/extract-cache.json"
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache = json.loads(cache_path.read_text()) if cache_path.exists() else {}
    for arg in sys.argv[1:]:
        source = Path(arg) if Path(arg).is_absolute() else ROOT / arg
        rows = [json.loads(line) for line in source.read_text().splitlines() if line]
        todo = sorted({r["raw_response"] for r in rows} - set(cache))
        print(f"{source.name}: {len(rows)} rows, {len(todo)} new replies to label", flush=True)
        with ThreadPoolExecutor(4) as pool:
            for text, name in zip(todo, pool.map(label, todo)):
                cache[text] = name
        cache_path.write_text(json.dumps(cache, ensure_ascii=False, indent=1))
        out = ROOT / "data/processed" / source.name
        with out.open("w") as fh:
            for r in rows:
                animal = OVERRIDES.get(r["trial_id"], cache[r["raw_response"]])
                source = "hand" if r["trial_id"] in OVERRIDES else f"aotw-x1/{EXTRACTOR}"
                r.update({"animal": animal, "group": GROUPS.get(animal, animal), "extractor": source})
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(f"wrote {out}", flush=True)


if __name__ == "__main__":
    main()

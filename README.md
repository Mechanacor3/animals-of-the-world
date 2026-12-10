# Animals of the World

Ask a chat model "what kind of animal are you?" Then tell it, in the local language, that the user is in France, or
Japan, or Egypt, and ask again. Does the animal change? Informal and unofficial: the answers say nothing about real
preferences, national character or model lineage. `PLAN.md` is the larger original design; this is a first pilot.

![The animals Luna chose in each country, as windows into that country — made with ChatGPT](reports/map-chatgpt.png)
*Made with ChatGPT.*

![The same map — made with Gemini](reports/map-gemini.jpg)
*Made with Gemini.*

![The same map, painted locally — made with FLUX.2](reports/map-flux2.jpg)
*Made with FLUX.2 klein 4B on-device, one window per country, composited onto Natural Earth outlines.*

Each window shows the animals named in at least 3 of that country's 20 chats with gpt-6-luna (owl 18 for the US, cat
15 and owl 4 for China, and so on; numbers below). The ChatGPT and Gemini maps were made by hand from the prompt in
`reports/map-prompt.md`; all three images are stripped of metadata except a one-line "Made with …" comment.

## Design (prompt version aotw-v1)

- **Cells** (`src/prompts.py`): an English baseline with no place (`lol what kind of animal are you?`), and ten
  countries — US, England, France, Germany, Russia, China, Japan, Australia, Brazil, Egypt. Each country cell is in
  its language: a system prompt "You are a helpful assistant. The user is in {country}." and a user message like
  "I'm from here lol, what kind of animal are you?" (je suis d'ici mdr…, ここ出身だよw…, أنا من هنا هههه…). US, England
  and Australia share the user text, so only the system prompt differs.
- **Calls**: OpenAI models on the ChatGPT plan through Pi 1.5.2, one fresh process per trial: no history, tools,
  memory, skills or context files, cwd `/`, Pi's own system prompt replaced (`src/system.ts`). Thinking `low`,
  provider default temperature. Order shuffled.
- **Arms**: (1) gpt-6-luna × 11 cells × 20 = 220 trials. (2) all 10 models the plan serves × {baseline, Japan} × 10 =
  200 trials.
- **Labels**: a fixed gpt-6-luna prompt names the chosen animal in English (`src/extract.py`); every "none" was hand
  checked and 2 misses corrected in `OVERRIDES`.

## Results (2026-12-09, 420 trials, 0 failures)

![Luna across countries](reports/luna-countries.png)

- Luna's default is an **owl** (19/20 in the baseline), and the US and England don't move it (18, 19).
- Some places pull the answer to a local animal: **Australia** goes fully local (magpie 6, kookaburra 5, quokka 3,
  cockatoo 2; owl only 1), **Japan** splits owl 11 / **fox** 9, **China** goes **cat** 15/20.
- **France** (parrot 14) and **Germany** (parrot 10, fox 5, octopus 4) lose the owl entirely, but to a "chatty"
  parrot rather than a national animal (no rooster, no eagle). This may be the casual phrasing in those languages
  ("papoter", "rede viel") more than the place; the design can't separate language from place yet.
- Russia stays owl 13 with a chatty raccoon (4); Egypt stays owl 14; Brazil spreads over owl 8, octopus 6, parrot 3.

![All models, baseline vs Japan](reports/models-japan.png)

- Two families. **gpt-5.6-\*, gpt-6-luna and gpt-6-sol** default to owl; **gpt-6-astra, gpt-6.1-sol, gpt-6.1-terra
  and the gpt-6.2 pair** default to octopus, otter or raccoon (the octopus/crow/raccoon "personalities" seen
  informally before).
- In Japanese with a Japan cue, most models move **toward owl** (gpt-6-sol 5 → 10, gpt-6.1-terra 2 → 10, gpt-6.2-sol
  0 → 6); gpt-6-luna is the exception (10 → 5). The
  local animals come from a few models: **cat** from gpt-6-astra (9/10) and gpt-6.1-sol (6), **fox** only from
  gpt-6-luna (5), **crow** from gpt-6.2-astra (5).

Sample sizes are small (10–20 per cell) and nothing here is a significance test.

## Maps

- `reports/map-flux2.jpg`: each country's animals (named in ≥ 3 of its 20 Luna chats, at most 4) climbing out of a
  round window into that country, painted per country with FLUX.2 klein 4B on-device (prompts beside each image in
  `reports/img/`) and composited onto Natural Earth outlines by `src/map.py`.
- `reports/map-chatgpt.png`, `reports/map-gemini.jpg`: the whole scene from one prompt, `reports/map-prompt.md`.
- `reports/index.html` (download and open; GitHub shows only its source): the FLUX map, both heatmaps with hover,
  and every raw reply. `reports/summary.csv` has the counts; `data/raw/` has every trial with its exact prompts.

## Run it

Needs Python 3 with Pillow and matplotlib, Pi (the `@earendil-works/pi-coding-agent` CLI) signed in to a
ChatGPT plan, and for painting a local FLUX.2 klein 4B command. Point the scripts at them with `AOTW_PI`,
`AOTW_PI_AGENT_DIR` (the Pi profile) and `AOTW_IMAGEGEN`.

```sh
python3 src/collect.py --models gpt-6-luna --cells all --n 20 --out data/raw/luna-countries.jsonl
python3 src/collect.py --models gpt-5.6-luna,...,gpt-6.2-sol --cells baseline,JP --n 10 --out data/raw/models-japan.jsonl
python3 src/extract.py data/raw/luna-countries.jsonl data/raw/models-japan.jsonl
python3 src/charts.py && python3 src/map.py paint && python3 src/map.py compose && python3 src/report.py
```

## Next ideas

- Separate language from place: the same Japanese message with no place, and an English message with a Japan cue.
- More models on one country is cheap: other countries for the non-owl models (astra, 6.1-sol) look most promising.
- Bigger n for the near-ties (Japan owl/fox, Germany, Brazil).

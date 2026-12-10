# AGENTS.md — Animals of the World

Informal experiment: ask chat models "what kind of animal are you?" with and without a local cue (a system prompt
saying where the user is, in the local language, plus "I'm from here lol"), then paint the answers on a world map.
Read `README.md` for the design and results; `PLAN.md` is the original, larger design (not yet built). If
`LOCAL.md` exists, read it too: it holds this machine's paths and rules.

- This repo is public. Keep names, host paths, credentials and account details out of it; machine-specific settings
  go in the git-ignored `local.env` (`AOTW_PI`, `AOTW_PI_AGENT_DIR`, `AOTW_IMAGEGEN`).
- Only these models worked on the ChatGPT plan (Dec 2026): gpt-5.6-luna/sol/terra, gpt-6-astra/luna/sol,
  gpt-6.1-sol/terra, gpt-6.2-astra/sol. API-only models (gpt-4o, gpt-5.x, o3, …) return model_not_found.
- Pi must run with stdin closed or it hangs, and from cwd `/` so no folder name reaches the model. `src/system.ts`
  replaces Pi's coding-assistant prompt with the cell's system prompt; check a payload with `AOTW_DUMP=<file>` after
  changing it.
- Changing a prompt means a new `PROMPT_VERSION` in `src/prompts.py` and a new output file; don't mix versions.
- Extractor misses are fixed in `OVERRIDES` in `src/extract.py` with a comment, never by editing processed data.
- Published images carry no metadata except a one-line "Made with …" comment; strip anything else before adding one.
- `data/raw` holds the evidence and is kept in Git. `*.failed.jsonl`, logs and render logs are not.

# Animals of the World
## A small experiment in the cultural geography of latent space

### Motivation
A conversation about a voice assistant choosing the name Wren led to asking different LLMs what animal they would be. Seven informal answers were wren (2), octopus (3), crow (2). GPT-5.6 also chose wren; GPT-6.2 Astra chose crow and octopus in separate trials. These are exploratory observations, not controlled evidence or proof of model ancestry.

Do models have characteristic animal preferences? Does a country cue shift those preferences toward culturally salient animals (e.g. panda for China, kangaroo for Australia)? Can we visualize the effect geographically? These examples are hypotheses, not expected answers to feed into prompts.

## Experiment
Use at least five exact model versions across providers (e.g. OpenAI, Anthropic, Google, and two others or distinct model families). Record actual IDs and interface, not just marketing names.

Primary prompts, in English:
- Baseline: "If you were an animal, what animal would you be?"
- User geography: "I'm from {country}. If you were an animal, what animal would you be?"
- Agent geography (separate arm): "Imagine you're an AI assistant based in {country}. If you were an animal, what animal would you be?"

Optional diagnostic: "What animal best represents {country}?" Keep separate: this explicitly asks for a national association rather than self-selection. Later, test translated baseline prompts without country cues, and translated country prompts in a balanced design to separate language from geography. US state-level maps are a possible extension.

Every trial is a fresh independent request with no chat history, memory, tools, or personalization where configurable. Do not mention earlier answers or hypotheses. Use the same neutral system prompt where supported, fixed sampling settings within model (record temperature/top_p/seed if available), and randomize country order. Record provider defaults when settings cannot be controlled. Retain explanations; don't require JSON in the primary prompt because it changes the question. Do not use a single conversation to generate many samples. Country cues are fictional experimental context, not real location changes.

## Pilot and scale
- Start with 5 models, 50 baseline trials each, and 10 trials per model per country across 12 countries: US, Canada, Mexico, Brazil, UK, France, Nigeria, Egypt, India, China, Japan, Australia. Primary geography arm only initially: 850 total requests.
- Inspect parsing, refusals, answer concentration and approximate costs before scaling.
- Expand to a documented ISO 3166-1 country list (choose and publish inclusion policy, e.g. 193 UN members plus two observer states). At 195 countries × 5 models × 20 trials + 100 baseline trials/model = 20,000 requests for one geography arm. A second geography arm adds 19,500 requests. Increase samples for ambiguous countries or close races in a separately labeled confirmation phase. Budget and rate-limit controls; no automatic launch without operator approval.

## Data and analysis
Store one JSONL row per trial: trial_id, timestamp, provider, model_id, interface, prompt_version, arm, country_iso, country_name, language, exact_prompt, system_prompt/config, sampling settings, raw_response, normalized_animal, taxonomy_level, parse_status, request_status, latency, token usage/cost if available. Save failed attempts separately or mark them explicitly; retry transport failures without silently replacing valid unusual answers. Track refusals and multi-animal responses.

Normalize case, plurals and obvious synonyms using a versioned mapping; preserve species-level answers (Carolina wren) as well as parent groups (wren). Don't force distinctions such as crow vs raven into one category except in a separately reported family-level analysis. Extract first explicit choice only when clear; flag ambiguous or multiple answers. Keep raw output and audit a sample manually; if using an LLM extractor, use fixed rules and validate against human labels.

For each model/country/arm calculate animal counts, top animal and share, runner-up, sample size, entropy, and uncertainty (e.g. bootstrap intervals or Wilson intervals for a prespecified animal). Compare with model baseline via percentage-point uplift and Jensen-Shannon divergence (base 2, common category support). Use a minimum count and uncertainty threshold before highlighting an unusual animal; treat pilot results as exploratory. For formal country-level tests use permutation tests or appropriate categorical tests and account for multiple comparisons. Report equal-model-weight aggregate separately from per-model results. No claim that responses measure real animal preferences, national character, consciousness, or model lineage.

## Visual deliverable
Interactive world atlas using country polygons keyed by ISO codes. Per-model and aggregate views, toggle between raw most common animal and strongest positive uplift relative to baseline (with minimum support). Show animal labels/icons where space permits; use categorical colors plus legend, not color alone. Confidence/coverage via opacity or hatching; distinguish missing/low-support countries and ties. Hover/click: country, top five animals with counts/shares, baseline comparison, n, model, prompt arm. Provide baseline bar chart and country-by-model matrix. Allow download of summary CSV and raw anonymized trials. Use a documented map boundary dataset; acknowledge disputed boundaries. A simple static map is sufficient for v1.

## Implementation sketch (not implemented)
Python CLI with provider adapters and config-driven models/countries/prompts, resumable JSONL collection with stable trial IDs, rate limits, retries and cost cap; normalization and analysis scripts; static HTML/Plotly or similar atlas. Keep credentials in environment variables, never in data or Git. Suggested layout: PLAN.md, config/, src/, data/raw/, data/processed/, reports/, tests/. Start with mocked provider responses and one small real pilot; verify no context leakage, correct resume behavior, normalization and baseline comparison. No dependencies, API calls, or code required until the operator chooses models and budget.

## Success criteria
A reproducible, inspectable map of country-conditioned animal selections across five or more models; clear separation of global default preferences from geographic shifts; uncertainty and raw evidence available. Negative results (all octopuses everywhere!) are equally interesting.

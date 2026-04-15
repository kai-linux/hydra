# Plan

See [NORTH_STAR.md](NORTH_STAR.md) for the vision and [STRATEGY.md](STRATEGY.md) for the positioning and sequencing rationale.

## Current state (after Phase 1)

- 14/14 tests passing, `ruff check` clean, CI workflow in place.
- 6 seed tools ship with the package and auto-populate a fresh user toolbox (`~/.hydra/tools/`).
- README leads with badges + example session + loop diagram. Demo asciinema still pending.
- `httpx` added as a hard dep (seed tools need it).
- Still pending for Phase 2+: retry-with-feedback, real sandboxing, remaining generator deps (`bs4`/`lxml`), async `run()`, structured returns, PyPI, launch.

## Phase 1 — Make it obviously work

Bottleneck: a cold visitor cannot tell the project works. Fix discoverability of the value prop.

- [ ] **Top-of-README demo** — asciinema or GIF showing: novel request → tool created → tool reused. 30 seconds, loops. *Still pending — needs a live recording session with an API key.*
- [x] **Seed tools in-repo** — 6 curated tools shipped under `hydra/seed_tools/` (`fetch_webpage`, `wiki_summary`, `currency_convert`, `scrape_hacker_news`, `hash_text`, `url_unshorten`). Moved inside the package so they ship in the wheel. First-run copies them into the user's toolbox if empty.
- [x] **Fix `.gitignore`** — runtime toolbox defaults to `~/.hydra/tools/`. Repo-local `generated_tools/` is ignored. Vestigial `hydra/generated_tools/` subpackage removed.
- [x] **CI workflow** — `.github/workflows/ci.yml` runs `ruff check` + `pytest` on Python 3.11 and 3.12.
- [x] **Badges** — CI, Python version, MIT, PydanticAI, MCP.
- [x] **Tighten README lead** — emoji-free title, one-sentence pitch, demo placeholder, loop diagram, example session *before* install.

## Phase 2 — Make it actually work well

Bottleneck: reliability of the loop. A demo that flakes once loses the user.

Ordered by user-visible impact:

1. [ ] **Retry-with-feedback loop** — on `run_tool` exception, capture traceback, regenerate with the error as context, retry up to N times.
2. [ ] **Dependency story** — either add `httpx`/`bs4`/`lxml` to `pyproject.toml`, or parse imports from generated code and surface missing deps to the user (with a `pip install` hint).
3. [ ] **Async `run()` support** — detect coroutine, await properly.
4. [ ] **Subprocess sandbox** — execute generated tools in a subprocess with timeout, memory cap, restricted env. Substring import-blocking is theater; this is the real mitigation.
5. [ ] **Structured return types** — allow `dict`/`list`/`pydantic.BaseModel` from `run()`, serialize to JSON for the agent.

Gate before Phase 3: Phase 1 checklist done, plus items 1 and 4 of Phase 2 (retry + sandbox). Those two make the difference between a demo and a tool people actually run.

## Phase 3 — Make it discoverable

Bottleneck: reaching the right audience.

- [ ] **PyPI release** — publish as `hydra-agent` (fall back to `hydra-mcp` if taken). Include install snippet in README.
- [ ] **GitHub topics** — `ai-agent`, `pydantic-ai`, `mcp`, `model-context-protocol`, `anthropic`, `llm-tools`.
- [ ] **Docs site** — GitHub Pages, one page. Loop diagram, live tool gallery, Claude Desktop recipe.
- [ ] **Launch post** — Show HN + r/LocalLLaMA + X thread. Hook: "my agent writes its own tools and keeps them." Link to asciinema.
- [ ] **Claude Desktop recipe** — standalone one-pager. Exact config + one concrete workflow.

## Main tradeoff

Tempting to launch after Phase 1 for early feedback. Do not. The launch window is one-shot; without Phase 2's retry + sandbox, the first 100 visitors see flakes and security objections. Spend the launch on something that works.

## How to use this doc

This is the running plan. When a checkbox is done, tick it here and commit. When priorities shift, edit this file — do not create a new plan doc. New phases get appended; finished work gets summarized in a one-line "done" section, not deleted.

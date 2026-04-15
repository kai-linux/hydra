# Plan

See [NORTH_STAR.md](NORTH_STAR.md) for the vision and [STRATEGY.md](STRATEGY.md) for the positioning and sequencing rationale.

## Current state (after Phase 2)

- 26/26 tests passing, `ruff check` clean, CI green on 3.11 and 3.12.
- 6 seed tools ship with the package and auto-populate a fresh user toolbox (`~/.hydra/tools/`).
- Execution goes through `hydra/executor.py`: sync + async `run()`, structured returns serialized to JSON, subprocess sandbox with timeout.
- Tool failures trigger self-healing: the generator rewrites the tool with the traceback as context, up to 2 retries.
- Missing deps in generated tools become a `MissingDependencyError` with an exact `pip install` line.
- GitHub topics applied. README Safety section rewritten to match reality.
- Still pending for Phase 3: demo asciinema, PyPI release, docs site, launch post, Claude Desktop recipe.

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

1. [x] **Retry-with-feedback loop** — `run_tool` catches the traceback, hands it to `regenerate_tool` with the previous source, saves the rewrite, retries up to 2 times before surfacing the error.
2. [x] **Dependency story** — `bs4` and `lxml` are now hard deps (matching the generator's allowlist). Load-time `ModuleNotFoundError` becomes a `MissingDependencyError` with a `pip install <pkg>` hint.
3. [x] **Async `run()` support** — the executor awaits coroutine `run`s in-process; the sandbox runner uses `asyncio.run` in the child.
4. [x] **Subprocess sandbox** — default execution path is `hydra/_runner.py` in a subprocess, with timeout (30s default). `HYDRA_UNSAFE_INPROCESS=1` switches to in-process for dev. Documented honestly: contains runaway, not malicious code.
5. [x] **Structured return types** — `run()` may return `str`/`dict`/`list`/`BaseModel`; non-strings serialize to JSON.

Gate before Phase 3: ✅ met.

## Phase 3 — Make it discoverable

Bottleneck: reaching the right audience.

- [ ] **PyPI release** — publish as `hydra-agent` (fall back to `hydra-mcp` if taken). Include install snippet in README.
- [x] **GitHub topics** — applied: `ai-agent`, `pydantic-ai`, `mcp`, `model-context-protocol`, `anthropic`, `llm-tools`, `self-extending`, `code-generation`, `claude`.
- [ ] **Docs site** — GitHub Pages, one page. Loop diagram, live tool gallery, Claude Desktop recipe.
- [ ] **Launch post** — Show HN + r/LocalLLaMA + X thread. Hook: "my agent writes its own tools and keeps them." Link to asciinema.
- [ ] **Claude Desktop recipe** — standalone one-pager. Exact config + one concrete workflow.

## Main tradeoff

Tempting to launch after Phase 1 for early feedback. Do not. The launch window is one-shot; without Phase 2's retry + sandbox, the first 100 visitors see flakes and security objections. Spend the launch on something that works.

## How to use this doc

This is the running plan. When a checkbox is done, tick it here and commit. When priorities shift, edit this file — do not create a new plan doc. New phases get appended; finished work gets summarized in a one-line "done" section, not deleted.

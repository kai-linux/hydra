# Strategy

How Hydra gets from a clean scaffold to a repo people use, star, and build on.

## Positioning

**One sentence:** An AI agent that writes its own tools at runtime and keeps them — exposed over MCP so any other agent can inherit them.

**What Hydra is not:**
- Not "another PydanticAI wrapper." It is a specific pattern built on top.
- Not a framework. It is an agent with one distinguishing idea.
- Not a code generator. The code is incidental; the emergent toolbox is the product.

**What makes it memorable:** The loop is legible in 30 seconds. A developer watching the demo immediately understands the pitch and can imagine their own uses. That clarity is the marketing.

## Audience, in priority order

1. **Developers building on the Claude API / MCP ecosystem.** They already have the mental model and API keys. They are the people who star the repo, file issues, and write about it.
2. **Agent-framework-curious engineers.** Evaluating PydanticAI, LangGraph, etc. Hydra is interesting to them as a pattern they might adopt, not necessarily a library they depend on.
3. **Portfolio/recruiting audience.** Hiring engineers who evaluate open-source work. They read the README and commits; they rarely run the code.

Each audience needs a different thing. (1) needs the demo to work on first try. (2) needs the architecture docs to be honest about tradeoffs. (3) needs the README + commit history to look professional.

## Differentiation

Against **static-tool agents** (the default): Hydra has no upfront schema; capability grows with use.

Against **code-interpreter agents** (ChatGPT Advanced Data Analysis, Claude's code execution): those generate code for one task and throw it away. Hydra keeps it, names it, loads it, and reuses it. The value compounds.

Against **autogen-style multi-agent frameworks**: Hydra is a single agent with a persistent side effect (its toolbox). Simpler to reason about, simpler to adopt.

## Sequencing logic

The plan (see [PLAN.md](PLAN.md)) is ordered by the bottleneck at each stage:

- **Phase 1 (demo + seed tools + CI)** — today the bottleneck is *discoverability of the value prop*. Someone reading the repo can't tell whether it works. Fix that first, because nothing downstream matters if people bounce.
- **Phase 2 (retry loop, sandbox, deps, async)** — once people try it, the bottleneck shifts to *reliability of the loop*. A demo that fails once loses the user. These features make the loop feel inevitable instead of flaky.
- **Phase 3 (PyPI, launch, topics)** — only once the product is reliable does launch attention pay off. Launching before Phase 2 wastes the launch.

The temptation is to launch early for feedback. Resist it. The launch window is one-shot; spend it on something that works.

## Operating principles

- **Edit-in-place over new files.** Docs should be few and each should earn its keep. Do not create new docs for every decision — update the existing ones.
- **Commit often, push always.** Visible history is part of the portfolio value.
- **Every PR/commit should be demoable.** If a change is not visible to a user of the CLI or the MCP server, question whether it is worth doing now.
- **Safety is not optional.** The moment someone runs untrusted LLM-generated code is the moment the project can get blacklisted. Subprocess sandboxing is a hard prerequisite for the launch.
- **One surface per thing.** REPL, MCP server, library. Do not add a web UI until there is a concrete pull for it.

## Measuring progress

Soft metrics (vanity, but signal):
- GitHub stars after 30 days post-launch
- PyPI installs/week
- Inbound issues/PRs that are not from bots

Hard metrics (what actually matters):
- Can a cold user, following only the README, get a generated tool running in under 5 minutes?
- Does the loop work on the first try for 5 canonical prompts, without human intervention?
- Does the Claude Desktop integration work end-to-end with one config paste?

If those three pass, the project is real. If not, no amount of launch energy fixes it.

## Kill criteria

Reasons to pause or rethink:
- MCP as a standard dies or fragments materially. (Hedge: the REPL + library path still works standalone.)
- PydanticAI makes a breaking change that's expensive to track. (Hedge: the meta-tool interface is thin; swapping frameworks is ~a day of work.)
- The generated-tool safety story cannot be made credible without heavy infrastructure. (Hedge: ship with subprocess sandbox + clear "experimental, do not expose to untrusted input" warnings.)

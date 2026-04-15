# North Star

**Hydra is an agent whose capabilities emerge from how it is used.**

It does not ship with a fixed toolbox. Every tool it owns was written to answer a real request. Over time, a Hydra instance becomes a reflection of its user: the shape of the toolbox is the shape of the work.

## Winning looks like

- A new user asks Hydra something it has never done before, and it works on the first try.
- Ask the same thing a week later — it is instant, because the tool already exists.
- A developer plugs Hydra's MCP server into Claude Desktop and their other agents inherit every tool Hydra has ever written.
- The generated_tools/ directory, after a month of use, reads like a personal API surface — focused, idiosyncratic, unlike anyone else's.

## Anti-goals

- **Not a general-purpose agent framework.** PydanticAI and LangChain already exist. Hydra is one specific idea: runtime tool emergence.
- **Not a code-generation product.** The generated code is a means. The agent's growing competence is the end.
- **Not a walled garden.** Generated tools are plain Python files a user can read, edit, commit, share. No lock-in, no opaque state.
- **Not a toy.** Generated code must be safe to run, reliable under retry, and production-plausible — not just demo-plausible.

## The single question

Every feature, doc, and design choice gets checked against one question:

> Does this make the loop "ask → gap → write → run → keep" feel more inevitable?

If yes, ship it. If it adds friction or abstraction over that loop, cut it.

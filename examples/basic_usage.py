"""Basic usage: run Hydra as a library and watch it create tools."""

import asyncio

from hydra.agent import create_hydra_agent


async def main():
    agent, deps = create_hydra_agent(tools_dir="./my_tools")

    # First request: Hydra has no tools, so it will CREATE one
    print("--- Request 1: Hydra needs to create a tool ---")
    result = await agent.run(
        "Generate 5 random hex color codes with their RGB values",
        deps=deps,
    )
    print(result.output)
    print()

    # Second request: might reuse the tool or create a new one
    print("--- Request 2: Hydra might reuse or extend ---")
    result2 = await agent.run(
        "What tools do you have available now?",
        deps=deps,
        message_history=result.all_messages(),
    )
    print(result2.output)
    print()

    # Third request: something completely different
    print("--- Request 3: different domain ---")
    result3 = await agent.run(
        "Calculate the compound interest on $10000 at 5% for 10 years, compounded monthly",
        deps=deps,
        message_history=result2.all_messages(),
    )
    print(result3.output)


if __name__ == "__main__":
    asyncio.run(main())

#!/usr/bin/env python
"""Test counterfactual replay engine."""

from src.agent import ResearchAgent
from src.counterfactual_replay import CounterfactualReplayEngine
import asyncio

async def main():
    # Generate a sample run
    agent = ResearchAgent()
    original_run = await agent.run('What is machine learning?')

    print(f'✅ Original run:')
    print(f'   Run ID: {original_run["run_id"]}')
    print(f'   Answer: {original_run["answer"]["answer"][:50]}...')
    print(f'   Nodes: {[n.node_name for n in original_run["trace"]]}')

    # Create replay engine
    engine = CounterfactualReplayEngine(agent)

    # Test replay: swap retrieve node output
    print(f'\n✅ Counterfactual replay (swap retrieve node):')
    replay = await engine.replay_with_swap(
        original_run=original_run,
        swapped_node_index=1,  # retrieve node
        new_output={"improved_retrieval": True, "documents": []}
    )

    print(f'   Replay ID: {replay["replay_id"]}')
    print(f'   Swapped node: {replay["swapped_node"]}')
    print(f'   Original output: {str(replay["original_output"])[:50]}...')
    print(f'   New output: {str(replay["swapped_input"])[:50]}...')
    print(f'   Outcome changed: {replay["outcome_changed"]}')
    print(f'   Impact: {replay["impact_analysis"]}')

    # Test multiple replays
    print(f'\n✅ Multiple counterfactual variations:')
    variations = [
        {"node_index": 0, "new_output": {"modified_plan": True}},
        {"node_index": 1, "new_output": {"improved_retrieval": True}},
        {"node_index": 2, "new_output": {"better_reasoning": True}},
    ]

    replays = await engine.run_counterfactual_series(original_run, variations)
    for i, r in enumerate(replays, 1):
        print(f'   {i}. Swapped {r["swapped_node"]}: outcome_changed={r["outcome_changed"]}')

if __name__ == '__main__':
    asyncio.run(main())

#!/usr/bin/env python
"""Test agent execution."""

from src.agent import ResearchAgent
import asyncio

async def main():
    agent = ResearchAgent()
    result = await agent.run('What is machine learning?')

    print(f'✅ Agent executed successfully')
    print(f'   Run ID: {result["run_id"]}')
    print(f'   Nodes executed: {len(result["trace"])} steps')
    print(f'   Total latency: {result["metadata"].total_latency_ms:.2f}ms')
    print(f'   Total tokens: {result["metadata"].total_tokens}')
    print(f'   Answer: {str(result["answer"])[:80]}')

    print(f'\n✅ Trace nodes:')
    for i, node in enumerate(result["trace"], 1):
        print(f'   {i}. {node.node_name}: {node.latency_ms:.2f}ms, {sum(node.tokens_used.values())} tokens')

if __name__ == '__main__':
    asyncio.run(main())

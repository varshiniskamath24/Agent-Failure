#!/usr/bin/env python
"""Test failure classifier."""

from src.failure_classifier import RuleBasedClassifier, LLMJudgeClassifier, ClassifierAgreementEvaluator
from src.agent import ResearchAgent
import asyncio

async def main():
    # Generate a sample run
    agent = ResearchAgent()
    run = await agent.run('What is quantum computing?')

    trace = run['trace']
    output = run['answer']

    # Classify with rule-based classifier
    rule_class = RuleBasedClassifier.classify(trace, output)
    print(f'✅ Rule-based classifier:')
    print(f'   Failure mode: {rule_class.primary_failure_mode.value}')
    print(f'   Confidence: {rule_class.confidence:.2f}')
    print(f'   Evidence: {rule_class.evidence[:2]}')

    # Classify with LLM-judge classifier
    llm_class = LLMJudgeClassifier.classify(trace, output)
    print(f'\n✅ LLM-judge classifier:')
    print(f'   Failure mode: {llm_class.primary_failure_mode.value}')
    print(f'   Confidence: {llm_class.confidence:.2f}')
    print(f'   Evidence: {llm_class.evidence[:2]}')

    # Compare
    print(f'\n✅ Classifier agreement:')
    if rule_class.primary_failure_mode == llm_class.primary_failure_mode:
        print(f'   ✅ MATCH: Both detected {rule_class.primary_failure_mode.value}')
    else:
        print(f'   ❌ MISMATCH: Rule-based={rule_class.primary_failure_mode.value}, LLM={llm_class.primary_failure_mode.value}')

if __name__ == '__main__':
    asyncio.run(main())

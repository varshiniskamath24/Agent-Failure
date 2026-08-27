#!/usr/bin/env python
"""Standalone runner for evaluation suite."""

import sys
import asyncio
import logging
from pathlib import Path

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from agent import ResearchAgent
from failure_classifier import (
    RuleBasedClassifier, LLMJudgeClassifier,
    ClassifierAgreementEvaluator, FailureMode
)
from trace_store import TraceStore
from counterfactual_replay import CounterfactualReplayEngine
from evaluation import EvaluationSuite

async def main():
    """Run full evaluation suite."""
    suite = EvaluationSuite(output_dir="traces")

    # Run tests (30 iterations)
    print("\n" + "="*80)
    print("STARTING EVALUATION SUITE")
    print("="*80 + "\n")

    report = await suite.run_test_suite(num_runs=30)
    suite.print_report(report)

    # Run counterfactual studies
    print("\nRunning counterfactual case studies...")
    case_studies = await suite.run_counterfactual_studies()
    print(f"\nGenerated {len(case_studies)} counterfactual case studies\n")

    for i, cs in enumerate(case_studies, 1):
        print(f"Case Study {i}:")
        print(f"  Original Run ID: {cs.get('original_run_id')}")
        print(f"  Failure Mode: {cs.get('original_failure_mode')}")
        print(f"  Flipped Failures: {len(cs.get('flipped_failures', []))}")
        print(f"  Summary: {cs.get('case_summary')}\n")

    print("="*80)
    print("EVALUATION COMPLETE")
    print("="*80)
    print("\nResults saved to:")
    print(f"  - {suite.output_dir / 'evaluation_report.json'}")
    print(f"  - Individual runs in {suite.output_dir}/")
    print(f"  - Case studies in {suite.output_dir}/case_study_*.json")


if __name__ == "__main__":
    asyncio.run(main())

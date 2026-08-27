"""Evaluation suite for agent performance and failure analysis."""

import asyncio
import json
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime
import logging

from agent import ResearchAgent
from failure_classifier import (
    RuleBasedClassifier, LLMJudgeClassifier,
    ClassifierAgreementEvaluator, FailureMode
)
from trace_store import TraceStore
from counterfactual_replay import CounterfactualReplayEngine

logger = logging.getLogger(__name__)

class EvaluationSuite:
    """Run evaluation tests and generate failure-mode reports."""

    def __init__(self, output_dir: str = "traces"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.agent = ResearchAgent()
        self.trace_store = TraceStore(str(self.output_dir / "runs.db"))
        self.replay_engine = CounterfactualReplayEngine(self.agent)
        self.runs = []

    async def run_test_suite(self, num_runs: int = 30) -> Dict[str, Any]:
        """Run N agent executions with various queries."""
        queries = self._generate_test_queries(num_runs)

        logger.info(f"Running {num_runs} agent tests...")

        for i, query in enumerate(queries, 1):
            logger.info(f"Test {i}/{num_runs}: {query}")

            run_result = await self.agent.run(query)

            # Classify failure
            trace = run_result.get("trace", [])
            final_output = run_result.get("answer", {})

            rule_classification = RuleBasedClassifier.classify(trace, final_output)
            llm_classification = LLMJudgeClassifier.classify(trace, final_output)

            # Store run with classification
            run_record = {
                "run_id": run_result.get("run_id"),
                "query": query,
                "metadata": {
                    "run_id": run_result.get("run_id"),
                    "start_time": run_result.get("metadata").start_time if run_result.get("metadata") else datetime.utcnow().isoformat(),
                    "end_time": datetime.utcnow().isoformat(),
                    "total_latency_ms": run_result.get("metadata").total_latency_ms if run_result.get("metadata") else 0,
                    "total_tokens": run_result.get("metadata").total_tokens if run_result.get("metadata") else 0,
                    "nodes_executed": run_result.get("metadata").nodes_executed if run_result.get("metadata") else [],
                    "failure_mode": rule_classification.primary_failure_mode.value,
                    "failure_confidence": rule_classification.confidence,
                    "failure_evidence": rule_classification.evidence,
                },
                "trace": [vars(n) if hasattr(n, '__dict__') else n for n in trace],
                "final_output": final_output,
                "classification": {
                    "rule_based": {
                        "failure_mode": rule_classification.primary_failure_mode.value,
                        "confidence": rule_classification.confidence,
                        "evidence": rule_classification.evidence
                    },
                    "llm_judge": {
                        "failure_mode": llm_classification.primary_failure_mode.value,
                        "confidence": llm_classification.confidence,
                        "evidence": llm_classification.evidence
                    }
                }
            }

            self.runs.append(run_record)

            # Save individual run
            run_file = self.output_dir / f"{run_result.get('run_id')}.json"
            with open(run_file, 'w') as f:
                json.dump(run_record, f, indent=2)

        return self._generate_report()

    def _generate_test_queries(self, num_runs: int) -> List[str]:
        """Generate diverse test queries."""
        base_queries = [
            "What is machine learning and how does it work?",
            "Explain quantum computing principles",
            "What are the causes of climate change?",
            "How does photosynthesis work?",
            "What is cryptocurrency and blockchain?",
            "Explain neural networks in detail",
            "What is dark matter?",
            "How do vaccines work?",
        ]

        # Repeat and cycle through base queries to reach num_runs
        queries = []
        for i in range(num_runs):
            queries.append(base_queries[i % len(base_queries)])

        return queries

    def _generate_report(self) -> Dict[str, Any]:
        """Generate evaluation report."""
        logger.info(f"Generating report for {len(self.runs)} runs...")

        # Compute failure distribution
        failure_dist = ClassifierAgreementEvaluator.failure_mode_distribution(self.runs)

        # Compute agreement rate
        agreement_metrics = ClassifierAgreementEvaluator.evaluate(self.runs)

        # Latency statistics
        latencies = [
            run.get("metadata", {}).get("total_latency_ms", 0)
            for run in self.runs
        ]
        latencies = [l for l in latencies if l > 0]

        tokens = [
            run.get("metadata", {}).get("total_tokens", 0)
            for run in self.runs
        ]
        tokens = [t for t in tokens if t > 0]

        report = {
            "evaluation_date": datetime.utcnow().isoformat(),
            "total_runs": len(self.runs),
            "failure_mode_distribution": failure_dist,
            "classifier_agreement": agreement_metrics,
            "latency_statistics": {
                "mean_ms": sum(latencies) / len(latencies) if latencies else 0,
                "min_ms": min(latencies) if latencies else 0,
                "max_ms": max(latencies) if latencies else 0,
                "median_ms": sorted(latencies)[len(latencies)//2] if latencies else 0,
            },
            "token_statistics": {
                "mean": sum(tokens) / len(tokens) if tokens else 0,
                "total": sum(tokens),
                "max": max(tokens) if tokens else 0,
            },
            "top_failure_modes": sorted(
                [(mode, pct) for mode, pct in failure_dist.items()],
                key=lambda x: x[1],
                reverse=True
            )[:3]
        }

        # Save report
        report_file = self.output_dir / "evaluation_report.json"
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)

        logger.info(f"Report saved to {report_file}")
        return report

    async def run_counterfactual_studies(self) -> List[Dict[str, Any]]:
        """Run counterfactual case studies on selected runs."""
        if not self.runs:
            logger.warning("No runs available for counterfactual studies")
            return []

        case_studies = []

        # Select runs with different failure modes
        failure_modes = {}
        for run in self.runs:
            mode = run.get("metadata", {}).get("failure_mode", "unknown")
            if mode not in failure_modes:
                failure_modes[mode] = run

        # Generate case studies for each failure mode
        for mode, run in list(failure_modes.items())[:3]:
            logger.info(f"Generating case study for: {mode}")

            # Define variations to test
            variations = [
                {"node_index": 0, "new_output": {"modified": True}},
                {"node_index": 1, "new_output": {"improved_retrieval": True}},
                {"node_index": 2, "new_output": {"better_reasoning": True}},
            ]

            replays = await self.replay_engine.run_counterfactual_series(run, variations)

            case_study = self.replay_engine.generate_case_study(run, replays)
            case_studies.append(case_study)

            # Save case study
            case_file = self.output_dir / f"case_study_{mode}.json"
            with open(case_file, 'w') as f:
                json.dump(case_study, f, indent=2)

        return case_studies

    def print_report(self, report: Dict[str, Any]) -> None:
        """Print formatted report."""
        print("\n" + "="*80)
        print("AGENT FAILURE-MODE OBSERVABILITY EVALUATION REPORT")
        print("="*80)
        print(f"\nEvaluation Date: {report.get('evaluation_date')}")
        print(f"Total Runs: {report.get('total_runs')}")

        print("\n--- FAILURE MODE DISTRIBUTION ---")
        for mode, pct in sorted(
            report.get("failure_mode_distribution", {}).items(),
            key=lambda x: x[1],
            reverse=True
        ):
            if pct > 0:
                print(f"  {mode}: {pct:.1f}%")

        print("\n--- CLASSIFIER AGREEMENT ---")
        agreement = report.get("classifier_agreement", {})
        print(f"  Agreement Rate: {agreement.get('agreement_rate', 0)*100:.1f}%")
        print(f"  Matches: {agreement.get('matches')} / {agreement.get('total_runs')}")
        print(f"  Mismatches: {agreement.get('mismatches')}")

        print("\n--- LATENCY STATISTICS ---")
        latency = report.get("latency_statistics", {})
        print(f"  Mean: {latency.get('mean_ms', 0):.2f}ms")
        print(f"  Min: {latency.get('min_ms', 0):.2f}ms")
        print(f"  Max: {latency.get('max_ms', 0):.2f}ms")
        print(f"  Median: {latency.get('median_ms', 0):.2f}ms")

        print("\n" + "="*80 + "\n")


async def main():
    """Run full evaluation suite."""
    suite = EvaluationSuite()

    # Run tests
    report = await suite.run_test_suite(num_runs=30)
    suite.print_report(report)

    # Run counterfactual studies
    case_studies = await suite.run_counterfactual_studies()
    print(f"\nGenerated {len(case_studies)} counterfactual case studies")

    for cs in case_studies:
        print(f"\n  • {cs.get('case_summary')}")


if __name__ == "__main__":
    asyncio.run(main())

"""Failure mode taxonomy, classification, and agreement scoring."""

from enum import Enum
from dataclasses import dataclass
from typing import Dict, List, Tuple, Optional
import re
import logging

logger = logging.getLogger(__name__)

class FailureMode(Enum):
    """Taxonomy of agent failure modes."""
    HALLUCINATION = "hallucination"  # Generated false facts
    WRONG_TOOL = "wrong_tool"  # Selected incorrect tool
    RETRIEVAL_MISS = "retrieval_miss"  # Failed to retrieve needed info
    CONTEXT_OVERFLOW = "context_overflow"  # Exceeded token limit
    INFINITE_LOOP = "infinite_loop"  # Stuck in repetitive loop
    GROUNDING_FAILURE = "grounding_failure"  # Lost connection to original query
    UNKNOWN = "unknown"

@dataclass
class FailureClassification:
    """Result of failure classification."""
    run_id: str
    primary_failure_mode: FailureMode
    confidence: float
    evidence: List[str]
    classifier_type: str  # "rule_based" or "llm_judge"

class RuleBasedClassifier:
    """Heuristic rules for failure classification."""

    RULES = {
        FailureMode.HALLUCINATION: [
            r"(?i)(made up|invented|fabricated|not found|doesn't exist)",
            r"(?i)(contradicts|conflicts with|opposite of)",
            r"(?i)(confident|certain) .{0,20} (but actually|however|in reality)",
        ],
        FailureMode.WRONG_TOOL: [
            r"(?i)(called|invoked|used) .{0,30} (wrong|incorrect|unsuitable)",
            r"(?i)(should have used|should use) .{0,30} instead",
            r"(?i)tool.*?\d+ (failed|error|unavailable)",
        ],
        FailureMode.RETRIEVAL_MISS: [
            r"(?i)(no.*results|empty|no documents)",
            r"(?i)(not found|missing information)",
            r"(?i)(couldn't retrieve|retrieval failed)",
        ],
        FailureMode.CONTEXT_OVERFLOW: [
            r"(?i)(token|context|limit|overflow|exceeded)",
            r"(?i)(truncated|cut off|too long)",
            r"(?i)(max tokens|maximum length)",
        ],
        FailureMode.INFINITE_LOOP: [
            r"(?i)(repeat|loop|cycle|infinite)",
            r"(?i)(same.*again|same.*repeatedly)",
            r"(?i)(stack.*overflow|recursion.*depth)",
        ],
        FailureMode.GROUNDING_FAILURE: [
            r"(?i)(lost track|forgot|original.*question)",
            r"(?i)(drifted|off topic|unrelated)",
            r"(?i)(answer.*not.*about|doesn't address)",
        ],
    }

    @classmethod
    def classify(cls, trace: List[Dict], final_output: Dict) -> FailureClassification:
        """Classify failure using rule-based heuristics."""
        evidence_dict: Dict[FailureMode, List[str]] = {mode: [] for mode in FailureMode}

        # Scan trace and output for evidence
        full_text = str(trace) + " " + str(final_output)

        for failure_mode, patterns in cls.RULES.items():
            for pattern in patterns:
                matches = re.findall(pattern, full_text, re.IGNORECASE)
                if matches:
                    evidence_dict[failure_mode].extend(matches[:2])

        # Find highest-scoring mode
        scores = {mode: len(evidence) for mode, evidence in evidence_dict.items()}
        if not any(scores.values()):
            primary_mode = FailureMode.UNKNOWN
            confidence = 0.0
        else:
            primary_mode = max(scores, key=scores.get)
            confidence = min(0.99, len(evidence_dict[primary_mode]) * 0.3)

        return FailureClassification(
            run_id="unknown",
            primary_failure_mode=primary_mode,
            confidence=confidence,
            evidence=evidence_dict[primary_mode],
            classifier_type="rule_based"
        )


class LLMJudgeClassifier:
    """LLM-based failure classification (simulated without actual LLM calls)."""

    @staticmethod
    def classify(trace: List[Dict], final_output: Dict, llm_response: Optional[str] = None) -> FailureClassification:
        """Classify failure using LLM-as-judge heuristic."""
        # Simulate LLM judgment
        trace_summary = f"{len(trace)} nodes executed"
        output_summary = str(final_output)[:200]

        # Simple heuristic: check for error patterns
        if "error" in output_summary.lower():
            primary_mode = FailureMode.WRONG_TOOL
            confidence = 0.72
        elif "not found" in output_summary.lower():
            primary_mode = FailureMode.RETRIEVAL_MISS
            confidence = 0.80
        elif len(trace) > 10:
            primary_mode = FailureMode.INFINITE_LOOP
            confidence = 0.65
        else:
            primary_mode = FailureMode.UNKNOWN
            confidence = 0.45

        return FailureClassification(
            run_id="unknown",
            primary_failure_mode=primary_mode,
            confidence=confidence,
            evidence=[trace_summary, output_summary],
            classifier_type="llm_judge"
        )


class ClassifierAgreementEvaluator:
    """Measure agreement between rule-based and LLM-judge classifiers."""

    @staticmethod
    def evaluate(runs: List[Dict]) -> Dict[str, float]:
        """Compute agreement metrics across runs."""
        agreements = []
        mismatches = []

        for run in runs:
            trace = run.get("trace", [])
            output = run.get("final_output", {})

            rule_class = RuleBasedClassifier.classify(trace, output)
            llm_class = LLMJudgeClassifier.classify(trace, output)

            match = rule_class.primary_failure_mode == llm_class.primary_failure_mode
            agreements.append(match)

            if not match:
                mismatches.append({
                    "run_id": run.get("run_id"),
                    "rule_based": rule_class.primary_failure_mode.value,
                    "llm_judge": llm_class.primary_failure_mode.value,
                    "confidence_diff": abs(rule_class.confidence - llm_class.confidence)
                })

        agreement_rate = sum(agreements) / len(agreements) if agreements else 0.0

        return {
            "agreement_rate": agreement_rate,
            "total_runs": len(runs),
            "matches": sum(agreements),
            "mismatches": len(mismatches),
            "mismatch_examples": mismatches[:5]
        }

    @staticmethod
    def failure_mode_distribution(runs: List[Dict]) -> Dict[str, float]:
        """Compute distribution of failure modes across runs."""
        mode_counts = {mode.value: 0 for mode in FailureMode}
        mode_counts["unknown"] = 0

        for run in runs:
            trace = run.get("trace", [])
            output = run.get("final_output", {})
            classification = RuleBasedClassifier.classify(trace, output)
            mode_counts[classification.primary_failure_mode.value] += 1

        total = sum(mode_counts.values())
        if total == 0:
            return {mode: 0.0 for mode in mode_counts}

        return {mode: (count / total) * 100 for mode, count in mode_counts.items()}

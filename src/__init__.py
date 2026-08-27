"""Agent Failure-Mode Observability Platform."""

from .agent import ResearchAgent, NodeResult, AgentRunMetadata
from .failure_classifier import (
    FailureMode, FailureClassification,
    RuleBasedClassifier, LLMJudgeClassifier,
    ClassifierAgreementEvaluator
)
from .trace_store import TraceStore
from .counterfactual_replay import CounterfactualReplayEngine
from .metrics import AgentMetrics

__all__ = [
    "ResearchAgent",
    "NodeResult",
    "AgentRunMetadata",
    "FailureMode",
    "FailureClassification",
    "RuleBasedClassifier",
    "LLMJudgeClassifier",
    "ClassifierAgreementEvaluator",
    "TraceStore",
    "CounterfactualReplayEngine",
    "AgentMetrics",
]

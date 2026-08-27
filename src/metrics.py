"""Prometheus metrics collection and export for agent observability."""

from prometheus_client import Counter, Histogram, Gauge, CollectorRegistry, generate_latest
from typing import Dict, List
import logging

logger = logging.getLogger(__name__)

class AgentMetrics:
    """Prometheus metrics for agent observability."""

    def __init__(self):
        self.registry = CollectorRegistry()

        # Counters
        self.runs_total = Counter(
            "agent_runs_total",
            "Total agent runs",
            registry=self.registry
        )
        self.runs_success = Counter(
            "agent_runs_success_total",
            "Successful agent runs",
            registry=self.registry
        )
        self.runs_failed = Counter(
            "agent_runs_failed_total",
            "Failed agent runs",
            registry=self.registry
        )
        self.tool_calls = Counter(
            "agent_tool_calls_total",
            "Total tool calls",
            ["tool_name"],
            registry=self.registry
        )
        self.tool_errors = Counter(
            "agent_tool_errors_total",
            "Tool call errors",
            ["tool_name"],
            registry=self.registry
        )

        # Histograms
        self.node_latency = Histogram(
            "agent_node_latency_ms",
            "Node execution latency",
            ["node_name"],
            buckets=(10, 50, 100, 200, 500, 1000, 2000, 5000),
            registry=self.registry
        )
        self.run_latency = Histogram(
            "agent_run_latency_ms",
            "Total run latency",
            buckets=(100, 500, 1000, 2000, 5000, 10000),
            registry=self.registry
        )
        self.tokens_used = Histogram(
            "agent_tokens_used",
            "Tokens used per run",
            buckets=(100, 500, 1000, 2000, 5000, 10000),
            registry=self.registry
        )

        # Gauges
        self.failure_mode_hallucination = Gauge(
            "agent_failure_mode_hallucination",
            "Hallucination failures",
            registry=self.registry
        )
        self.failure_mode_wrong_tool = Gauge(
            "agent_failure_mode_wrong_tool",
            "Wrong tool failures",
            registry=self.registry
        )
        self.failure_mode_retrieval_miss = Gauge(
            "agent_failure_mode_retrieval_miss",
            "Retrieval miss failures",
            registry=self.registry
        )
        self.failure_mode_context_overflow = Gauge(
            "agent_failure_mode_context_overflow",
            "Context overflow failures",
            registry=self.registry
        )
        self.failure_mode_infinite_loop = Gauge(
            "agent_failure_mode_infinite_loop",
            "Infinite loop failures",
            registry=self.registry
        )
        self.failure_mode_grounding_failure = Gauge(
            "agent_failure_mode_grounding_failure",
            "Grounding failure failures",
            registry=self.registry
        )

        self.classifier_agreement_rate = Gauge(
            "classifier_agreement_rate",
            "Agreement rate between rule-based and LLM classifiers",
            registry=self.registry
        )

    def record_run(self, run: Dict) -> None:
        """Record metrics from a run."""
        self.runs_total.inc()

        metadata = run.get("metadata", {})
        latency = metadata.get("total_latency_ms", 0)
        tokens = metadata.get("total_tokens", 0)

        if run.get("success", False):
            self.runs_success.inc()
        else:
            self.runs_failed.inc()

        self.run_latency.observe(latency)
        if tokens > 0:
            self.tokens_used.observe(tokens)

        # Record per-node metrics
        for node in run.get("trace", []):
            node_name = node.get("node_name", "unknown")
            node_latency = node.get("latency_ms", 0)
            self.node_latency.labels(node_name=node_name).observe(node_latency)

    def record_tool_call(self, tool_name: str, success: bool) -> None:
        """Record tool call metrics."""
        self.tool_calls.labels(tool_name=tool_name).inc()
        if not success:
            self.tool_errors.labels(tool_name=tool_name).inc()

    def update_failure_distribution(self, distribution: Dict[str, float]) -> None:
        """Update failure mode distribution gauges."""
        total = sum(distribution.values())
        if total > 0:
            self.failure_mode_hallucination.set(distribution.get("hallucination", 0))
            self.failure_mode_wrong_tool.set(distribution.get("wrong_tool", 0))
            self.failure_mode_retrieval_miss.set(distribution.get("retrieval_miss", 0))
            self.failure_mode_context_overflow.set(distribution.get("context_overflow", 0))
            self.failure_mode_infinite_loop.set(distribution.get("infinite_loop", 0))
            self.failure_mode_grounding_failure.set(distribution.get("grounding_failure", 0))

    def update_agreement_rate(self, rate: float) -> None:
        """Update classifier agreement rate."""
        self.classifier_agreement_rate.set(rate)

    def export_metrics(self) -> str:
        """Export metrics in Prometheus format."""
        return generate_latest(self.registry).decode('utf-8')

    def get_summary(self) -> Dict[str, any]:
        """Get summary of collected metrics."""
        return {
            "total_runs": int(self.runs_total._value.get()),
            "successful_runs": int(self.runs_success._value.get()),
            "failed_runs": int(self.runs_failed._value.get()),
            "agreement_rate": float(self.classifier_agreement_rate._value.get())
        }

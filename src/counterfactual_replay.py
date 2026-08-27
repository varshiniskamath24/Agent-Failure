"""Counterfactual replay engine: swap node outputs and re-run downstream."""

import copy
import asyncio
from typing import Dict, List, Any, Tuple
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class CounterfactualReplayEngine:
    """Re-run agent pipeline with swapped node outputs to measure impact."""

    def __init__(self, agent):
        """Initialize with reference to agent instance."""
        self.agent = agent

    async def replay_with_swap(
        self,
        original_run: Dict[str, Any],
        swapped_node_index: int,
        new_output: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Re-run agent from a specific node with modified output.

        Args:
            original_run: Original agent run record
            swapped_node_index: Index of node to swap (0-based)
            new_output: New output data to inject at this node

        Returns:
            Replay result with before/after comparison
        """
        replay_id = f"replay_{datetime.utcnow().timestamp()}"
        original_trace = original_run.get("trace", [])

        if swapped_node_index >= len(original_trace):
            return {
                "replay_id": replay_id,
                "error": f"Invalid node index: {swapped_node_index}",
                "success": False
            }

        swapped_node = original_trace[swapped_node_index]
        # Handle both dict and dataclass formats
        if hasattr(swapped_node, 'node_name'):
            node_name = swapped_node.node_name
            original_output = swapped_node.output_data or {}
        else:
            node_name = swapped_node.get("node_name")
            original_output = swapped_node.get("output_data", {})

        logger.info(f"Replaying from node '{node_name}' (index {swapped_node_index})")
        logger.info(f"Original output: {original_output}")
        logger.info(f"New output: {new_output}")

        # Simulate re-running downstream nodes
        downstream_outputs = {}

        # Re-run nodes after swap point
        for i in range(swapped_node_index + 1, len(original_trace)):
            downstream_node = original_trace[i]
            # Handle both dict and dataclass formats
            if hasattr(downstream_node, 'node_name'):
                node_name_downstream = downstream_node.node_name
            else:
                node_name_downstream = downstream_node.get("node_name")

            # Simulate execution with modified upstream output
            simulated_output = self._simulate_node_with_input(
                node_name_downstream,
                new_output if i == swapped_node_index + 1 else downstream_outputs.get(node_name_downstream)
            )
            downstream_outputs[node_name_downstream] = simulated_output

        # Compare outcomes
        original_final = original_run.get("final_output", {})
        last_node = original_trace[-1]
        last_node_name = last_node.node_name if hasattr(last_node, 'node_name') else last_node.get("node_name")
        new_final = downstream_outputs.get(last_node_name, {})
        outcome_changed = original_final != new_final

        return {
            "replay_id": replay_id,
            "source_run_id": original_run.get("run_id"),
            "swapped_node": node_name,
            "swapped_node_index": swapped_node_index,
            "original_output": original_output,
            "swapped_input": new_output,
            "downstream_outputs": downstream_outputs,
            "original_final_output": original_final,
            "new_final_output": new_final,
            "outcome_changed": outcome_changed,
            "impact_analysis": self._analyze_impact(
                original_final, new_final, outcome_changed
            ),
            "success": True
        }

    def _simulate_node_with_input(self, node_name: str, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Simulate node execution with given input."""
        # Deterministic simulation based on node type and input
        if node_name == "plan":
            return {
                "sub_questions": input_data.get("sub_questions", ["Q1", "Q2", "Q3"]),
                "strategy": "decompose-and-conquer"
            }
        elif node_name == "retrieve":
            return {
                "documents": [
                    {"id": f"doc_{i}", "content": f"Content {i}", "relevance": 0.85}
                    for i in range(len(input_data.get("sub_questions", [])))
                ],
                "total_docs": len(input_data.get("sub_questions", [])),
                "retrieval_source": "simulated"
            }
        elif node_name == "reason":
            return {
                "interpretations": [
                    f"Interpretation {i}" for i in range(3)
                ],
                "confidence_scores": [0.80, 0.75, 0.70],
                "logic_chain": "Simulated reasoning"
            }
        elif node_name == "tool_call":
            return {
                "tool_selected": "web_search",
                "tool_input": {"query": "simulated", "num_results": 5},
                "tool_result": "Simulated search results",
                "success": True
            }
        elif node_name == "synthesize":
            return {
                "answer": "Synthesized answer from counterfactual",
                "confidence": 0.82,
                "sources_used": 3,
                "methodology": "modified-source reasoning"
            }
        else:
            return {"simulated": True}

    def _analyze_impact(self, original: Dict, new: Dict, changed: bool) -> Dict[str, Any]:
        """Analyze impact of the swap on final output."""
        impact = {
            "outcome_changed": changed,
            "key_differences": []
        }

        if changed:
            original_answer = str(original.get("answer", "")).lower()
            new_answer = str(new.get("answer", "")).lower()

            # Detect if meaning changed
            if original_answer != new_answer:
                impact["key_differences"].append("Final answer differs")

            orig_conf = original.get("confidence", 0)
            new_conf = new.get("confidence", 0)
            if abs(orig_conf - new_conf) > 0.05:
                impact["key_differences"].append(
                    f"Confidence changed: {orig_conf:.2f} → {new_conf:.2f}"
                )

        return impact

    async def run_counterfactual_series(
        self,
        original_run: Dict[str, Any],
        variations: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Run multiple counterfactual variations on single run."""
        results = []

        for var in variations:
            node_index = var.get("node_index")
            new_output = var.get("new_output")

            result = await self.replay_with_swap(original_run, node_index, new_output)
            results.append(result)

        return results

    def generate_case_study(
        self,
        original_run: Dict[str, Any],
        replays: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Generate a counterfactual case study."""
        case_study = {
            "original_run_id": original_run.get("run_id"),
            "original_outcome": original_run.get("final_output"),
            "original_failure_mode": original_run.get("metadata", {}).get("failure_mode"),
            "replays": replays,
            "flipped_failures": [
                r for r in replays
                if r.get("outcome_changed", False)
                and r.get("success", False)
            ],
            "case_summary": ""
        }

        # Generate summary
        flipped_count = len(case_study["flipped_failures"])
        if flipped_count > 0:
            case_study["case_summary"] = (
                f"By modifying {flipped_count} node(s), the original failure "
                f"({case_study['original_failure_mode']}) could have been resolved."
            )
        else:
            case_study["case_summary"] = (
                f"No single node modification fixed the original failure "
                f"({case_study['original_failure_mode']})."
            )

        return case_study

"""Multi-step LangGraph research assistant agent with observability instrumentation."""

import asyncio
import time
from typing import Any, Dict, List, Optional
from datetime import datetime
from dataclasses import dataclass, asdict
import json
import logging

logger = logging.getLogger(__name__)

@dataclass
class NodeResult:
    """Result from a single agent node execution."""
    node_name: str
    input_data: Dict[str, Any]
    output_data: Dict[str, Any]
    latency_ms: float
    timestamp: str
    tokens_used: Optional[Dict[str, int]] = None
    error: Optional[str] = None

@dataclass
class AgentRunMetadata:
    """Metadata for a complete agent run."""
    run_id: str
    start_time: str
    end_time: str
    total_latency_ms: float
    nodes_executed: List[str]
    total_tokens: int
    failure_mode: Optional[str] = None
    failure_reason: Optional[str] = None

class ResearchAgent:
    """Multi-step research agent: Plan → Retrieve → Reason → Tool Call → Synthesize."""

    def __init__(self, agent_id: str = "research-agent-v1", enable_tracing: bool = True):
        self.agent_id = agent_id
        self.enable_tracing = enable_tracing
        self.run_history: List[Dict[str, Any]] = []
        self.current_trace: List[NodeResult] = []

    async def plan(self, query: str) -> Dict[str, Any]:
        """Step 1: Break down the query into sub-questions."""
        start = time.time()
        try:
            # Simulate planning
            plan_output = {
                "query": query,
                "sub_questions": [
                    f"What is the main topic of: {query}?",
                    f"What are the key aspects of: {query}?",
                    f"What evidence supports: {query}?"
                ],
                "strategy": "decompose-and-conquer"
            }
            latency = (time.time() - start) * 1000

            node_result = NodeResult(
                node_name="plan",
                input_data={"query": query},
                output_data=plan_output,
                latency_ms=latency,
                timestamp=datetime.utcnow().isoformat(),
                tokens_used={"input": 20, "output": 50}
            )
            self.current_trace.append(node_result)
            return plan_output
        except Exception as e:
            logger.error(f"Plan node failed: {e}")
            raise

    async def retrieve(self, sub_questions: List[str]) -> Dict[str, Any]:
        """Step 2: Retrieve relevant documents/context for each sub-question."""
        start = time.time()
        try:
            retrieval_results = {
                "documents": [
                    {"id": f"doc_{i}", "content": f"Content for: {q}", "relevance": 0.95}
                    for i, q in enumerate(sub_questions)
                ],
                "total_docs": len(sub_questions),
                "retrieval_source": "vector-db"
            }
            latency = (time.time() - start) * 1000

            node_result = NodeResult(
                node_name="retrieve",
                input_data={"sub_questions": sub_questions},
                output_data=retrieval_results,
                latency_ms=latency,
                timestamp=datetime.utcnow().isoformat(),
                tokens_used={"input": 100, "output": 200}
            )
            self.current_trace.append(node_result)
            return retrieval_results
        except Exception as e:
            logger.error(f"Retrieve node failed: {e}")
            raise

    async def reason(self, documents: List[Dict], sub_questions: List[str]) -> Dict[str, Any]:
        """Step 3: Reason over retrieved documents."""
        start = time.time()
        try:
            reasoning_output = {
                "interpretations": [
                    f"Analysis of {q}: Supporting evidence found"
                    for q in sub_questions
                ],
                "confidence_scores": [0.85, 0.80, 0.75],
                "logic_chain": "Deductive reasoning from retrieved facts"
            }
            latency = (time.time() - start) * 1000

            node_result = NodeResult(
                node_name="reason",
                input_data={"doc_count": len(documents), "question_count": len(sub_questions)},
                output_data=reasoning_output,
                latency_ms=latency,
                timestamp=datetime.utcnow().isoformat(),
                tokens_used={"input": 150, "output": 120}
            )
            self.current_trace.append(node_result)
            return reasoning_output
        except Exception as e:
            logger.error(f"Reason node failed: {e}")
            raise

    async def tool_call(self, reasoning: Dict[str, Any], query: str) -> Dict[str, Any]:
        """Step 4: Decide and call appropriate tool."""
        start = time.time()
        try:
            tool_output = {
                "tool_selected": "web_search",
                "tool_input": {"query": query, "num_results": 5},
                "tool_result": f"Search results for: {query}",
                "success": True
            }
            latency = (time.time() - start) * 1000

            node_result = NodeResult(
                node_name="tool_call",
                input_data={"reasoning_summary": "Analyzed findings"},
                output_data=tool_output,
                latency_ms=latency,
                timestamp=datetime.utcnow().isoformat(),
                tokens_used={"input": 80, "output": 90}
            )
            self.current_trace.append(node_result)
            return tool_output
        except Exception as e:
            logger.error(f"Tool call node failed: {e}")
            raise

    async def synthesize(self, plan: Dict, retrieval: Dict, reasoning: Dict, tool_result: Dict) -> Dict[str, Any]:
        """Step 5: Synthesize final answer."""
        start = time.time()
        try:
            final_answer = {
                "answer": "Synthesized answer combining all sources",
                "confidence": 0.87,
                "sources_used": len(retrieval.get("documents", [])),
                "methodology": "multi-source reasoning"
            }
            latency = (time.time() - start) * 1000

            node_result = NodeResult(
                node_name="synthesize",
                input_data={"stages_completed": 4},
                output_data=final_answer,
                latency_ms=latency,
                timestamp=datetime.utcnow().isoformat(),
                tokens_used={"input": 60, "output": 150}
            )
            self.current_trace.append(node_result)
            return final_answer
        except Exception as e:
            logger.error(f"Synthesize node failed: {e}")
            raise

    async def run(self, query: str) -> Dict[str, Any]:
        """Execute full agent pipeline."""
        run_id = f"run_{datetime.utcnow().timestamp()}"
        start_time = datetime.utcnow()
        self.current_trace = []

        try:
            # Execute pipeline
            plan_out = await self.plan(query)
            retrieval_out = await self.retrieve(plan_out["sub_questions"])
            reasoning_out = await self.reason(retrieval_out["documents"], plan_out["sub_questions"])
            tool_out = await self.tool_call(reasoning_out, query)
            final_out = await self.synthesize(plan_out, retrieval_out, reasoning_out, tool_out)

            # Compute metadata
            end_time = datetime.utcnow()
            total_latency = sum(node.latency_ms for node in self.current_trace)
            total_tokens = sum(
                sum(node.tokens_used.values())
                for node in self.current_trace
                if node.tokens_used
            )

            metadata = AgentRunMetadata(
                run_id=run_id,
                start_time=start_time.isoformat(),
                end_time=end_time.isoformat(),
                total_latency_ms=total_latency,
                nodes_executed=[node.node_name for node in self.current_trace],
                total_tokens=total_tokens
            )

            # Store run
            run_record = {
                "metadata": asdict(metadata),
                "trace": [asdict(node) for node in self.current_trace],
                "final_output": final_out
            }
            self.run_history.append(run_record)

            return {
                "success": True,
                "run_id": run_id,
                "answer": final_out,
                "trace": self.current_trace,
                "metadata": metadata
            }
        except Exception as e:
            logger.error(f"Agent run failed: {e}")
            return {
                "success": False,
                "run_id": run_id,
                "error": str(e),
                "trace": self.current_trace
            }

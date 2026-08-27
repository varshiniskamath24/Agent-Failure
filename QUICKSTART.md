# Quick Start Guide

## 5-Minute Setup

```bash
# Activate venv
cd Project2
.\venv\Scripts\Activate.ps1

# Run 30-run evaluation (60 seconds)
python run_evaluation.py

# View results
cat traces\evaluation_report.json
```

## Core Concepts (30-second intro)

| Component | Purpose | File |
|-----------|---------|------|
| **Agent** | 5-step pipeline (plan→retrieve→reason→tool→synthesize) | `src/agent.py` |
| **Classifier** | Detects failure mode (6 types) using 2 methods | `src/failure_classifier.py` |
| **Replay Engine** | Swaps node output, re-runs downstream | `src/counterfactual_replay.py` |
| **Dashboard** | Real-time UI with 4 tabs | `dashboards/app.py` |
| **Evaluation** | Test harness + reporter | `run_evaluation.py` |

## Common Tasks

### Run Agent Once
```python
from src.agent import ResearchAgent
import asyncio

agent = ResearchAgent()
result = asyncio.run(agent.run("Your question here?"))

# result.trace = list of NodeResult (node name, I/O, latency, tokens)
# result.answer = final output
# result.metadata = total_latency_ms, total_tokens
```

### Classify a Run
```python
from src.failure_classifier import RuleBasedClassifier

classification = RuleBasedClassifier.classify(
    trace=result['trace'],
    output=result['answer']
)

print(f"Mode: {classification.primary_failure_mode}")
print(f"Confidence: {classification.confidence}")
print(f"Evidence: {classification.evidence}")
```

### Run Counterfactual Replay
```python
from src.counterfactual_replay import CounterfactualReplayEngine
from src.trace_store import TraceStore

store = TraceStore()
original_run = store.get_run("run_12345")

engine = CounterfactualReplayEngine(agent)
replay = await engine.replay_with_swap(
    original_run=original_run,
    swapped_node_index=2,  # Swap "reason" node
    new_output={"better_analysis": True}
)

print(f"Outcome changed: {replay['outcome_changed']}")
```

### Launch Dashboard
```bash
streamlit run dashboards/app.py
# → http://localhost:8501
# Select run → explore trace → run counterfactual
```

### Generate Report
```bash
python run_evaluation.py
# → Generates: traces/evaluation_report.json
# → Plus 30 run traces
# → Plus 3 case studies
```

## Output Files

**After `python run_evaluation.py`**:

```
traces/
├── evaluation_report.json       ← Overall metrics
├── case_study_context_overflow.json  ← Failure-flip analysis
├── run_*.json                   ← Individual run details (30 files)
└── runs.db                      ← SQLite store (query-able)
```

**Key fields in evaluation_report.json**:
```json
{
  "total_runs": 30,
  "failure_mode_distribution": {
    "hallucination": 0.0,
    "context_overflow": 100.0,
    ...
  },
  "classifier_agreement": {
    "agreement_rate": 0.0,
    "mismatches": 30,
    "mismatch_examples": [...]
  },
  "latency_statistics": {
    "mean_ms": 0.015,
    "median_ms": 0.011
  }
}
```

## Failure Modes (Remember These)

```
1. HALLUCINATION       → LLM made up facts
2. WRONG_TOOL          → Selected wrong tool/API
3. RETRIEVAL_MISS      → Couldn't find needed info
4. CONTEXT_OVERFLOW    → Exceeded token limit
5. INFINITE_LOOP       → Stuck in repetition
6. GROUNDING_FAILURE   → Lost original question
```

## Debugging Checklist

**Agent gives wrong answer?**
- Check trace: Are all 5 nodes executing? → Look at node outputs
- Check classification: Is failure mode correct? → Affects fix strategy
- Run counterfactual: Swap retrieval output → would it change answer?

**Classifier disagrees on failure mode?**
- Rule-based: Fast, pattern-based (high confidence if patterns match)
- LLM-judge: Semantic (needs real LLM integration to improve)
- Check mismatch_examples in report → tune classifier

**Latency too high?**
- Identify slow nodes: Look at latency_statistics per node
- Likely culprit: Retrieve (10-100ms in production)
- Fix: Add caching, parallelize tool calls

**Token usage exploding?**
- Check token_statistics in report
- Identify high-token nodes: Usually synthesis (summary step)
- Fix: Implement token budgets per node, summarize mid-pipeline

## Architecture at a Glance

```
Input Query
    ↓
[Agent: 5-step pipeline]
    ├─ Plan
    ├─ Retrieve
    ├─ Reason
    ├─ Tool Call
    └─ Synthesize
    ↓
[Tracing: I/O, latency, tokens]
    ↓
[Classification: Rule-based + LLM-judge]
    ├─ Failure mode detected
    └─ Confidence scored
    ↓
[Metrics: Prometheus format]
    ├─ Run counts
    ├─ Latency histogram
    └─ Failure distribution
    ↓
[Storage: SQLite + JSON]
    ├─ Trace store (queryable)
    └─ Individual runs (analysis)
    ↓
[Counterfactual Replay]
    └─ Swap node → Re-run → Measure impact
    ↓
[Dashboard: Streamlit]
    └─ 4 tabs (overview, trace, classification, replay)
```

## Performance Targets

| Metric | Target | Current | Status |
|--------|--------|---------|--------|
| Runs/hour | 1000 | 3600+ (sim) | ✅ Excellent |
| Latency (p50) | <500ms | 0.01ms (sim) | ✅ Excellent |
| Latency (p99) | <2000ms | 0.06ms (sim) | ✅ Excellent |
| Classifier agreement | >80% | 0% | ⚠️ Needs tuning |
| Storage per run | <100KB | ~5KB | ✅ Excellent |
| Dashboard load | <2s | instant | ✅ Excellent |

*Note: Simulation overhead only. Real agent with LLM calls: 100-1000x slower.*

## Gotchas & Tips

✅ **Do**:
- Use async/await for agent.run() (it's a coroutine)
- Check trace before assuming failure (node outputs matter)
- Read agreement mismatch examples (diagnostic gold mine)
- Run counterfactuals on different failure modes (find patterns)

❌ **Don't**:
- Call agent.run() without await (will hang)
- Assume classifier always right (agreement tells you reliability)
- Ignore latency_statistics (shows bottlenecks)
- Skip case studies (contain actionable insights)

## Next Steps

1. **Explore**: Open `traces/evaluation_report.json` → read failure distribution
2. **Replicate**: Run `python run_evaluation.py` → produces same report structure
3. **Customize**: Add your own queries in `src/evaluation.py` line 120
4. **Integrate**: Swap agent.py with real LangGraph agent
5. **Deploy**: Follow "Production Deployment" in README.md

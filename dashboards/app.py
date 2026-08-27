"""Streamlit dashboard for agent observability and failure mode visualization."""

import sys
sys.path.insert(0, '..')

try:
    import streamlit as st
    import plotly.graph_objects as go
    import plotly.express as px
except ImportError:
    st = None

from pathlib import Path
import json
from datetime import datetime

# Configure page
if st:
    st.set_page_config(
        page_title="Agent Failure-Mode Observability",
        page_icon="📊",
        layout="wide"
    )

    st.title("🔍 Agent Failure-Mode Observability Dashboard")
    st.markdown("Real-time monitoring and debugging for multi-step LangGraph agents")

    # Load trace data
    traces_dir = Path("../traces")
    trace_files = list(traces_dir.glob("*.json")) if traces_dir.exists() else []

    if not trace_files:
        st.warning("No trace data available. Run agent first.")
        st.stop()

    # Sidebar
    st.sidebar.header("Filters & Options")
    selected_run = st.sidebar.selectbox(
        "Select Run",
        [f.stem for f in trace_files],
        key="run_selector"
    )

    # Load selected run
    run_file = traces_dir / f"{selected_run}.json"
    if run_file.exists():
        with open(run_file) as f:
            run_data = json.load(f)
    else:
        st.error("Run data not found")
        st.stop()

    # Main tabs
    tab1, tab2, tab3, tab4 = st.tabs([
        "📈 Overview",
        "🔗 Trace Analysis",
        "❌ Failure Classification",
        "🔄 Counterfactual Replay"
    ])

    with tab1:
        st.header("Run Overview")

        metadata = run_data.get("metadata", {})
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric("Run ID", metadata.get("run_id", "N/A")[:8])
        with col2:
            st.metric("Total Latency", f"{metadata.get('total_latency_ms', 0):.0f}ms")
        with col3:
            st.metric("Tokens Used", f"{metadata.get('total_tokens', 0):,}")
        with col4:
            st.metric("Nodes Executed", len(metadata.get("nodes_executed", [])))

        # Latency breakdown
        st.subheader("Node Latency Breakdown")
        trace = run_data.get("trace", [])
        if trace:
            latencies = [
                {"node": n.get("node_name"), "latency_ms": n.get("latency_ms", 0)}
                for n in trace
            ]
            df = pd.DataFrame(latencies)
            fig = px.bar(
                df,
                x="node",
                y="latency_ms",
                title="Latency by Node",
                labels={"node": "Node", "latency_ms": "Latency (ms)"}
            )
            st.plotly_chart(fig, use_container_width=True)

    with tab2:
        st.header("Trace Analysis")

        st.subheader("Execution Timeline")
        trace = run_data.get("trace", [])

        if trace:
            for i, node in enumerate(trace, 1):
                with st.expander(f"Node {i}: {node.get('node_name', 'Unknown')}"):
                    col1, col2 = st.columns(2)
                    with col1:
                        st.write("**Input:**")
                        st.json(node.get("input_data", {}))
                    with col2:
                        st.write("**Output:**")
                        st.json(node.get("output_data", {}))

                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric(
                            "Latency",
                            f"{node.get('latency_ms', 0):.2f}ms"
                        )
                    with col2:
                        tokens = node.get("tokens_used", {})
                        total = sum(tokens.values()) if tokens else 0
                        st.metric("Tokens", total)
                    with col3:
                        st.metric("Timestamp", node.get("timestamp", "N/A")[:10])

    with tab3:
        st.header("Failure Classification")

        failure_mode = metadata.get("failure_mode", "UNKNOWN")
        confidence = metadata.get("failure_confidence", 0.0)

        st.metric(
            "Primary Failure Mode",
            failure_mode,
            delta=f"{confidence*100:.0f}% confidence"
        )

        st.subheader("Failure Taxonomy")
        taxonomy = {
            "Hallucination": "Generated false facts not in source material",
            "Wrong Tool": "Selected/called inappropriate tool",
            "Retrieval Miss": "Failed to retrieve necessary information",
            "Context Overflow": "Exceeded token/context limits",
            "Infinite Loop": "Stuck in repetitive pattern",
            "Grounding Failure": "Lost connection to original query"
        }

        for mode, description in taxonomy.items():
            st.write(f"**{mode}**: {description}")

        st.subheader("Evidence")
        evidence = metadata.get("failure_evidence", [])
        if evidence:
            for item in evidence:
                st.write(f"• {item}")

    with tab4:
        st.header("Counterfactual Replay")
        st.info("Swap a node's output and see how it affects downstream results")

        if trace:
            node_names = [n.get("node_name") for n in trace]
            selected_node = st.selectbox("Select node to swap:", node_names)
            node_idx = node_names.index(selected_node)

            st.subheader(f"Original Output: {selected_node}")
            original_output = trace[node_idx].get("output_data", {})
            st.json(original_output)

            st.subheader("New Output (for replay)")
            # Allow user to modify output
            new_output_text = st.text_area(
                "Modified output JSON:",
                value=json.dumps(original_output, indent=2),
                height=200
            )

            if st.button("▶️ Run Counterfactual"):
                try:
                    new_output = json.loads(new_output_text)
                    st.success(f"Replayed from '{selected_node}' node")
                    st.info("Downstream impact analysis would show here")
                except json.JSONDecodeError:
                    st.error("Invalid JSON in new output")

else:
    print("Streamlit not installed. Install with: pip install streamlit plotly")

# Helper imports
try:
    import pandas as pd
except ImportError:
    pd = None

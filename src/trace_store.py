"""Trace storage and retrieval for counterfactual debugging."""

import json
import sqlite3
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class TraceStore:
    """SQLite-backed trace storage with replay capabilities."""

    def __init__(self, db_path: str = "traces/runs.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self):
        """Initialize database schema."""
        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS runs (
                run_id TEXT PRIMARY KEY,
                start_time TEXT,
                end_time TEXT,
                total_latency_ms REAL,
                total_tokens INTEGER,
                failure_mode TEXT,
                trace_json TEXT,
                output_json TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS nodes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id TEXT,
                node_name TEXT,
                input_json TEXT,
                output_json TEXT,
                latency_ms REAL,
                tokens_used INTEGER,
                timestamp TEXT,
                FOREIGN KEY(run_id) REFERENCES runs(run_id)
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS replays (
                replay_id TEXT PRIMARY KEY,
                source_run_id TEXT,
                swapped_node TEXT,
                swapped_input TEXT,
                swapped_output TEXT,
                downstream_output_json TEXT,
                outcome_changed BOOLEAN,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(source_run_id) REFERENCES runs(run_id)
            )
        """)

        conn.commit()
        conn.close()

    def store_run(self, run_record: Dict[str, Any]) -> str:
        """Store complete run with metadata."""
        run_id = run_record["metadata"]["run_id"]
        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()

        try:
            cursor.execute("""
                INSERT INTO runs (
                    run_id, start_time, end_time, total_latency_ms, total_tokens,
                    failure_mode, trace_json, output_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                run_id,
                run_record["metadata"]["start_time"],
                run_record["metadata"]["end_time"],
                run_record["metadata"]["total_latency_ms"],
                run_record["metadata"]["total_tokens"],
                run_record["metadata"].get("failure_mode"),
                json.dumps([asdict(n) if hasattr(n, '__dict__') else n for n in run_record.get("trace", [])]),
                json.dumps(run_record["final_output"])
            ))

            # Store individual nodes
            for i, node in enumerate(run_record.get("trace", [])):
                node_dict = asdict(node) if hasattr(node, '__dict__') else node
                cursor.execute("""
                    INSERT INTO nodes (
                        run_id, node_name, input_json, output_json, latency_ms, tokens_used, timestamp
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    run_id,
                    node_dict.get("node_name"),
                    json.dumps(node_dict.get("input_data", {})),
                    json.dumps(node_dict.get("output_data", {})),
                    node_dict.get("latency_ms", 0),
                    sum(node_dict.get("tokens_used", {}).values())
                    if node_dict.get("tokens_used") else 0,
                    node_dict.get("timestamp")
                ))

            conn.commit()
            return run_id
        finally:
            conn.close()

    def get_run(self, run_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve complete run record."""
        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()

        try:
            cursor.execute("SELECT * FROM runs WHERE run_id = ?", (run_id,))
            row = cursor.fetchone()

            if not row:
                return None

            cursor.execute("SELECT * FROM nodes WHERE run_id = ?", (run_id,))
            nodes = cursor.fetchall()

            return {
                "run_id": row[0],
                "metadata": {
                    "start_time": row[1],
                    "end_time": row[2],
                    "total_latency_ms": row[3],
                    "total_tokens": row[4],
                    "failure_mode": row[5]
                },
                "trace": [
                    {
                        "node_name": n[2],
                        "input_data": json.loads(n[3]),
                        "output_data": json.loads(n[4]),
                        "latency_ms": n[5],
                        "tokens_used": n[6]
                    }
                    for n in nodes
                ],
                "output": json.loads(row[7])
            }
        finally:
            conn.close()

    def list_runs(self, limit: int = 100) -> List[str]:
        """List all run IDs."""
        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()

        try:
            cursor.execute("SELECT run_id FROM runs ORDER BY created_at DESC LIMIT ?", (limit,))
            return [row[0] for row in cursor.fetchall()]
        finally:
            conn.close()

    def store_replay(self, replay_record: Dict[str, Any]) -> str:
        """Store counterfactual replay result."""
        replay_id = replay_record["replay_id"]
        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()

        try:
            cursor.execute("""
                INSERT INTO replays (
                    replay_id, source_run_id, swapped_node, swapped_input,
                    swapped_output, downstream_output_json, outcome_changed
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                replay_id,
                replay_record["source_run_id"],
                replay_record["swapped_node"],
                json.dumps(replay_record.get("swapped_input", {})),
                json.dumps(replay_record.get("swapped_output", {})),
                json.dumps(replay_record["downstream_output"]),
                replay_record.get("outcome_changed", False)
            ))

            conn.commit()
            return replay_id
        finally:
            conn.close()

    def get_replay(self, replay_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve replay result."""
        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()

        try:
            cursor.execute("SELECT * FROM replays WHERE replay_id = ?", (replay_id,))
            row = cursor.fetchone()

            if not row:
                return None

            return {
                "replay_id": row[0],
                "source_run_id": row[1],
                "swapped_node": row[2],
                "swapped_input": json.loads(row[3]),
                "swapped_output": json.loads(row[4]),
                "downstream_output": json.loads(row[5]),
                "outcome_changed": row[6]
            }
        finally:
            conn.close()


def asdict(obj):
    """Convert dataclass to dict."""
    if hasattr(obj, '__dataclass_fields__'):
        return {
            field: getattr(obj, field)
            for field in obj.__dataclass_fields__
        }
    return obj

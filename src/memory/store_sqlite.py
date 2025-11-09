"""
Optional SQLite Memory Store - Persists scan results between runs.
"""
import sqlite3
import json
from typing import Dict, List, Any, Optional
from datetime import datetime
import os


class SQLiteMemoryStore:
    """SQLite-based persistent memory store for scan results."""
    
    def __init__(self, db_path: str = "vapt_scans.db"):
        """
        Initialize SQLite memory store.
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self._init_database()
    
    def _init_database(self) -> None:
        """Initialize database schema."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create scans table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS scans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                target TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                findings_json TEXT NOT NULL,
                goal TEXT,
                tool_results_json TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create index for faster lookups
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_target_timestamp 
            ON scans(target, timestamp DESC)
        """)
        
        conn.commit()
        conn.close()
    
    def save_scan(self, target: str, findings: List[Dict[str, Any]], 
                  goal: Optional[str] = None, tool_results: Optional[Dict[str, Any]] = None) -> int:
        """
        Save a scan result to the database.
        
        Returns:
            ID of the saved scan
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        timestamp = datetime.now().isoformat()
        findings_json = json.dumps(findings)
        tool_results_json = json.dumps(tool_results) if tool_results else None
        
        cursor.execute("""
            INSERT INTO scans (target, timestamp, findings_json, goal, tool_results_json)
            VALUES (?, ?, ?, ?, ?)
        """, (target, timestamp, findings_json, goal, tool_results_json))
        
        scan_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return scan_id
    
    def get_last_scan(self, target: str) -> Optional[Dict[str, Any]]:
        """Get the most recent scan for a target."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT * FROM scans 
            WHERE target = ? 
            ORDER BY timestamp DESC 
            LIMIT 1
        """, (target,))
        
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return {
                "id": row["id"],
                "target": row["target"],
                "timestamp": row["timestamp"],
                "findings": json.loads(row["findings_json"]),
                "goal": row["goal"],
                "tool_results": json.loads(row["tool_results_json"]) if row["tool_results_json"] else None
            }
        
        return None
    
    def compare_last_run(self, target: str, current_findings: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Compare current findings with the last scan for a target.
        
        Returns:
            Dict with new_findings, resolved_findings, and unchanged_findings
        """
        last_scan = self.get_last_scan(target)
        
        if not last_scan:
            return {
                "new_findings": current_findings,
                "resolved_findings": [],
                "unchanged_findings": [],
                "is_first_scan": True
            }
        
        last_findings = last_scan["findings"]
        
        # Create sets for comparison (using type + description as unique identifier)
        def finding_key(f):
            return (f.get("type", ""), f.get("description", ""), f.get("severity", ""))
        
        current_keys = {finding_key(f) for f in current_findings}
        last_keys = {finding_key(f) for f in last_findings}
        
        new_findings = [f for f in current_findings if finding_key(f) not in last_keys]
        resolved_findings = [f for f in last_findings if finding_key(f) not in current_keys]
        unchanged_findings = [f for f in current_findings if finding_key(f) in last_keys]
        
        return {
            "new_findings": new_findings,
            "resolved_findings": resolved_findings,
            "unchanged_findings": unchanged_findings,
            "is_first_scan": False,
            "last_scan_timestamp": last_scan["timestamp"]
        }
    
    def get_scan_history(self, target: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Get scan history for a target."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT * FROM scans 
            WHERE target = ? 
            ORDER BY timestamp DESC 
            LIMIT ?
        """, (target, limit))
        
        rows = cursor.fetchall()
        conn.close()
        
        scans = []
        for row in rows:
            scans.append({
                "id": row["id"],
                "target": row["target"],
                "timestamp": row["timestamp"],
                "findings": json.loads(row["findings_json"]),
                "goal": row["goal"]
            })
        
        return scans


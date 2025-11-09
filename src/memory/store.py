"""
Memory Store - Tracks scan results and context across the session.
"""
import json
from typing import Dict, List, Any, Optional
from datetime import datetime


class MemoryStore:
    """Stores scan results, context, and execution history."""
    
    def __init__(self):
        self.context: Dict[str, Any] = {
            "goal": None,
            "target": None,
            "findings": [],
            "execution_history": [],
            "tool_results": {},
            "skipped_tools": [],
            "metadata": {
                "start_time": datetime.now().isoformat(),
                "last_update": None
            }
        }
    
    def set_goal(self, goal: str) -> None:
        """Store the high-level goal."""
        self.context["goal"] = goal
        self._update_timestamp()
    
    def set_target(self, target: str) -> None:
        """Store the target being scanned."""
        self.context["target"] = target
        self._update_timestamp()
    
    def add_finding(self, finding: Dict[str, Any]) -> None:
        """Add a security finding to the store."""
        finding["timestamp"] = datetime.now().isoformat()
        self.context["findings"].append(finding)
        self._update_timestamp()
    
    def add_execution_step(self, step: Dict[str, Any]) -> None:
        """Record an execution step (tool invocation)."""
        step["timestamp"] = datetime.now().isoformat()
        self.context["execution_history"].append(step)
        self._update_timestamp()
    
    def store_tool_result(self, tool_name: str, result: Dict[str, Any]) -> None:
        """Store result from a tool execution."""
        self.context["tool_results"][tool_name] = result
        self._update_timestamp()
    
    def get_tool_result(self, tool_name: str) -> Optional[Dict[str, Any]]:
        """Retrieve a stored tool result."""
        return self.context["tool_results"].get(tool_name)
    
    def get_all_context(self) -> Dict[str, Any]:
        """Get the complete context for LLM reasoning."""
        return self.context.copy()
    
    def get_findings(self) -> List[Dict[str, Any]]:
        """Get all security findings."""
        return self.context["findings"].copy()
    
    def get_execution_history(self) -> List[Dict[str, Any]]:
        """Get execution history."""
        return self.context["execution_history"].copy()
    
    def _update_timestamp(self) -> None:
        """Update the last update timestamp."""
        self.context["metadata"]["last_update"] = datetime.now().isoformat()
    
    def export_context(self, filepath: str) -> None:
        """Export context to JSON file."""
        with open(filepath, 'w') as f:
            json.dump(self.context, f, indent=2)
    
    def clear(self) -> None:
        """Clear all stored data (for testing)."""
        self.__init__()


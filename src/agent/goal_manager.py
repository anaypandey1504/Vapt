"""
Goal Manager - Accepts and parses high-level security objectives.
"""
import re
from typing import Dict, Any, Optional


class GoalManager:
    """Parses and validates high-level security goals."""
    
    def __init__(self):
        self.goal_patterns = {
            "target": [
                r"(?:scan|analyze|test|check|assess)\s+([a-zA-Z0-9.-]+\.[a-zA-Z]{2,})",
                r"([a-zA-Z0-9.-]+\.[a-zA-Z]{2,})",
                r"(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})"
            ],
            "scan_type": {
                "web": ["web", "http", "https", "website", "site"],
                "ports": ["port", "ports", "services"],
                "headers": ["header", "headers", "security headers"],
                "vulnerabilities": ["vulnerability", "vulnerabilities", "vuln", "security issues", "exploits"]
            }
        }
    
    def parse_goal(self, goal: str) -> Dict[str, Any]:
        """
        Parse a natural language goal into structured components.
        
        Args:
            goal: Natural language security goal
        
        Returns:
            Parsed goal with target, scan_types, and metadata
        """
        goal_lower = goal.lower()
        
        parsed = {
            "original": goal,
            "target": None,
            "scan_types": [],
            "is_valid": False,
            "errors": []
        }
        
        # Extract target
        target = None
        for pattern in self.goal_patterns["target"]:
            match = re.search(pattern, goal, re.IGNORECASE)
            if match:
                target = match.group(1)
                break
        
        if not target:
            parsed["errors"].append("Could not identify target from goal")
            return parsed
        
        parsed["target"] = target
        
        # Determine scan types
        scan_types = []
        for scan_type, keywords in self.goal_patterns["scan_type"].items():
            if any(keyword in goal_lower for keyword in keywords):
                scan_types.append(scan_type)
        
        # If no specific scan type mentioned, default to comprehensive
        if not scan_types:
            scan_types = ["web", "ports", "headers", "vulnerabilities"]
        
        parsed["scan_types"] = scan_types
        parsed["is_valid"] = True
        
        return parsed
    
    def validate_goal(self, parsed_goal: Dict[str, Any]) -> bool:
        """Validate a parsed goal."""
        if not parsed_goal.get("is_valid"):
            return False
        
        if not parsed_goal.get("target"):
            return False
        
        return True
    
    def extract_target(self, goal: str) -> Optional[str]:
        """Quick method to extract just the target."""
        parsed = self.parse_goal(goal)
        return parsed.get("target") if parsed.get("is_valid") else None


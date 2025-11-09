"""
Planner - Decomposes goals into actionable subtasks using LLM reasoning.
"""
from typing import List, Dict, Any
from src.agent.reasoner import LLMReasoner


class Planner:
    """Breaks down high-level goals into executable subtasks."""
    
    def __init__(self, reasoner: LLMReasoner):
        self.reasoner = reasoner
    
    def create_initial_plan(self, goal: str, target: str, scan_types: List[str]) -> List[Dict[str, Any]]:
        """
        Create an initial execution plan based on goal.
        
        Args:
            goal: Original goal
            target: Target to scan
            scan_types: Types of scans to perform
        
        Returns:
            List of planned actions
        """
        plan = []
        
        # Always start with target validation
        plan.append({
            "tool": "validate_target",
            "parameters": {"target": target},
            "description": f"Validate target {target}",
            "priority": 1
        })
        
        # Add scans based on scan types
        if "ports" in scan_types or "web" in scan_types:
            plan.append({
                "tool": "scan_ports",
                "parameters": {"target": target},
                "description": f"Scan ports on {target}",
                "priority": 2
            })
        
        if "headers" in scan_types or "web" in scan_types:
            plan.append({
                "tool": "analyze_headers",
                "parameters": {"target": target},
                "description": f"Analyze HTTP headers for {target}",
                "priority": 3
            })
        
        if "vulnerabilities" in scan_types or "web" in scan_types:
            plan.append({
                "tool": "scan_vuln_patterns",
                "parameters": {"target": target},
                "description": f"Scan for vulnerability patterns on {target}",
                "priority": 4
            })
        
        # Always end with report generation
        plan.append({
            "tool": "generate_report",
            "parameters": {},
            "description": "Generate comprehensive security report",
            "priority": 5
        })
        
        return plan
    
    def adapt_plan(
        self,
        current_plan: List[Dict[str, Any]],
        context: Dict[str, Any],
        available_tools: str
    ) -> List[Dict[str, Any]]:
        """
        Adapt the plan based on current findings and context.
        
        Uses LLM to intelligently modify the plan.
        """
        # For now, return the plan as-is
        # In Phase 2, this would use LLM to dynamically reorder or add steps
        return current_plan
    
    def get_next_step(
        self,
        plan: List[Dict[str, Any]],
        completed_steps: List[str]
    ) -> Dict[str, Any]:
        """Get the next step from the plan that hasn't been completed."""
        for step in plan:
            if step["tool"] not in completed_steps:
                return step
        return None


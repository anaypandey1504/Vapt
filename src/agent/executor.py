"""
Executor - Invokes tools based on agent's reasoning.
"""
import logging
from typing import Dict, Any, Optional, List
from src.tools.registry import ToolRegistry
from src.memory.store import MemoryStore
from src.agent.reasoner import LLMReasoner

logger = logging.getLogger(__name__)


class Executor:
    """Executes tools and manages the reasoning loop."""
    
    def __init__(
        self,
        tool_registry: ToolRegistry,
        memory_store: MemoryStore,
        reasoner: LLMReasoner
    ):
        self.tool_registry = tool_registry
        self.memory = memory_store
        self.reasoner = reasoner
        self.max_iterations = 20  # Safety limit
    
    def execute_reasoning_loop(self, goal: str) -> Dict[str, Any]:
        """
        Main reasoning loop that executes until goal is complete.
        
        Returns:
            Final execution result
        """
        logger.info(f"[Executor] Starting reasoning loop for goal: {goal}")
        
        iteration = 0
        goal_complete = False
        
        while not goal_complete and iteration < self.max_iterations:
            iteration += 1
            logger.info(f"[Executor] Iteration {iteration}")
            
            # Get current context
            context = self.memory.get_all_context()
            
            # Get available tools summary
            available_tools = self.tool_registry.get_available_tools_summary()
            
            # Reason about next action
            logger.info("[Reasoner] Determining next action...")
            decision = self.reasoner.reason_next_action(
                goal=goal,
                context=context,
                available_tools=available_tools
            )
            
            logger.info(f"[Reasoner] Decision: {decision.get('next_action')} - {decision.get('reasoning')}")
            if decision.get('why'):
                logger.info(f"[Reasoner] Adaptive decision: {decision.get('why')}")
            
            # Check if goal is complete
            if decision.get("goal_complete", False):
                logger.info(f"[Reasoner] Goal complete: {decision.get('goal_complete_reason')}")
                goal_complete = True
                break
            
            # Execute the next action
            next_action = decision.get("next_action")
            parameters = decision.get("parameters", {})
            
            if not next_action:
                logger.warning("[Executor] No next action determined, stopping")
                break
            
            # Execute tool
            logger.info(f"[Executor] Executing: {next_action} with params: {parameters}")
            
            execution_result = self._execute_tool(next_action, parameters)
            
            # Store execution step
            self.memory.add_execution_step({
                "iteration": iteration,
                "tool": next_action,
                "parameters": parameters,
                "decision": decision,
                "result": execution_result
            })
            
            # Store tool result
            if execution_result.get("success"):
                self.memory.store_tool_result(next_action, execution_result)
                
                # Extract findings and store them
                findings = self._extract_findings(next_action, execution_result)
                for finding in findings:
                    self.memory.add_finding(finding)
            else:
                logger.warning(f"[Executor] Tool {next_action} failed: {execution_result.get('error')}")
        
        if iteration >= self.max_iterations:
            logger.warning(f"[Executor] Reached max iterations ({self.max_iterations}), stopping")
        
        return {
            "goal_complete": goal_complete,
            "iterations": iteration,
            "final_context": self.memory.get_all_context()
        }
    
    def _execute_tool(self, tool_name: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a tool and return standardized result."""
        try:
            # Special handling for generate_report
            if tool_name == "generate_report":
                from src.tools.generate_report import generate_report
                result = generate_report(
                    memory_store=self.memory,
                    reasoner=self.reasoner,
                    output_dir=parameters.get("output_dir", "outputs")
                )
                return result
            else:
                result = self.tool_registry.execute_tool(tool_name, **parameters)
                return result
        except Exception as e:
            logger.error(f"[Executor] Error executing {tool_name}: {str(e)}")
            return {
                "success": False,
                "data": {},
                "error": str(e)
            }
    
    def _extract_findings(self, tool_name: str, result: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract security findings from tool results."""
        findings = []
        
        if not result.get("success"):
            return findings
        
        data = result.get("data", {})
        
        if tool_name == "validate_target":
            if not data.get("is_valid"):
                findings.append({
                    "tool": tool_name,
                    "type": "Target Validation Failure",
                    "severity": "High",
                    "description": f"Target validation failed: {data.get('error', 'Unknown error')}"
                })
        
        elif tool_name == "scan_ports":
            open_ports = data.get("open_ports", [])
            for port_info in open_ports:
                findings.append({
                    "tool": tool_name,
                    "type": "Open Port",
                    "severity": "Low",
                    "description": f"Port {port_info['port']} ({port_info['service']}) is open",
                    "details": port_info
                })
        
        elif tool_name == "analyze_headers":
            security_headers = data.get("security_headers", {})
            missing = security_headers.get("missing", [])
            for header in missing:
                findings.append({
                    "tool": tool_name,
                    "type": "Missing Security Header",
                    "severity": header.get("severity", "Medium"),
                    "description": f"Missing security header: {header['header']}",
                    "details": header
                })
            
            issues = security_headers.get("issues", [])
            for issue in issues:
                findings.append({
                    "tool": tool_name,
                    "type": "Security Header Issue",
                    "severity": issue.get("severity", "Medium"),
                    "description": f"Issue with {issue['header']}: {issue['issue']}",
                    "details": issue
                })
            
            info_disclosure = data.get("information_disclosure", [])
            for disclosure in info_disclosure:
                findings.append({
                    "tool": tool_name,
                    "type": "Information Disclosure",
                    "severity": disclosure.get("severity", "Low"),
                    "description": f"{disclosure['type']}: {disclosure['details']}",
                    "details": disclosure
                })
        
        elif tool_name == "scan_vuln_patterns":
            vuln_findings = data.get("findings", [])
            for finding in vuln_findings:
                findings.append({
                    "tool": tool_name,
                    "type": finding.get("type", "Vulnerability Pattern"),
                    "severity": finding.get("severity", "Medium"),
                    "description": finding.get("note", finding.get("type", "Potential vulnerability detected")),
                    "details": finding
                })
        
        return findings


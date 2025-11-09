"""
LLM Reasoner - Evaluates progress and determines next steps using multiple LLM providers.
Supports: Anthropic Claude, OpenAI GPT, Google Gemini
"""
import json
import os
import re
from typing import Dict, Any, Optional
from dotenv import load_dotenv

load_dotenv()

# Try importing LLM providers
try:
    import anthropic
    ANTHROPIC_AVAILABLE = True
except ImportError:
    ANTHROPIC_AVAILABLE = False

try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

try:
    import google.generativeai as genai
    GOOGLE_AVAILABLE = True
except ImportError:
    GOOGLE_AVAILABLE = False


class LLMReasoner:
    """Uses LLM to reason about next actions and evaluate progress."""
    
    def __init__(self, api_key: Optional[str] = None, provider: Optional[str] = None):
        """
        Initialize LLM Reasoner with automatic provider detection.
        
        Args:
            api_key: Optional API key (if None, will auto-detect from env)
            provider: Optional provider name ('anthropic', 'openai', 'google')
                     If None, will auto-detect based on available API keys
        """
        self.provider = None
        self.client = None
        self.model = None
        
        # Auto-detect provider if not specified
        if provider:
            self.provider = provider.lower()
        else:
            self.provider = self._detect_provider()
        
        # Initialize based on provider
        if self.provider == "anthropic":
            self._init_anthropic(api_key)
        elif self.provider == "openai":
            self._init_openai(api_key)
        elif self.provider == "google":
            self._init_google(api_key)
        else:
            raise ValueError(
                "No LLM provider API key found. Please set one of: "
                "ANTHROPIC_API_KEY, OPENAI_API_KEY, or GOOGLE_API_KEY in .env file"
            )
    
    def _detect_provider(self) -> Optional[str]:
        """Auto-detect which LLM provider to use based on available API keys."""
        # Priority order: Anthropic > OpenAI > Google
        if ANTHROPIC_AVAILABLE and os.getenv("ANTHROPIC_API_KEY"):
            return "anthropic"
        elif OPENAI_AVAILABLE and os.getenv("OPENAI_API_KEY"):
            return "openai"
        elif GOOGLE_AVAILABLE and os.getenv("GOOGLE_API_KEY"):
            return "google"
        return None
    
    def _init_anthropic(self, api_key: Optional[str] = None):
        """Initialize Anthropic Claude client."""
        if not ANTHROPIC_AVAILABLE:
            raise ImportError("anthropic package not installed. Run: pip install anthropic")
        
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY not found in environment variables")
        
        self.client = anthropic.Anthropic(api_key=self.api_key)
        self.model = "claude-3-sonnet-20240229"  # Updated to compatible model
    
    def _init_openai(self, api_key: Optional[str] = None):
        """Initialize OpenAI client."""
        if not OPENAI_AVAILABLE:
            raise ImportError("openai package not installed. Run: pip install openai")
        
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY not found in environment variables")
        
        self.client = openai.OpenAI(api_key=self.api_key)
        self.model = "gpt-4o-mini"  # Updated to compatible model
    
    def _init_google(self, api_key: Optional[str] = None):
        """Initialize Google Gemini client."""
        if not GOOGLE_AVAILABLE:
            raise ImportError("google-generativeai package not installed. Run: pip install google-generativeai")
        
        self.api_key = api_key or os.getenv("GOOGLE_API_KEY")
        if not self.api_key:
            raise ValueError("GOOGLE_API_KEY not found in environment variables")
        
        genai.configure(api_key=self.api_key)
        self.client = genai
        self.model = "gemini-1.5-flash"  # Updated to compatible model
    
    def reason_next_action(
        self,
        goal: str,
        context: Dict[str, Any],
        available_tools: str
    ) -> Dict[str, Any]:
        """
        Use LLM to determine the next best action with adaptive planning.
        
        Returns:
            {
                "goal_complete": bool,
                "next_action": str (tool name),
                "parameters": dict,
                "reasoning": str,
                "confidence": float,
                "why": str (adaptive decision explanation)
            }
        """
        # Adaptive planning: Check if we should skip tools based on findings
        adaptive_decision = self._adaptive_planning_check(context)
        if adaptive_decision:
            return adaptive_decision
        
        context_summary = self._summarize_context(context)
        
        prompt = f"""You are an AI security scanning agent. Your goal is to: {goal}

Current Context:
{context_summary}

Available Tools:
{available_tools}

Previous Actions:
{json.dumps(context.get('execution_history', [])[-5:], indent=2)}

Based on the above information, determine:
1. Is the goal complete? (yes/no with brief explanation)
2. What is the next best action? (tool name)
3. What parameters should be passed to the tool? (JSON object)
4. Why is this the right next step? (brief reasoning)

Respond in JSON format with this structure:
{{
    "goal_complete": boolean,
    "goal_complete_reason": "string",
    "next_action": "tool_name",
    "parameters": {{"param": "value"}},
    "reasoning": "string explaining why this action",
    "confidence": 0.0-1.0
}}

If the goal is complete, set next_action to "generate_report" and provide empty parameters.
"""
        
        try:
            if self.provider == "anthropic":
                message = self.client.messages.create(
                    model=self.model,
                    max_output_tokens=1024,  # Fixed: max_tokens -> max_output_tokens
                    messages=[{
                        "role": "user",
                        "content": prompt
                    }]
                )
                response_text = message.content[0].text
            elif self.provider == "openai":
                response = self.client.chat.completions.create(
                    model=self.model,
                    max_tokens=1024,
                    messages=[{
                        "role": "user",
                        "content": prompt
                    }]
                )
                response_text = response.choices[0].message.content
            elif self.provider == "google":
                model = self.client.GenerativeModel(self.model)
                response = model.generate_content(prompt)
                # Handle Google's response format
                if hasattr(response, 'text'):
                    response_text = response.text
                elif hasattr(response, 'candidates') and response.candidates:
                    response_text = response.candidates[0].content.parts[0].text
                else:
                    raise ValueError("Unexpected Google API response format")
            else:
                raise ValueError(f"Unknown provider: {self.provider}")
            
            # Extract JSON from response
            json_match = self._extract_json(response_text)
            if json_match:
                result = json.loads(json_match)
                # Ensure 'why' field exists for adaptive decision logging
                if "why" not in result:
                    result["why"] = result.get("reasoning", "LLM decision")
                return result
            else:
                # Fallback parsing
                fallback_result = self._parse_fallback(response_text)
                if "why" not in fallback_result:
                    fallback_result["why"] = fallback_result.get("reasoning", "Fallback decision")
                return fallback_result
                
        except Exception as e:
            # Fallback to simple rule-based reasoning
            return self._fallback_reasoning(context, available_tools)
    
    def assess_severity(self, finding: Dict[str, Any]) -> str:
        """Use LLM to assess severity of a finding."""
        prompt = f"""Assess the severity of this security finding:

{json.dumps(finding, indent=2)}

Rate the severity as: Critical, High, Medium, or Low.

Respond with just the severity level."""
        
        try:
            if self.provider == "anthropic":
                message = self.client.messages.create(
                    model=self.model,
                    max_output_tokens=50,  # Fixed: max_tokens -> max_output_tokens
                    messages=[{
                        "role": "user",
                        "content": prompt
                    }]
                )
                severity = message.content[0].text.strip()
            elif self.provider == "openai":
                response = self.client.chat.completions.create(
                    model=self.model,
                    max_tokens=50,
                    messages=[{
                        "role": "user",
                        "content": prompt
                    }]
                )
                severity = response.choices[0].message.content.strip()
            elif self.provider == "google":
                model = self.client.GenerativeModel(self.model)
                response = model.generate_content(prompt)
                # Handle Google's response format
                if hasattr(response, 'text'):
                    severity = response.text.strip()
                elif hasattr(response, 'candidates') and response.candidates:
                    severity = response.candidates[0].content.parts[0].text.strip()
                else:
                    severity = finding.get("severity", "Medium")
            else:
                severity = finding.get("severity", "Medium")
            if severity not in ["Critical", "High", "Medium", "Low"]:
                return "Medium"  # Default
            return severity
        except:
            return finding.get("severity", "Medium")
    
    def generate_remediation(self, finding: Dict[str, Any]) -> str:
        """Generate remediation suggestions for a finding."""
        prompt = f"""Provide a brief remediation suggestion for this security finding:

{json.dumps(finding, indent=2)}

Provide 2-3 sentences with specific actionable steps."""
        
        try:
            if self.provider == "anthropic":
                message = self.client.messages.create(
                    model=self.model,
                    max_output_tokens=200,  # Fixed: max_tokens -> max_output_tokens
                    messages=[{
                        "role": "user",
                        "content": prompt
                    }]
                )
                return message.content[0].text.strip()
            elif self.provider == "openai":
                response = self.client.chat.completions.create(
                    model=self.model,
                    max_tokens=200,
                    messages=[{
                        "role": "user",
                        "content": prompt
                    }]
                )
                return response.choices[0].message.content.strip()
            elif self.provider == "google":
                model = self.client.GenerativeModel(self.model)
                response = model.generate_content(prompt)
                # Handle Google's response format
                if hasattr(response, 'text'):
                    return response.text.strip()
                elif hasattr(response, 'candidates') and response.candidates:
                    return response.candidates[0].content.parts[0].text.strip()
                else:
                    return "Review and address the security issue based on best practices."
            else:
                return "Review and address the security issue based on best practices."
        except:
            return "Review and address the security issue based on best practices."
    
    def _adaptive_planning_check(self, context: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Adaptive planning: Skip or reorder tools based on findings.
        
        Rules:
        - If validate_target fails, stop immediately
        - If port 80/443 closed, skip analyze_headers
        - If no web ports open, skip scan_vuln_patterns
        """
        tool_results = context.get("tool_results", {})
        skipped_tools = context.get("skipped_tools", [])
        
        # Rule 1: If validate_target failed, stop immediately
        if "validate_target" in tool_results:
            validate_result = tool_results["validate_target"]
            if not validate_result.get("success") or not validate_result.get("data", {}).get("is_valid"):
                return {
                    "goal_complete": True,
                    "goal_complete_reason": "Target validation failed - stopping scan",
                    "next_action": "generate_report",
                    "parameters": {},
                    "reasoning": "Target validation failed, cannot proceed",
                    "why": "Stopping: target validation failed",
                    "confidence": 1.0
                }
        
        # Rule 2: Check if web ports (80/443) are open
        web_ports_open = False
        if "scan_ports" in tool_results:
            port_result = tool_results["scan_ports"]
            if port_result.get("success"):
                open_ports = port_result.get("data", {}).get("open_ports", [])
                web_ports = [p for p in open_ports if p.get("port") in [80, 443]]
                web_ports_open = len(web_ports) > 0
        
        # Rule 3: Skip analyze_headers if no web ports open
        if "scan_ports" in tool_results and not web_ports_open:
            if "analyze_headers" not in tool_results and "analyze_headers" not in skipped_tools:
                skipped_tools.append("analyze_headers")
                context["skipped_tools"] = skipped_tools
                return {
                    "goal_complete": False,
                    "goal_complete_reason": "Skipping analyze_headers (no web ports open)",
                    "next_action": "scan_vuln_patterns" if "scan_vuln_patterns" not in tool_results else "generate_report",
                    "parameters": {"target": context.get("target", "")} if "scan_vuln_patterns" not in tool_results else {},
                    "reasoning": "No web ports (80/443) detected, skipping header analysis",
                    "why": "Skipping analyze_headers (no web ports open)",
                    "confidence": 0.9
                }
        
        # Rule 4: Skip scan_vuln_patterns if no web ports open
        if "scan_ports" in tool_results and not web_ports_open:
            if "scan_vuln_patterns" not in tool_results and "scan_vuln_patterns" not in skipped_tools:
                skipped_tools.append("scan_vuln_patterns")
                context["skipped_tools"] = skipped_tools
                return {
                    "goal_complete": False,
                    "goal_complete_reason": "Skipping scan_vuln_patterns (no web ports open)",
                    "next_action": "generate_report",
                    "parameters": {},
                    "reasoning": "No web ports detected, skipping vulnerability pattern scan",
                    "why": "Skipping scan_vuln_patterns (no web ports open)",
                    "confidence": 0.9
                }
        
        return None
    
    def _summarize_context(self, context: Dict[str, Any]) -> str:
        """Create a summary of context for LLM."""
        summary_parts = []
        
        if context.get("target"):
            summary_parts.append(f"Target: {context['target']}")
        
        if context.get("tool_results"):
            summary_parts.append("\nTool Results:")
            for tool, result in context["tool_results"].items():
                if result.get("success"):
                    summary_parts.append(f"- {tool}: Success")
                    # Include key findings
                    data = result.get("data", {})
                    if isinstance(data, dict):
                        if "open_ports" in data:
                            summary_parts.append(f"  Open ports: {len(data.get('open_ports', []))}")
                        if "security_headers" in data:
                            missing = len(data["security_headers"].get("missing", []))
                            summary_parts.append(f"  Missing security headers: {missing}")
                        if "findings" in data:
                            summary_parts.append(f"  Findings: {len(data['findings'])}")
                else:
                    summary_parts.append(f"- {tool}: Failed - {result.get('error', 'Unknown error')}")
        
        if context.get("findings"):
            summary_parts.append(f"\nTotal Findings: {len(context['findings'])}")
        
        return "\n".join(summary_parts)
    
    def _extract_json(self, text: str) -> Optional[str]:
        """Extract JSON from LLM response."""
        # Try to find JSON block
        json_match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', text, re.DOTALL)
        if json_match:
            return json_match.group(0)
        return None
    
    def _parse_fallback(self, response_text: str) -> Dict[str, Any]:
        """Fallback parsing if JSON extraction fails."""
        return {
            "goal_complete": "complete" in response_text.lower(),
            "goal_complete_reason": "Parsed from response",
            "next_action": "generate_report" if "complete" in response_text.lower() else "scan_ports",
            "parameters": {},
            "reasoning": response_text[:200],
            "why": "Fallback parsing",
            "confidence": 0.5
        }
    
    def _fallback_reasoning(
        self,
        context: Dict[str, Any],
        available_tools: str
    ) -> Dict[str, Any]:
        """Simple rule-based fallback when LLM fails."""
        tool_results = context.get("tool_results", {})
        
        # Check what's been done
        if "validate_target" not in tool_results:
            return {
                "goal_complete": False,
                "goal_complete_reason": "Target not yet validated",
                "next_action": "validate_target",
                "parameters": {"target": context.get("target", "")},
                "reasoning": "First step: validate the target",
                "why": "Starting with target validation",
                "confidence": 0.9
            }
        elif "scan_ports" not in tool_results:
            return {
                "goal_complete": False,
                "goal_complete_reason": "Port scan not completed",
                "next_action": "scan_ports",
                "parameters": {"target": context.get("target", "")},
                "reasoning": "Next: scan ports",
                "why": "Proceeding with port scan",
                "confidence": 0.8
            }
        elif "analyze_headers" not in tool_results:
            return {
                "goal_complete": False,
                "goal_complete_reason": "Header analysis not completed",
                "next_action": "analyze_headers",
                "parameters": {"target": context.get("target", "")},
                "reasoning": "Next: analyze headers",
                "why": "Proceeding with header analysis",
                "confidence": 0.8
            }
        elif "scan_vuln_patterns" not in tool_results:
            return {
                "goal_complete": False,
                "goal_complete_reason": "Vulnerability scan not completed",
                "next_action": "scan_vuln_patterns",
                "parameters": {"target": context.get("target", "")},
                "reasoning": "Next: scan for vulnerabilities",
                "why": "Proceeding with vulnerability pattern scan",
                "confidence": 0.8
            }
        else:
            return {
                "goal_complete": True,
                "goal_complete_reason": "All scans completed",
                "next_action": "generate_report",
                "parameters": {},
                "reasoning": "All tools executed, ready to generate report",
                "why": "All scans complete, generating report",
                "confidence": 0.9
            }


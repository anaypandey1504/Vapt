"""
Reporter - Generates structured JSON and Markdown reports.
"""
import json
import os
from datetime import datetime
from typing import Dict, Any, List, Optional
from src.memory.store import MemoryStore
from src.agent.reasoner import LLMReasoner


class Reporter:
    """Generates comprehensive security reports."""
    
    def __init__(self, memory_store: MemoryStore, reasoner: Optional[LLMReasoner] = None):
        self.memory = memory_store
        self.reasoner = reasoner
    
    def generate_report(self, output_dir: str = "outputs") -> Dict[str, str]:
        """
        Generate both JSON and Markdown reports.
        
        Returns:
            Dict with paths to generated reports
        """
        # Ensure output directory exists
        os.makedirs(output_dir, exist_ok=True)
        
        context = self.memory.get_all_context()
        target = context.get("target", "unknown")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Generate base filename
        safe_target = target.replace(".", "_").replace("://", "_").replace("/", "_")
        base_filename = f"{safe_target}_{timestamp}"
        
        # Generate JSON report
        json_path = os.path.join(output_dir, f"{base_filename}.json")
        self._generate_json_report(context, json_path)
        
        # Generate Markdown report
        md_path = os.path.join(output_dir, f"{base_filename}.md")
        self._generate_markdown_report(context, md_path)
        
        return {
            "json": json_path,
            "markdown": md_path
        }
    
    def _generate_json_report(self, context: Dict[str, Any], filepath: str) -> None:
        """Generate structured JSON report."""
        report = {
            "metadata": {
                "generated_at": datetime.now().isoformat(),
                "target": context.get("target"),
                "goal": context.get("goal"),
                "scan_duration": self._calculate_duration(context)
            },
            "summary": {
                "total_findings": len(context.get("findings", [])),
                "by_severity": self._count_by_severity(context.get("findings", [])),
                "tools_executed": list(context.get("tool_results", {}).keys()),
                "tools_skipped": context.get("skipped_tools", [])
            },
            "findings": context.get("findings", []),
            "execution_history": context.get("execution_history", []),
            "tool_results": context.get("tool_results", {})
        }
        
        with open(filepath, 'w') as f:
            json.dump(report, f, indent=2)
    
    def _generate_markdown_report(self, context: Dict[str, Any], filepath: str) -> None:
        """Generate human-readable Markdown report."""
        findings = context.get("findings", [])
        target = context.get("target", "Unknown")
        goal = context.get("goal", "N/A")
        
        lines = [
            "# Security Assessment Report",
            "",
            f"**Target:** {target}",
            f"**Goal:** {goal}",
            f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            "---",
            "",
            "## Executive Summary",
            "",
            f"Total Findings: **{len(findings)}**",
            ""
        ]
        
        # Severity breakdown with explanations
        severity_counts = self._count_by_severity(findings)
        lines.append("### Findings by Severity")
        lines.append("")
        lines.append("| Severity | Count | Definition |")
        lines.append("|----------|-------|------------|")
        severity_definitions = {
            "Critical": "Immediate risk requiring urgent action - system compromise likely",
            "High": "Significant security risk that should be addressed promptly",
            "Medium": "Moderate security concern that should be addressed in planned updates",
            "Low": "Minor security issue or informational finding with minimal impact"
        }
        for severity in ["Critical", "High", "Medium", "Low"]:
            count = severity_counts.get(severity, 0)
            definition = severity_definitions.get(severity, "")
            lines.append(f"| **{severity}** | {count} | {definition} |")
        lines.append("")
        
        # Detailed findings
        if findings:
            lines.append("## Detailed Findings")
            lines.append("")
            
            # Group by severity
            for severity in ["Critical", "High", "Medium", "Low"]:
                severity_findings = [f for f in findings if f.get("severity") == severity]
                if severity_findings:
                    lines.append(f"### {severity} Severity Findings")
                    lines.append("")
                    
                    for i, finding in enumerate(severity_findings, 1):
                        lines.append(f"#### Finding {i}: {finding.get('type', 'Unknown')}")
                        lines.append("")
                        lines.append(f"**Tool:** {finding.get('tool', 'Unknown')}")
                        lines.append(f"**Severity:** {finding.get('severity', 'Unknown')}")
                        lines.append(f"**Description:** {finding.get('description', 'No description')}")
                        lines.append("")
                        
                        # Add AI-generated summary
                        if self.reasoner:
                            try:
                                summary = self._generate_finding_summary(finding)
                                if summary:
                                    lines.append(f"**Summary:** {summary}")
                                    lines.append("")
                            except Exception as e:
                                pass
                        
                        # Add remediation if available
                        if self.reasoner:
                            try:
                                remediation = self.reasoner.generate_remediation(finding)
                                lines.append(f"**Remediation:** {remediation}")
                                lines.append("")
                            except:
                                pass
                        
                        # Add details if available
                        if finding.get("details"):
                            lines.append("**Details:**")
                            lines.append("```json")
                            lines.append(json.dumps(finding["details"], indent=2))
                            lines.append("```")
                            lines.append("")
        else:
            lines.append("## Findings")
            lines.append("")
            lines.append("No security findings detected.")
            lines.append("")
        
        # Execution summary
        lines.append("## Execution Summary")
        lines.append("")
        execution_history = context.get("execution_history", [])
        lines.append(f"Total Steps Executed: {len(execution_history)}")
        lines.append("")
        lines.append("### Execution Steps")
        lines.append("")
        
        for i, step in enumerate(execution_history, 1):
            tool = step.get("tool", "Unknown")
            result = step.get("result", {})
            success = "✅" if result.get("success") else "❌"
            lines.append(f"{i}. {success} **{tool}**")
            if not result.get("success"):
                lines.append(f"   Error: {result.get('error', 'Unknown error')}")
        lines.append("")
        
        # Tool results summary
        tool_results = context.get("tool_results", {})
        skipped_tools = context.get("skipped_tools", [])
        if tool_results or skipped_tools:
            lines.append("### Tool Results Summary")
            lines.append("")
            for tool_name, result in tool_results.items():
                if result.get("success"):
                    data = result.get("data", {})
                    lines.append(f"- **{tool_name}**: ✅ Success")
                    # Add key metrics
                    if "open_ports" in data:
                        lines.append(f"  - Open ports: {len(data.get('open_ports', []))}")
                    if "security_headers" in data:
                        missing = len(data["security_headers"].get("missing", []))
                        lines.append(f"  - Missing security headers: {missing}")
                else:
                    lines.append(f"- **{tool_name}**: ❌ Failed - {result.get('error', 'Unknown')}")
            # List skipped tools
            if skipped_tools:
                lines.append("")
                lines.append("**Skipped Tools:**")
                for tool in skipped_tools:
                    lines.append(f"- **{tool}**: ⏭️ Skipped (adaptive planning)")
            lines.append("")
        
        lines.append("---")
        lines.append("")
        lines.append("*Report generated by AI-Powered VAPT Agent*")
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write("\n".join(lines))
    
    def _count_by_severity(self, findings: List[Dict[str, Any]]) -> Dict[str, int]:
        """Count findings by severity level."""
        counts = {"Critical": 0, "High": 0, "Medium": 0, "Low": 0}
        for finding in findings:
            severity = finding.get("severity", "Medium")
            if severity in counts:
                counts[severity] += 1
        return counts
    
    def _generate_finding_summary(self, finding: Dict[str, Any]) -> Optional[str]:
        """Generate AI-powered natural language summary for a finding."""
        if not self.reasoner:
            return None
        
        try:
            prompt = f"""Summarize the following security finding in 1-2 sentences for a non-technical reader:

{json.dumps(finding, indent=2)}

Provide a clear, concise explanation that explains what the issue is and why it matters."""
            
            if self.reasoner.provider == "anthropic":
                message = self.reasoner.client.messages.create(
                    model=self.reasoner.model,
                    max_output_tokens=100,
                    messages=[{
                        "role": "user",
                        "content": prompt
                    }]
                )
                return message.content[0].text.strip()
            elif self.reasoner.provider == "openai":
                response = self.reasoner.client.chat.completions.create(
                    model=self.reasoner.model,
                    max_tokens=100,
                    messages=[{
                        "role": "user",
                        "content": prompt
                    }]
                )
                return response.choices[0].message.content.strip()
            elif self.reasoner.provider == "google":
                model = self.reasoner.client.GenerativeModel(self.reasoner.model)
                response = model.generate_content(prompt)
                if hasattr(response, 'text'):
                    return response.text.strip()
                elif hasattr(response, 'candidates') and response.candidates:
                    return response.candidates[0].content.parts[0].text.strip()
        except Exception as e:
            pass
        
        return None
    
    def _calculate_duration(self, context: Dict[str, Any]) -> str:
        """Calculate scan duration."""
        metadata = context.get("metadata", {})
        start_time = metadata.get("start_time")
        end_time = metadata.get("last_update")
        
        if start_time and end_time:
            try:
                start = datetime.fromisoformat(start_time)
                end = datetime.fromisoformat(end_time)
                duration = end - start
                return str(duration)
            except:
                pass
        return "Unknown"


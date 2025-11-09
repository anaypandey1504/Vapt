"""
Tool 5: generate_report - Compile all findings into structured format.
"""
from typing import Dict, Any
from src.reporter.generator import Reporter
from src.memory.store import MemoryStore


def generate_report(memory_store: MemoryStore, reasoner=None, output_dir: str = "outputs") -> Dict[str, Any]:
    """
    Generate comprehensive security report.
    
    Args:
        memory_store: Memory store with all scan results
        reasoner: Optional LLM reasoner for remediation suggestions
        output_dir: Directory to save reports
    
    Returns:
        Standardized format: {"success": bool, "data": {}, "error": str}
    """
    try:
        reporter = Reporter(memory_store, reasoner)
        report_paths = reporter.generate_report(output_dir)
        
        return {
            "success": True,
            "data": {
                "json_report": report_paths["json"],
                "markdown_report": report_paths["markdown"],
                "message": "Reports generated successfully"
            },
            "error": None
        }
    except Exception as e:
        return {
            "success": False,
            "data": {},
            "error": f"Report generation error: {str(e)}"
        }


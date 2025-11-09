"""
Main CLI entry point for AI-Powered VAPT Agent.
"""
import sys
import os

# Setup PYTHONPATH before other imports
# This allows the module to be run as both:
# - python src/main.py
# - python -m src.main
_current_dir = os.path.abspath(os.path.dirname(__file__))
_parent_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if _current_dir not in sys.path:
    sys.path.insert(0, _current_dir)
if _parent_dir not in sys.path:
    sys.path.insert(0, _parent_dir)

import argparse
import logging
from dotenv import load_dotenv

from src.agent.goal_manager import GoalManager
from src.agent.planner import Planner
from src.agent.reasoner import LLMReasoner
from src.agent.executor import Executor
from src.tools.registry import ToolRegistry
from src.memory.store import MemoryStore
from src.tools.validate_target import validate_target
from src.tools.scan_ports import scan_ports
from src.tools.analyze_headers import analyze_headers
from src.tools.scan_vuln_patterns import scan_vuln_patterns
from src.tools.generate_report import generate_report

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)

load_dotenv()


def register_tools(registry: ToolRegistry) -> None:
    """Register all available tools."""
    # Tool 1: validate_target
    registry.register(
        name="validate_target",
        func=validate_target,
        description="Validate domain/IP address format and perform DNS resolution",
        parameters={"target": "Domain or IP address to validate", "timeout": "Connection timeout in seconds"}
    )
    
    # Tool 2: scan_ports
    registry.register(
        name="scan_ports",
        func=scan_ports,
        description="Scan common ports and detect open services",
        parameters={"target": "Domain or IP address", "ports": "List of ports to scan (optional)", "timeout": "Timeout per port"}
    )
    
    # Tool 3: analyze_headers
    registry.register(
        name="analyze_headers",
        func=analyze_headers,
        description="Analyze HTTP/HTTPS headers for security issues",
        parameters={"target": "Domain or URL", "timeout": "Request timeout"}
    )
    
    # Tool 4: scan_vuln_patterns
    registry.register(
        name="scan_vuln_patterns",
        func=scan_vuln_patterns,
        description="Scan for common web vulnerability patterns",
        parameters={"target": "Domain or URL", "timeout": "Request timeout"}
    )
    
    # Tool 5: generate_report (special - needs memory_store)
    # This will be handled specially in executor, but register it for LLM awareness
    registry.register(
        name="generate_report",
        func=lambda **kwargs: {"success": False, "error": "Use executor"},
        description="Generate comprehensive security report from all findings",
        parameters={"output_dir": "Directory to save reports"}
    )


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="AI-Powered VAPT Agent - Autonomous security scanning with reasoning"
    )
    parser.add_argument(
        "--goal",
        type=str,
        required=True,
        help="Natural language security goal (e.g., 'Scan example.com for web vulnerabilities')"
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default="outputs",
        help="Directory to save reports (default: outputs)"
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose logging"
    )
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    logger.info("=" * 60)
    logger.info("AI-Powered VAPT Agent")
    logger.info("=" * 60)
    logger.info(f"[Agent] Received goal: {args.goal}")
    
    try:
        # Initialize components
        logger.info("[Initialization] Setting up components...")
        
        # Goal Manager
        goal_manager = GoalManager()
        parsed_goal = goal_manager.parse_goal(args.goal)
        
        if not goal_manager.validate_goal(parsed_goal):
            logger.error(f"[Goal Manager] Invalid goal: {parsed_goal.get('errors', [])}")
            sys.exit(1)
        
        target = parsed_goal["target"]
        scan_types = parsed_goal["scan_types"]
        
        logger.info(f"[Goal Manager] Target: {target}")
        logger.info(f"[Goal Manager] Scan types: {', '.join(scan_types)}")
        
        # Memory Store
        memory_store = MemoryStore()
        memory_store.set_goal(args.goal)
        memory_store.set_target(target)
        
        # Tool Registry
        tool_registry = ToolRegistry()
        register_tools(tool_registry)
        logger.info(f"[Tool Registry] Registered {len(tool_registry.list_tools())} tools")
        
        # LLM Reasoner
        try:
            reasoner = LLMReasoner()
            logger.info(f"[Reasoner] LLM Reasoner initialized with provider: {reasoner.provider}")
        except Exception as e:
            logger.error(f"[Reasoner] Failed to initialize: {str(e)}")
            logger.error("[Reasoner] Please ensure one of the following is set in .env file:")
            logger.error("  - ANTHROPIC_API_KEY (for Claude)")
            logger.error("  - OPENAI_API_KEY (for GPT)")
            logger.error("  - GOOGLE_API_KEY (for Gemini)")
            sys.exit(1)
        
        # Planner
        planner = Planner(reasoner)
        initial_plan = planner.create_initial_plan(args.goal, target, scan_types)
        logger.info(f"[Planner] Created initial plan with {len(initial_plan)} steps")
        
        # Executor
        executor = Executor(tool_registry, memory_store, reasoner)
        
        # Execute reasoning loop
        logger.info("[Executor] Starting reasoning loop...")
        result = executor.execute_reasoning_loop(args.goal)
        
        # Generate final report
        logger.info("[Reporter] Generating reports...")
        from src.reporter.generator import Reporter
        reporter = Reporter(memory_store, reasoner)
        report_paths = reporter.generate_report(args.output_dir)
        
        logger.info("=" * 60)
        logger.info("Scan Complete!")
        logger.info(f"JSON Report: {report_paths['json']}")
        logger.info(f"Markdown Report: {report_paths['markdown']}")
        logger.info("=" * 60)
        
        # Print summary
        findings = memory_store.get_findings()
        context = memory_store.get_all_context()
        skipped_tools = context.get("skipped_tools", [])
        executed_tools = list(context.get("tool_results", {}).keys())
        
        logger.info("=" * 60)
        logger.info("[Summary] Scan Execution Summary")
        logger.info("=" * 60)
        logger.info(f"Tools Executed: {', '.join(executed_tools) if executed_tools else 'None'}")
        if skipped_tools:
            logger.info(f"Tools Skipped: {', '.join(skipped_tools)}")
        logger.info(f"Total Findings: {len(findings)}")
        
        from collections import Counter
        severity_counts = Counter([f.get("severity", "Unknown") for f in findings])
        severity_summary = " | ".join([f"{sev}: {cnt}" for sev, cnt in severity_counts.items() if cnt > 0])
        if severity_summary:
            logger.info(f"Findings by Severity: {severity_summary}")
        logger.info("=" * 60)
        
        # Optional: Save to SQLite if enabled
        try:
            from src.memory.store_sqlite import SQLiteMemoryStore
            sqlite_store = SQLiteMemoryStore()
            scan_id = sqlite_store.save_scan(
                target=target,
                findings=findings,
                goal=args.goal,
                tool_results=context.get("tool_results")
            )
            logger.info(f"[SQLite] Scan saved with ID: {scan_id}")
            
            # Compare with last run
            comparison = sqlite_store.compare_last_run(target, findings)
            if not comparison.get("is_first_scan"):
                logger.info(f"[SQLite] Comparison with last scan:")
                logger.info(f"  New findings: {len(comparison['new_findings'])}")
                logger.info(f"  Resolved findings: {len(comparison['resolved_findings'])}")
                logger.info(f"  Unchanged findings: {len(comparison['unchanged_findings'])}")
        except Exception as e:
            # SQLite is optional, don't fail if it's not available
            if args.verbose:
                logger.debug(f"[SQLite] Optional SQLite store not used: {str(e)}")
        
    except KeyboardInterrupt:
        logger.info("\n[Agent] Interrupted by user")
        sys.exit(0)
    except Exception as e:
        logger.error(f"[Agent] Fatal error: {str(e)}", exc_info=args.verbose)
        sys.exit(1)


if __name__ == "__main__":
    main()


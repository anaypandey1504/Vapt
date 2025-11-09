"""
Tool Registry - Centralized registry of available scanning tools.
"""
from typing import Dict, List, Callable, Any
import inspect


class ToolRegistry:
    """Manages registration and discovery of security scanning tools."""
    
    def __init__(self):
        self.tools: Dict[str, Dict[str, Any]] = {}
    
    def register(self, name: str, func: Callable, description: str, parameters: Dict[str, str]) -> None:
        """
        Register a tool in the registry.
        
        Args:
            name: Tool identifier
            func: Tool function
            description: Human-readable description
            parameters: Dict mapping parameter names to their descriptions
        """
        self.tools[name] = {
            "function": func,
            "description": description,
            "parameters": parameters,
            "name": name
        }
    
    def get_tool(self, name: str) -> Dict[str, Any]:
        """Get tool information by name."""
        if name not in self.tools:
            raise ValueError(f"Tool '{name}' not found in registry")
        return self.tools[name]
    
    def list_tools(self) -> List[str]:
        """List all registered tool names."""
        return list(self.tools.keys())
    
    def get_tool_info(self, name: str) -> Dict[str, Any]:
        """Get tool metadata without the function."""
        tool = self.get_tool(name)
        return {
            "name": tool["name"],
            "description": tool["description"],
            "parameters": tool["parameters"]
        }
    
    def execute_tool(self, name: str, **kwargs) -> Dict[str, Any]:
        """
        Execute a registered tool.
        
        Returns:
            Standardized format: {"success": bool, "data": {}, "error": str}
        """
        tool = self.get_tool(name)
        func = tool["function"]
        
        try:
            # Validate parameters
            sig = inspect.signature(func)
            valid_params = {k: v for k, v in kwargs.items() if k in sig.parameters}
            
            # Execute tool
            result = func(**valid_params)
            
            # Ensure standardized format
            if isinstance(result, dict) and "success" in result:
                return result
            else:
                return {"success": True, "data": result, "error": None}
                
        except Exception as e:
            return {
                "success": False,
                "data": {},
                "error": str(e)
            }
    
    def get_available_tools_summary(self) -> str:
        """Get a summary of all tools for LLM context."""
        summary = []
        for name, tool in self.tools.items():
            params = ", ".join([f"{k}: {v}" for k, v in tool["parameters"].items()])
            summary.append(f"- {name}: {tool['description']} (Params: {params})")
        return "\n".join(summary)


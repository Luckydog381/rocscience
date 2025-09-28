"""
Tool registry and function calling system for AI Agent
"""
import json
import inspect
from typing import Dict, List, Any, Callable, Optional, Type, get_type_hints
from dataclasses import dataclass
from enum import Enum
import logging

from tools.settlement import calculate_settlement
from tools.bearing_capacity import calculate_bearing_capacity

logger = logging.getLogger(__name__)


@dataclass
class ToolParameter:
    """Definition of a tool parameter"""
    name: str
    type: str
    description: str
    required: bool = True
    default: Any = None


@dataclass 
class ToolDefinition:
    """Definition of a tool that can be called"""
    name: str
    description: str
    function: Callable
    parameters: List[ToolParameter]
    category: str = "general"


class ParameterType(str, Enum):
    """Supported parameter types"""
    STRING = "string"
    NUMBER = "number" 
    INTEGER = "integer"
    BOOLEAN = "boolean"
    ARRAY = "array"
    OBJECT = "object"


class ToolRegistry:
    """Registry for managing available tools"""
    
    def __init__(self):
        self._tools: Dict[str, ToolDefinition] = {}
        self._register_builtin_tools()
    
    def register_tool(
        self,
        name: str,
        function: Callable,
        description: str,
        category: str = "general"
    ) -> None:
        """Register a new tool"""
        parameters = self._extract_parameters(function)
        
        tool_def = ToolDefinition(
            name=name,
            description=description,
            function=function,
            parameters=parameters,
            category=category
        )
        
        self._tools[name] = tool_def
        logger.info(f"Registered tool: {name}")
    
    def get_tool(self, name: str) -> Optional[ToolDefinition]:
        """Get a tool by name"""
        return self._tools.get(name)
    
    def list_tools(self, category: Optional[str] = None) -> List[ToolDefinition]:
        """List all available tools"""
        tools = list(self._tools.values())
        if category:
            tools = [t for t in tools if t.category == category]
        return tools
    
    def get_tool_schemas(self) -> List[Dict[str, Any]]:
        """Get OpenAI-compatible function schemas"""
        schemas = []
        
        for tool in self._tools.values():
            schema = {
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": {
                        "type": "object",
                        "properties": {},
                        "required": []
                    }
                }
            }
            
            for param in tool.parameters:
                schema["function"]["parameters"]["properties"][param.name] = {
                    "type": param.type,
                    "description": param.description
                }
                
                if param.required:
                    schema["function"]["parameters"]["required"].append(param.name)
            
            schemas.append(schema)
        
        return schemas
    
    async def call_tool(self, name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a tool with given arguments"""
        tool = self.get_tool(name)
        if not tool:
            raise ValueError(f"Tool '{name}' not found")
        
        try:
            # Validate and convert arguments
            validated_args = self._validate_arguments(tool, arguments)
            
            # Call the function
            if inspect.iscoroutinefunction(tool.function):
                result = await tool.function(**validated_args)
            else:
                result = tool.function(**validated_args)
            
            return {
                "status": "success",
                "tool": name,
                "arguments": validated_args,
                "result": result
            }
            
        except Exception as e:
            logger.error(f"Tool '{name}' execution failed: {e}")
            return {
                "status": "error", 
                "tool": name,
                "arguments": arguments,
                "error": str(e)
            }
    
    def _register_builtin_tools(self) -> None:
        """Register built-in tools"""
        
        # Settlement calculator
        self.register_tool(
            name="calculate_settlement",
            function=calculate_settlement,
            description="Calculate immediate settlement using simplified elastic method. Takes load in kN and Young's modulus in kPa.",
            category="geotechnical"
        )
        
        # Bearing capacity calculator  
        self.register_tool(
            name="calculate_bearing_capacity",
            function=calculate_bearing_capacity,
            description="Calculate ultimate bearing capacity using Terzaghi method for cohesionless soils. Takes footing diameter (m), unit weight (kN/m³), footing depth (m), and friction angle (degrees).",
            category="geotechnical"
        )
    
    def _extract_parameters(self, function: Callable) -> List[ToolParameter]:
        """Extract parameter definitions from function signature"""
        sig = inspect.signature(function)
        type_hints = get_type_hints(function)
        parameters = []
        
        for param_name, param in sig.parameters.items():
            if param_name == 'self':
                continue
                
            param_type = self._python_type_to_json_type(type_hints.get(param_name, str))
            
            # Get description from docstring or use parameter name
            description = f"Parameter: {param_name}"
            
            required = param.default == inspect.Parameter.empty
            default = param.default if param.default != inspect.Parameter.empty else None
            
            parameters.append(ToolParameter(
                name=param_name,
                type=param_type,
                description=description,
                required=required,
                default=default
            ))
        
        return parameters
    
    def _python_type_to_json_type(self, python_type: Type) -> str:
        """Convert Python type to JSON schema type"""
        type_mapping = {
            str: "string",
            int: "integer", 
            float: "number",
            bool: "boolean",
            list: "array",
            dict: "object"
        }
        
        return type_mapping.get(python_type, "string")
    
    def _validate_arguments(self, tool: ToolDefinition, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Validate and convert arguments for a tool"""
        validated = {}
        
        for param in tool.parameters:
            if param.name in arguments:
                value = arguments[param.name]
                # Basic type conversion/validation
                if param.type == "integer" and isinstance(value, (int, float)):
                    validated[param.name] = int(value)
                elif param.type == "number" and isinstance(value, (int, float, str)):
                    validated[param.name] = float(value)
                elif param.type == "string":
                    validated[param.name] = str(value)
                elif param.type == "boolean":
                    validated[param.name] = bool(value)
                else:
                    validated[param.name] = value
            elif param.required:
                raise ValueError(f"Required parameter '{param.name}' missing")
            elif param.default is not None:
                validated[param.name] = param.default
        
        return validated


# Global tool registry
_tool_registry: Optional[ToolRegistry] = None


def get_tool_registry() -> ToolRegistry:
    """Get the global tool registry"""
    global _tool_registry
    if _tool_registry is None:
        _tool_registry = ToolRegistry()
    return _tool_registry

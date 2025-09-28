"""
Tests for Tool Registry functionality
"""
import pytest
from unittest.mock import MagicMock, AsyncMock, patch
from typing import Dict, Any

from core.tool_registry import ToolRegistry, ToolDefinition, ToolParameter
from tools.settlement import calculate_settlement
from tools.bearing_capacity import calculate_bearing_capacity


class TestToolRegistry:
    """Test the Tool Registry system"""
    
    @pytest.fixture
    def registry(self):
        """Fresh tool registry instance"""
        return ToolRegistry()
    
    def test_registry_initialization(self, registry: ToolRegistry):
        """Test that registry initializes with built-in tools"""
        tools = registry.list_tools()
        
        assert len(tools) >= 2  # Should have at least settlement and bearing capacity
        
        tool_names = [tool.name for tool in tools]
        assert "calculate_settlement" in tool_names
        assert "calculate_bearing_capacity" in tool_names
    
    def test_get_tool_by_name(self, registry: ToolRegistry):
        """Test getting a tool by name"""
        tool = registry.get_tool("calculate_settlement")
        
        assert tool is not None
        assert tool.name == "calculate_settlement"
        assert tool.category == "geotechnical"
        assert callable(tool.function)
        assert len(tool.parameters) > 0
    
    def test_get_nonexistent_tool(self, registry: ToolRegistry):
        """Test getting a non-existent tool"""
        tool = registry.get_tool("nonexistent_tool")
        assert tool is None
    
    def test_list_tools_by_category(self, registry: ToolRegistry):
        """Test listing tools by category"""
        geo_tools = registry.list_tools(category="geotechnical")
        
        assert len(geo_tools) >= 2
        for tool in geo_tools:
            assert tool.category == "geotechnical"
    
    def test_register_custom_tool(self, registry: ToolRegistry):
        """Test registering a custom tool"""
        def custom_function(x: int, y: str = "default") -> Dict[str, Any]:
            """A custom test function"""
            return {"x": x, "y": y}
        
        registry.register_tool(
            name="custom_tool",
            function=custom_function,
            description="A custom test tool",
            category="test"
        )
        
        tool = registry.get_tool("custom_tool")
        assert tool is not None
        assert tool.name == "custom_tool"
        assert tool.description == "A custom test tool"
        assert tool.category == "test"
        assert len(tool.parameters) == 2
        
        # Check parameter extraction
        param_names = [p.name for p in tool.parameters]
        assert "x" in param_names
        assert "y" in param_names
        
        # Check required/optional parameters
        x_param = next(p for p in tool.parameters if p.name == "x")
        y_param = next(p for p in tool.parameters if p.name == "y")
        
        assert x_param.required is True
        assert y_param.required is False
    
    @pytest.mark.asyncio
    async def test_call_settlement_tool(self, registry: ToolRegistry):
        """Test calling the settlement calculation tool"""
        result = await registry.call_tool(
            "calculate_settlement",
            {
                "load_kn": 500.0,
                "youngs_modulus_kpa": 30000.0,
                "description": "Test calculation"
            }
        )
        
        assert result["status"] == "success"
        assert result["tool"] == "calculate_settlement"
        assert "result" in result
        assert "results" in result["result"]
        assert "immediate_settlement_mm" in result["result"]["results"]
    
    @pytest.mark.asyncio
    async def test_call_bearing_capacity_tool(self, registry: ToolRegistry):
        """Test calling the bearing capacity calculation tool"""
        result = await registry.call_tool(
            "calculate_bearing_capacity",
            {
                "footing_diameter": 2.0,
                "unit_weight": 18.0,
                "footing_depth": 1.5,
                "friction_angle": 30.0,
                "description": "Test calculation"
            }
        )
        
        assert result["status"] == "success"
        assert result["tool"] == "calculate_bearing_capacity"
        assert "result" in result
        assert "results" in result["result"]
        assert "ultimate_bearing_capacity_kPa" in result["result"]["results"]
    
    @pytest.mark.asyncio
    async def test_call_nonexistent_tool(self, registry: ToolRegistry):
        """Test calling a non-existent tool"""
        with pytest.raises(ValueError, match="Tool 'nonexistent' not found"):
            await registry.call_tool("nonexistent", {})
    
    @pytest.mark.asyncio
    async def test_call_tool_with_missing_required_param(self, registry: ToolRegistry):
        """Test calling tool with missing required parameter"""
        result = await registry.call_tool(
            "calculate_settlement",
            {"load_kn": 500.0}  # Missing youngs_modulus_kpa
        )
        
        assert result["status"] == "error"
        assert "error" in result
    
    @pytest.mark.asyncio
    async def test_call_tool_with_type_conversion(self, registry: ToolRegistry):
        """Test calling tool with automatic type conversion"""
        result = await registry.call_tool(
            "calculate_settlement",
            {
                "load_kn": "500",  # String that should convert to float
                "youngs_modulus_kpa": "30000",
                "description": "Test calculation"
            }
        )
        
        assert result["status"] == "success"
        assert isinstance(result["arguments"]["load_kn"], float)
        assert isinstance(result["arguments"]["youngs_modulus_kpa"], float)
    
    def test_get_tool_schemas(self, registry: ToolRegistry):
        """Test getting OpenAI-compatible tool schemas"""
        schemas = registry.get_tool_schemas()
        
        assert isinstance(schemas, list)
        assert len(schemas) >= 2
        
        # Check schema structure
        schema = schemas[0]
        assert schema["type"] == "function"
        assert "function" in schema
        assert "name" in schema["function"]
        assert "description" in schema["function"]
        assert "parameters" in schema["function"]
        assert "properties" in schema["function"]["parameters"]
        assert "required" in schema["function"]["parameters"]
    
    def test_parameter_extraction_with_types(self, registry: ToolRegistry):
        """Test parameter extraction with different types"""
        def typed_function(
            int_param: int,
            float_param: float,
            str_param: str,
            bool_param: bool,
            optional_param: str = "default"
        ) -> Dict[str, Any]:
            return {}
        
        registry.register_tool(
            name="typed_tool",
            function=typed_function,
            description="Tool with typed parameters"
        )
        
        tool = registry.get_tool("typed_tool")
        params = {p.name: p for p in tool.parameters}
        
        assert params["int_param"].type == "integer"
        assert params["float_param"].type == "number"
        assert params["str_param"].type == "string"
        assert params["bool_param"].type == "boolean"
        assert params["optional_param"].required is False
    
    @pytest.mark.asyncio
    async def test_call_async_tool(self, registry: ToolRegistry):
        """Test calling an async tool"""
        async def async_function(value: int) -> Dict[str, Any]:
            """An async test function"""
            return {"result": value * 2}
        
        registry.register_tool(
            name="async_tool",
            function=async_function,
            description="An async test tool"
        )
        
        result = await registry.call_tool("async_tool", {"value": 5})
        
        assert result["status"] == "success"
        assert result["result"]["result"] == 10
    
    @pytest.mark.asyncio
    async def test_tool_error_handling(self, registry: ToolRegistry):
        """Test tool error handling"""
        def error_function(x: int) -> Dict[str, Any]:
            """Function that raises an error"""
            raise ValueError("Test error")
        
        registry.register_tool(
            name="error_tool",
            function=error_function,
            description="Tool that raises errors"
        )
        
        result = await registry.call_tool("error_tool", {"x": 1})
        
        assert result["status"] == "error"
        assert "Test error" in result["error"]
    
    def test_argument_validation(self, registry: ToolRegistry):
        """Test argument validation"""
        def validation_function(required_int: int, optional_str: str = "default") -> Dict:
            return {}
        
        registry.register_tool(
            name="validation_tool",
            function=validation_function,
            description="Tool for testing validation"
        )
        
        tool = registry.get_tool("validation_tool")
        
        # Test valid arguments
        validated = registry._validate_arguments(tool, {"required_int": 42})
        assert validated["required_int"] == 42
        assert validated["optional_str"] == "default"
        
        # Test missing required parameter
        with pytest.raises(ValueError, match="Required parameter 'required_int' missing"):
            registry._validate_arguments(tool, {"optional_str": "test"})
    
    def test_type_conversion_in_validation(self, registry: ToolRegistry):
        """Test type conversion during validation"""
        def conversion_function(
            int_val: int,
            float_val: float,
            str_val: str,
            bool_val: bool
        ) -> Dict:
            return {}
        
        registry.register_tool(
            name="conversion_tool",
            function=conversion_function,
            description="Tool for testing type conversion"
        )
        
        tool = registry.get_tool("conversion_tool")
        
        validated = registry._validate_arguments(tool, {
            "int_val": 42.5,  # float -> int
            "float_val": "3.14",  # string -> float
            "str_val": 123,  # int -> string
            "bool_val": 1  # int -> bool
        })
        
        assert validated["int_val"] == 42
        assert validated["float_val"] == 3.14
        assert validated["str_val"] == "123"
        assert validated["bool_val"] is True


class TestToolParameterExtraction:
    """Test parameter extraction from function signatures"""
    
    def test_simple_parameters(self):
        """Test extraction of simple parameters"""
        registry = ToolRegistry()
        
        def simple_func(a: int, b: str) -> str:
            return f"{a}: {b}"
        
        params = registry._extract_parameters(simple_func)
        
        assert len(params) == 2
        assert params[0].name == "a"
        assert params[0].type == "integer"
        assert params[0].required is True
        
        assert params[1].name == "b" 
        assert params[1].type == "string"
        assert params[1].required is True
    
    def test_optional_parameters(self):
        """Test extraction of optional parameters"""
        registry = ToolRegistry()
        
        def optional_func(a: int, b: str = "default") -> str:
            return f"{a}: {b}"
        
        params = registry._extract_parameters(optional_func)
        
        assert len(params) == 2
        assert params[0].required is True
        assert params[1].required is False
        assert params[1].default == "default"
    
    def test_no_type_hints(self):
        """Test extraction without type hints"""
        registry = ToolRegistry()
        
        def no_hints_func(a, b="default"):
            return f"{a}: {b}"
        
        params = registry._extract_parameters(no_hints_func)
        
        assert len(params) == 2
        # Should default to string type
        assert params[0].type == "string"
        assert params[1].type == "string"


class TestGlobalToolRegistry:
    """Test the global tool registry singleton"""
    
    def test_get_global_registry(self):
        """Test getting the global registry instance"""
        from core.tool_registry import get_tool_registry
        
        registry1 = get_tool_registry()
        registry2 = get_tool_registry()
        
        # Should be the same instance
        assert registry1 is registry2
    
    def test_global_registry_has_tools(self):
        """Test that global registry has built-in tools"""
        from core.tool_registry import get_tool_registry
        
        registry = get_tool_registry()
        tools = registry.list_tools()
        
        assert len(tools) >= 2
        tool_names = [tool.name for tool in tools]
        assert "calculate_settlement" in tool_names
        assert "calculate_bearing_capacity" in tool_names

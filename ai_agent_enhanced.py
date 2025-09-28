"""
Enhanced AI Agent with proper tool calling and session management
"""
import json
import logging
import re
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime

from llama_index.llms.google_genai import GoogleGenAI

from core.session_manager import (
    get_session_manager, 
    SessionManager, 
    ConversationSession, 
    ChatMessage, 
    MessageRole
)
from core.tool_registry import get_tool_registry, ToolRegistry
from core.exceptions import (
    ToolExecutionError, 
    RAGRetrievalError, 
    SessionNotFoundError, 
    ValidationError
)
from core.response_models import DetailedToolCall
from rag.retriever import HybridRetriever
from config.settings import settings

logger = logging.getLogger(__name__)


class EnhancedAIAgent:
    """
    Enhanced AI Agent with proper tool calling, session management, and RAG integration
    """
    
    def __init__(
        self,
        session_manager: Optional[SessionManager] = None,
        tool_registry: Optional[ToolRegistry] = None,
        retriever: Optional[HybridRetriever] = None
    ):
        self.session_manager = session_manager or get_session_manager()
        self.tool_registry = tool_registry or get_tool_registry()
        self.retriever = retriever or HybridRetriever()
        
        # Initialize LLM for function calling
        self.llm = GoogleGenAI(
            model_name=settings.llm_model,
            api_key=settings.google_api_key
        )
        
        logger.info("Enhanced AI Agent initialized")
    
    def _extract_numerical_value(self, text: str, keywords: List[str], units: List[str] = None) -> Optional[float]:
        """
        Extract a numerical value from text based on keywords and optional units
        
        Args:
            text: The text to search in
            keywords: List of keywords to look for (e.g., ['load', 'force'])
            units: Optional list of expected units (e.g., ['kN', 'kPa'])
        
        Returns:
            Extracted numerical value or None if not found
        """
        text_lower = text.lower()
        
        # Create patterns for different ways users might specify values
        patterns = []
        
        for keyword in keywords:
            # Pattern 1: "load = 100 kN" or "load: 100 kN"
            patterns.append(rf'{keyword}\s*[=:]\s*(\d+(?:\.\d+)?)\s*({"|".join(units) if units else ""})')
            # Pattern 2: "load of 100 kN" or "load 100 kN" 
            patterns.append(rf'{keyword}\s+(?:of\s+)?(\d+(?:\.\d+)?)\s*({"|".join(units) if units else ""})')
            # Pattern 3: "100 kN load"
            if units:
                patterns.append(rf'(\d+(?:\.\d+)?)\s*({"|".join(units)})\s+{keyword}')
        
        # Try patterns that look for specific keyword-number pairs more precisely
        for keyword in keywords:
            # Look for keyword followed by number within reasonable distance
            keyword_pattern = rf'\b{keyword}\b.*?(\d+(?:\.\d+)?)'
            matches = re.findall(keyword_pattern, text_lower, re.IGNORECASE)
            if matches:
                # Find the match position and ensure it's close to the keyword
                full_match = re.search(rf'\b{keyword}\b.*?(\d+(?:\.\d+))', text_lower, re.IGNORECASE)
                if full_match and len(full_match.group(0)) < 50:  # Match should be within 50 chars
                    try:
                        return float(matches[0])
                    except ValueError:
                        continue
        
        # Also look for standalone numbers near keywords
        for keyword in keywords:
            # Find keyword position and look for numbers nearby
            keyword_match = re.search(rf'\b{keyword}\b', text_lower)
            if keyword_match:
                # Look for numbers within 20 characters before or after the keyword
                start = max(0, keyword_match.start() - 20)
                end = min(len(text), keyword_match.end() + 20)
                nearby_text = text[start:end]
                
                number_matches = re.findall(r'\d+(?:\.\d+)?', nearby_text)
                if number_matches:
                    try:
                        return float(number_matches[0])
                    except ValueError:
                        continue
        
        # Try all patterns
        for pattern in patterns:
            matches = re.findall(pattern, text_lower, re.IGNORECASE)
            if matches:
                try:
                    # Return the first numerical value found
                    return float(matches[0][0] if isinstance(matches[0], tuple) else matches[0])
                except (ValueError, IndexError):
                    continue
        
        return None
    
    def _extract_settlement_parameters(self, message: str) -> Dict[str, float]:
        """Extract settlement calculation parameters from user message"""
        parameters = {}
        message_lower = message.lower()
        
        # More specific extraction for load - more flexible patterns
        load_patterns = [
            r'load\s*[=:of]*\s*(\d+(?:\.\d+)?)\s*kn',
            r'load\s+(\d+(?:\.\d+)?)\s*kn',
            r'(\d+(?:\.\d+)?)\s*kn\s+load',
            r'force\s*[=:of]*\s*(\d+(?:\.\d+)?)\s*kn',
            r'applied\s+load\s*[=:of]*\s*(\d+(?:\.\d+)?)\s*kn',
            r'load.*?(\d+(?:\.\d+)?)',  # fallback: any number after "load"
        ]
        
        for pattern in load_patterns:
            match = re.search(pattern, message_lower)
            if match:
                try:
                    parameters['load'] = float(match.group(1))
                    break
                except ValueError:
                    continue
        
        # More specific extraction for Young's modulus - more flexible patterns  
        modulus_patterns = [
            r'young\s*modulus\s*[=:of]*\s*(\d+(?:\.\d+)?)\s*kpa',
            r'modulus\s*[=:of]*\s*(\d+(?:\.\d+)?)\s*kpa', 
            r'elastic\s*modulus\s*[=:of]*\s*(\d+(?:\.\d+)?)\s*kpa',
            r'youngs?\s*modulus\s+(\d+(?:\.\d+)?)\s*kpa',
            r'modulus\s+(\d+(?:\.\d+)?)\s*kpa',
            r'(\d+(?:\.\d+)?)\s*kpa\s+modulus',
            r'modulus.*?(\d+(?:\.\d+)?)',  # fallback: any number after "modulus"
        ]
        
        for pattern in modulus_patterns:
            match = re.search(pattern, message_lower)
            if match:
                try:
                    modulus_value = float(match.group(1))
                    # Convert common units to kPa
                    if 'mpa' in message_lower:
                        modulus_value *= 1000  # MPa to kPa
                    elif 'gpa' in message_lower:
                        modulus_value *= 1000000  # GPa to kPa
                    parameters['young_modulus'] = modulus_value
                    break
                except ValueError:
                    continue
        
        return parameters
    
    def _extract_bearing_capacity_parameters(self, message: str) -> Dict[str, float]:
        """Extract bearing capacity calculation parameters from user message"""
        parameters = {}
        message_lower = message.lower()
        
        # Extract footing diameter/width
        diameter_patterns = [
            r'diameter\s*[=:]*\s*(\d+(?:\.\d+)?)\s*m',
            r'footing\s+diameter\s*[=:]*\s*(\d+(?:\.\d+)?)\s*m',
            r'width\s*[=:]*\s*(\d+(?:\.\d+)?)\s*m',
            r'diameter.*?(\d+(?:\.\d+)?)',  # fallback
        ]
        
        for pattern in diameter_patterns:
            match = re.search(pattern, message_lower)
            if match:
                try:
                    diameter_value = float(match.group(1))
                    # Convert units if needed (assuming meters by default)
                    if 'ft' in message_lower or 'feet' in message_lower:
                        diameter_value *= 0.3048
                    parameters['footing_diameter'] = diameter_value
                    break
                except ValueError:
                    continue
        
        # Extract unit weight
        weight_patterns = [
            r'unit\s+weight\s*[=:]*\s*(\d+(?:\.\d+)?)\s*kn/m',
            r'weight\s*[=:]*\s*(\d+(?:\.\d+)?)\s*kn/m',
            r'density\s*[=:]*\s*(\d+(?:\.\d+)?)\s*kn/m',
            r'gamma\s*[=:]*\s*(\d+(?:\.\d+)?)\s*kn/m',
            r'weight.*?(\d+(?:\.\d+)?)',  # fallback
        ]
        
        for pattern in weight_patterns:
            match = re.search(pattern, message_lower)
            if match:
                try:
                    weight_value = float(match.group(1))
                    # No unit conversion needed, assuming kN/m³
                    parameters['unit_weight'] = weight_value
                    break
                except ValueError:
                    continue
        
        # Extract footing depth
        depth_patterns = [
            r'depth\s*[=:]*\s*(\d+(?:\.\d+)?)\s*m',
            r'footing\s+depth\s*[=:]*\s*(\d+(?:\.\d+)?)\s*m',
            r'foundation\s+depth\s*[=:]*\s*(\d+(?:\.\d+)?)\s*m',
            r'depth.*?(\d+(?:\.\d+)?)',  # fallback
        ]
        
        for pattern in depth_patterns:
            match = re.search(pattern, message_lower)
            if match:
                try:
                    depth_value = float(match.group(1))
                    # Convert units if needed (assuming meters by default)
                    if 'ft' in message_lower or 'feet' in message_lower:
                        depth_value *= 0.3048
                    parameters['footing_depth'] = depth_value
                    break
                except ValueError:
                    continue
        
        # Extract friction angle
        angle_patterns = [
            r'friction\s+angle\s*[=:]*\s*(\d+(?:\.\d+)?)\s*degree',
            r'angle\s*[=:]*\s*(\d+(?:\.\d+)?)\s*degree',
            r'phi\s*[=:]*\s*(\d+(?:\.\d+)?)\s*degree',
            r'friction\s+angle.*?(\d+(?:\.\d+)?)',  # fallback
            r'angle.*?(\d+(?:\.\d+)?)',  # fallback
        ]
        
        for pattern in angle_patterns:
            match = re.search(pattern, message_lower)
            if match:
                try:
                    angle_value = float(match.group(1))
                    parameters['friction_angle'] = angle_value
                    break
                except ValueError:
                    continue
        
        return parameters

    def _generate_missing_parameter_prompt(self, calculation_type: str, missing_params: List[str]) -> str:
        """Generate a prompt asking for missing parameters"""
        
        if calculation_type == "settlement":
            param_descriptions = {
                'load': 'applied load (e.g., 150 kN)',
                'young_modulus': "Young's modulus of the soil (e.g., 25000 kPa)"
            }
            example = "For example: 'Calculate settlement with load = 150 kN and modulus = 25000 kPa'"
            
        elif calculation_type == "bearing_capacity":
            param_descriptions = {
                'footing_diameter': 'footing diameter or width (e.g., 3 m)',
                'unit_weight': 'soil unit weight (e.g., 18 kN/m³)',
                'footing_depth': 'footing depth or embedment (e.g., 1.5 m)',
                'friction_angle': 'soil friction angle (e.g., 30 degrees)'
            }
            example = "For example: 'Calculate bearing capacity with diameter = 3 m, weight = 18 kN/m³, depth = 1.5 m, friction angle = 30 degrees'"
        
        missing_descriptions = [param_descriptions[param] for param in missing_params if param in param_descriptions]
        
        if len(missing_params) == 1:
            prompt = f"I need the {missing_descriptions[0]} to perform the {calculation_type} calculation."
        else:
            prompt = f"I need the following parameters to perform the {calculation_type} calculation:\n"
            prompt += "\n".join([f"• {desc}" for desc in missing_descriptions])
        
        prompt += f"\n\n{example}"
        prompt += "\n\nCould you please provide these values?"
        
        return prompt
    
    async def create_session(self, user_id: Optional[str] = None) -> str:
        """Create a new conversation session"""
        session = self.session_manager.create_session(user_id=user_id)
        logger.info(f"Created new session: {session.session_id}")
        return session.session_id
    
    async def process_message(
        self, 
        session_id: str, 
        message: str,
        include_rag: bool = True,
        max_tool_calls: int = 3
    ) -> Dict[str, Any]:
        """
        Process a user message with tool calling and RAG integration
        """
        # Get session
        session = self.session_manager.get_session(session_id)
        if not session:
            raise SessionNotFoundError(f"Session {session_id} not found or expired")
        
        logger.info(f"Processing message in session {session_id}: {message}")
        
        # Add user message to session
        user_message = ChatMessage(
            role=MessageRole.USER,
            content=message
        )
        session.add_message(user_message)
        
        try:
            # Step 1: Retrieve relevant context using RAG
            rag_context = ""
            sources = []  # Collect sources
            if include_rag:
                try:
                    # Try the full query first (needs LLM for answer generation)
                    rag_response = await self.retriever.query(message)
                    rag_context = rag_response.answer
                    sources = [
                        {
                            "content": source.text,
                            "source": source.metadata.get("source", "unknown"),
                            "score": source.score if hasattr(source, 'score') else None,
                            "metadata": {
                                "title": source.metadata.get("title", "Document"),
                                "source_type": source.metadata.get("source_type", "document"),
                                "link": source.metadata.get("link", None)
                            }
                        }
                        for source in rag_response.sources
                    ]
                    logger.info(f"Retrieved RAG context: {len(rag_context)} characters")
                except Exception as e:
                    logger.warning(f"RAG query failed: {e}. Attempting search-only fallback.")
                    try:
                        # Fallback to search-only mode (doesn't need LLM)
                        search_results = await self.retriever.search_documents(message, top_k=5)
                        sources = [
                            {
                                "content": source.text,
                                "source": source.metadata.get("source", "unknown"),
                                "score": source.score if hasattr(source, 'score') else None,
                                "metadata": {
                                    "title": source.metadata.get("title", "Document"),
                                    "source_type": source.metadata.get("source_type", "document"),
                                    "link": source.metadata.get("link", None)
                                }
                            }
                            for source in search_results
                        ]
                        # Create basic context from search results
                        rag_context = "\n".join([source.text[:200] + "..." for source in search_results[:3]])
                        logger.info(f"Used search fallback, found {len(sources)} sources")
                    except Exception as search_error:
                        logger.error(f"Both RAG query and search fallback failed: {search_error}")
                        rag_context = "No relevant documentation found."

            # Step 2: Prepare conversation history for LLM
            conversation_history = self._format_conversation_for_llm(session, rag_context)

            # Step 3: Generate response with potential tool calls
            response = await self._generate_response_with_tools(
                conversation_history, 
                max_tool_calls=max_tool_calls
            )

            # Step 4: Add assistant response to session
            assistant_message = ChatMessage(
                role=MessageRole.ASSISTANT,
                content=response["content"],
                metadata={
                    "tool_calls_made": response.get("tool_calls", []),
                    "tool_calls_detailed": [tool_call.dict() for tool_call in response.get("tool_calls_detailed", [])],
                    "rag_context_used": bool(rag_context),
                    "processing_time": response.get("processing_time", 0),
                    "sources": sources  # Include sources in metadata
                }
            )
            session.add_message(assistant_message)
            
            # Update session
            self.session_manager.update_session(session)
            
            return {
                "session_id": session_id,
                "response": response["content"],
                "sources": sources,  # Include sources for frontend confidence display
                "tool_calls": response.get("tool_calls", []),
                "tool_calls_detailed": response.get("tool_calls_detailed", []),
                "rag_context_used": bool(rag_context),
                "message_count": len(session.messages),
                "processing_time": response.get("processing_time", 0)
            }
            
        except Exception as e:
            logger.error(f"Error processing message: {e}")
            
            # Add error message to session
            error_message = ChatMessage(
                role=MessageRole.ASSISTANT,
                content=f"I'm sorry, I encountered an error while processing your message: {str(e)}",
                metadata={"error": str(e)}
            )
            session.add_message(error_message)
            self.session_manager.update_session(session)
            
            raise
    
    async def _generate_response_with_tools(
        self, 
        conversation_history: List[Dict[str, str]],
        max_tool_calls: int = 3
    ) -> Dict[str, Any]:
        """
        Generate response with tool calling capabilities
        """
        start_time = datetime.utcnow()
        tool_calls = []
        
        # Get available tools
        tool_schemas = self.tool_registry.get_tool_schemas()
        
        # Create system message with tool information
        system_prompt = self._create_system_prompt_with_tools()
        
        # For now, use a simplified approach since Google Gemini doesn't support function calling
        # In a production environment, you'd want to use a model that supports function calling
        response_content = await self._generate_simple_response(
            conversation_history, 
            system_prompt,
            tool_calls
        )
        
        processing_time = (datetime.utcnow() - start_time).total_seconds()
        
        # Convert DetailedToolCall objects to dictionaries for tool_calls field
        tool_calls_dict = []
        for tool_call in tool_calls:
            if hasattr(tool_call, 'dict'):
                # Convert DetailedToolCall to dict
                tool_dict = tool_call.dict()
                tool_calls_dict.append(tool_dict)
            else:
                tool_calls_dict.append(tool_call)
        
        return {
            "content": response_content,
            "tool_calls": tool_calls_dict,  # Dict format for backward compatibility
            "tool_calls_detailed": tool_calls,  # DetailedToolCall objects for enhanced frontend
            "processing_time": processing_time
        }
    
    async def _analyze_tool_intent(self, user_message: str) -> Dict[str, Any]:
        """
        Use LLM to analyze user intent and determine which tools to use
        """
        tools_info = self.tool_registry.list_tools()
        tools_description = ""
        for tool in tools_info:
            params = ", ".join([f"{p.name} ({p.type})" for p in tool.parameters])
            tools_description += f"- {tool.name}: {tool.description} | Parameters: {params}\n"
        
        intent_prompt = f"""You are an expert geotechnical engineering assistant. Analyze the user's message and determine if they need any calculations performed.

Available tools:
{tools_description}

User message: "{user_message}"

Analyze this message and respond with ONLY a JSON object in this exact format:
{{
    "needs_calculation": true/false,
    "tool_name": "tool_name_if_needed" or null,
    "reasoning": "brief explanation of your decision",
    "confidence": 0.0-1.0
}}

Rules:
- Only set needs_calculation to true if the user is clearly asking for a specific engineering calculation
- Choose the most appropriate tool based on what they're asking for
- If unsure or if they're just asking general questions, set needs_calculation to false
- Be conservative - only trigger tools when you're confident they want a calculation

Examples:
- "What is settlement?" → {{"needs_calculation": false, "tool_name": null, "reasoning": "asking for definition, not calculation"}}
- "I need to calculate the settlement of my foundation" → {{"needs_calculation": true, "tool_name": "calculate_settlement", "reasoning": "clearly requesting settlement calculation"}}
- "How do I determine bearing capacity?" → {{"needs_calculation": false, "tool_name": null, "reasoning": "asking for methodology, not calculation"}}
"""

        try:
            response = await self.llm.acomplete(intent_prompt)
            response_text = str(response).strip()
            
            # Try to extract JSON from the response
            import json
            # Look for JSON object in the response
            start_idx = response_text.find('{')
            end_idx = response_text.rfind('}') + 1
            
            if start_idx != -1 and end_idx > start_idx:
                json_str = response_text[start_idx:end_idx]
                return json.loads(json_str)
            else:
                # Fallback if JSON parsing fails
                return {
                    "needs_calculation": False,
                    "tool_name": None,
                    "reasoning": "Could not parse LLM response",
                    "confidence": 0.0
                }
                
        except Exception as e:
            logger.error(f"Error in tool intent analysis: {e}")
            return {
                "needs_calculation": False,
                "tool_name": None,
                "reasoning": f"Error in analysis: {str(e)}",
                "confidence": 0.0
            }

    async def _generate_simple_response(
        self,
        conversation_history: List[Dict[str, str]],
        system_prompt: str,
        tool_calls: List[Dict[str, Any]]
    ) -> str:
        """
        Generate a response using LLM-based tool selection
        """
        # Get the last user message
        last_user_message = ""
        for msg in reversed(conversation_history):
            if msg.get("role") == "user":
                last_user_message = msg.get("content", "")
                break
        
        # Use LLM to analyze if tools are needed
        intent_analysis = await self._analyze_tool_intent(last_user_message)
        
        logger.info(f"Tool intent analysis: {intent_analysis}")
        
        # If LLM determines a calculation is needed
        if intent_analysis.get("needs_calculation", False) and intent_analysis.get("tool_name"):
            tool_name = intent_analysis["tool_name"]
            
            if tool_name == "calculate_settlement":
                return await self._handle_settlement_calculation(last_user_message, tool_calls)
            elif tool_name == "calculate_bearing_capacity":
                return await self._handle_bearing_capacity_calculation(last_user_message, tool_calls)
        
        # For non-calculation queries, use the LLM to generate a regular response
        full_prompt = system_prompt + "\n\n"
        
        for msg in conversation_history[-10:]:  # Last 10 messages for context
            role = msg.get("role", "user")
            content = msg.get("content", "")
            full_prompt += f"{role.title()}: {content}\n"
        
        full_prompt += "\nAssistant: "
        
        try:
            response = await self.llm.acomplete(full_prompt)
            return str(response)
        except Exception as e:
            logger.error(f"LLM generation failed: {e}")
            return "I'm sorry, I couldn't generate a proper response at the moment. Please try again or ask for a specific calculation."

    async def _handle_settlement_calculation(self, user_message: str, tool_calls: List) -> str:
        """Handle settlement calculation with parameter extraction"""
        # Extract parameters from user message
        extracted_params = self._extract_settlement_parameters(user_message)
        
        # Check for missing required parameters
        required_params = ['load', 'young_modulus']
        missing_params = [param for param in required_params if param not in extracted_params]
        
        # If any parameters are missing, ask for them
        if missing_params:
            return self._generate_missing_parameter_prompt("settlement", missing_params)
        
        # All parameters present - proceed with calculation
        load = extracted_params['load']
        young_modulus = extracted_params['young_modulus']
        
        description = f"Settlement calculation with load {load} kN and Young's modulus {young_modulus} kPa (all from user input)"
        
        parameters = {
            "load": load,
            "young_modulus": young_modulus,
            "description": description
        }
        
        tool_start_time = datetime.utcnow()
        tool_result = await self.tool_registry.call_tool("calculate_settlement", parameters)
        tool_execution_time = (datetime.utcnow() - tool_start_time).total_seconds() * 1000
        
        # Create detailed tool call info
        detailed_tool_call = DetailedToolCall(
            tool_name="calculate_settlement",
            tool_category="geotechnical",
            description="Calculate immediate settlement using simplified elastic method",
            parameters=parameters,
            result=tool_result.get("result") if tool_result["status"] == "success" else None,
            status=tool_result["status"],
            error_message=tool_result.get("error") if tool_result["status"] == "error" else None,
            execution_time_ms=tool_execution_time,
            timestamp=datetime.utcnow()
        )
        
        tool_calls.append(detailed_tool_call)
        
        if detailed_tool_call.status == "success" and detailed_tool_call.result:
            result = detailed_tool_call.result
            
            return f"I've calculated the settlement for you. Here are the results:\n\n" \
                   f"**Settlement Calculation Results:**\n" \
                   f"- Immediate Settlement: {result['results']['immediate_settlement_mm']:.2f} mm\n" \
                   f"- Method: {result['method']}\n" \
                   f"- Load Applied: {result['inputs']['load_kN']} kN\n" \
                   f"- Young's Modulus: {result['inputs']['young_modulus_kPa']} kPa\n" \
                   f"- Execution Time: {detailed_tool_call.execution_time_ms:.1f} ms\n\n" \
                   f"The calculation uses the simplified elastic method: settlement = load / Young's modulus."
        else:
            return f"I encountered an error while calculating settlement: {detailed_tool_call.error_message}"

    async def _handle_bearing_capacity_calculation(self, user_message: str, tool_calls: List) -> str:
        """Handle bearing capacity calculation with parameter extraction"""
        # Extract parameters from user message
        extracted_params = self._extract_bearing_capacity_parameters(user_message)
        
        # Check for missing required parameters
        required_params = ['footing_diameter', 'unit_weight', 'footing_depth', 'friction_angle']
        missing_params = [param for param in required_params if param not in extracted_params]
        
        # If any parameters are missing, ask for them
        if missing_params:
            return self._generate_missing_parameter_prompt("bearing_capacity", missing_params)
        
        # All parameters present - proceed with calculation
        footing_diameter = extracted_params['footing_diameter']
        unit_weight = extracted_params['unit_weight']
        footing_depth = extracted_params['footing_depth']
        friction_angle = extracted_params['friction_angle']
        
        description = f"Bearing capacity calculation with diameter {footing_diameter} m, unit weight {unit_weight} kN/m³, depth {footing_depth} m, friction angle {friction_angle}° (all from user input)"
        
        parameters = {
            "footing_diameter": footing_diameter,
            "unit_weight": unit_weight,
            "footing_depth": footing_depth,
            "friction_angle": friction_angle,
            "description": description
        }
        
        tool_start_time = datetime.utcnow()
        tool_result = await self.tool_registry.call_tool("calculate_bearing_capacity", parameters)
        tool_execution_time = (datetime.utcnow() - tool_start_time).total_seconds() * 1000
        
        # Create detailed tool call info
        detailed_tool_call = DetailedToolCall(
            tool_name="calculate_bearing_capacity",
            tool_category="geotechnical",
            description="Calculate ultimate bearing capacity using Terzaghi method for cohesionless soils",
            parameters=parameters,
            result=tool_result.get("result") if tool_result["status"] == "success" else None,
            status=tool_result["status"],
            error_message=tool_result.get("error") if tool_result["status"] == "error" else None,
            execution_time_ms=tool_execution_time,
            timestamp=datetime.utcnow()
        )
        
        tool_calls.append(detailed_tool_call)
        
        if detailed_tool_call.status == "success" and detailed_tool_call.result:
            result = detailed_tool_call.result
            factors = result["bearing_capacity_factors"]
            
            return f"I've calculated the bearing capacity for you. Here are the results:\n\n" \
                   f"**Bearing Capacity Calculation Results:**\n" \
                   f"- Ultimate Bearing Capacity: {result['results']['ultimate_bearing_capacity_kPa']:.2f} kPa\n" \
                   f"- Method: {result['method']}\n" \
                   f"- Footing Diameter: {result['inputs']['footing_diameter_m']} m\n" \
                   f"- Unit Weight: {result['inputs']['unit_weight_kN_m3']} kN/m³\n" \
                   f"- Footing Depth: {result['inputs']['footing_depth_m']} m\n" \
                   f"- Friction Angle: {result['inputs']['friction_angle_deg']}°\n" \
                   f"- Execution Time: {detailed_tool_call.execution_time_ms:.1f} ms\n\n" \
                   f"**Bearing Capacity Factors:**\n" \
                   f"- Nc: {factors['Nc']:.2f}\n" \
                   f"- Nq: {factors['Nq']:.2f}\n" \
                   f"- Nr: {factors['Nr']:.2f}\n\n" \
                   f"Formula used: q_ult = γ*Df*Nq + 0.5*γ*B*Nr"
        else:
            return f"I encountered an error while calculating bearing capacity: {detailed_tool_call.error_message}"
    
    def _create_system_prompt_with_tools(self) -> str:
        """Create system prompt with available tools"""
        tools = self.tool_registry.list_tools()
        tool_descriptions = []
        
        for tool in tools:
            params = ", ".join([f"{p.name}: {p.description}" for p in tool.parameters])
            tool_descriptions.append(f"- {tool.name}: {tool.description} (Parameters: {params})")
        
        return f"""You are a helpful AI assistant specializing in geotechnical engineering. 

You have access to the following tools:
{chr(10).join(tool_descriptions)}

You can help users with:
1. Settlement analysis calculations
2. Bearing capacity calculations  
3. General questions about geotechnical engineering
4. Information from technical documentation

When users ask for calculations, use the appropriate tools. Always explain your reasoning and provide clear, detailed results."""
    
    def _format_conversation_for_llm(
        self, 
        session: ConversationSession, 
        rag_context: str = ""
    ) -> List[Dict[str, str]]:
        """Format conversation history for LLM"""
        messages = []
        
        # Add RAG context if available
        if rag_context:
            messages.append({
                "role": "system",
                "content": f"Relevant documentation context:\n{rag_context}"
            })
        
        # Add conversation messages
        for msg in session.get_messages(limit=20):  # Last 20 messages
            messages.append({
                "role": msg.role.value,
                "content": msg.content
            })
        
        return messages
    
    def get_session_history(self, session_id: str, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """Get conversation history for a session"""
        session = self.session_manager.get_session(session_id)
        if not session:
            raise SessionNotFoundError(f"Session {session_id} not found")
        
        messages = session.get_messages(limit=limit)
        return [
            {
                "role": msg.role.value,
                "content": msg.content,
                "timestamp": msg.timestamp.isoformat(),
                "metadata": msg.metadata
            }
            for msg in messages
            if msg.role != MessageRole.SYSTEM  # Hide system messages from users
        ]
    
    def delete_session(self, session_id: str) -> bool:
        """Delete a conversation session without invoking the Gemini model"""
        # Directly call the session manager to delete the session
        return self.session_manager.delete_session(session_id)

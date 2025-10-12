import os
from fastapi import Depends
from app.services.rag_service import RAGService, get_rag_service
from app.services.calc_service import calc_service, evaluate_expression
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain.tools import Tool
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from app.config import settings
from langchain_core.pydantic_v1 import BaseModel, Field
from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session

# --- LLM Initialization ---
# The settings object from app/config.py automatically loads the .env file.
# Initialize the LLM instance using settings
llm = ChatGoogleGenerativeAI(
    model=settings.LLM_MODEL, 
    google_api_key=settings.GOOGLE_API_KEY, 
    temperature=0.3
)

# --- Tool Input Schemas ---
class RagInput(BaseModel):
    query: str = Field(description="The user's query for the RAG system.")
    # In a real scenario, you might have more complex filter logic
    filter_document_type: Optional[str] = Field(None, description="The type of document to filter by (e.g., 'technical_spec', 'manual').")

class SettlementInput(BaseModel):
    load: float = Field(description="The load on the footing.")
    youngs_modulus: float = Field(description="The Young's Modulus of the soil.")

class BearingCapacityInput(BaseModel):
    friction_angle: float = Field(description="The friction angle of the soil (in degrees).")
    unit_weight: float = Field(description="The unit weight of the soil.")
    footing_depth: float = Field(description="The depth of the footing.")
    footing_width: float = Field(description="The width of the footing.")

# --- Agent Logic ---

class AgentService:
    def __init__(self, rag_service: RAGService):
        self.rag_service = rag_service
        self.llm = llm
        self._last_rag_results = None  # Initialize attribute to store RAG results
        self.langchain_tools = self._create_langchain_tools()
        self.agent_executor = self._create_agent_executor()
        
        # Keep legacy tools for backward compatibility
        self.tools = {
            "rag_query": self.run_rag,
            "calculate_settlement": self.run_settlement_calculation,
            "calculate_bearing_capacity": self.run_bearing_capacity_calculation,
        }
        self.system_prompt = self._build_system_prompt()
        self.prompt_template = ChatPromptTemplate.from_messages(
            [
                ("system", self.system_prompt),
                ("user", "{input}"),
            ]
        )

    def _search_documents_impl(self, query: str) -> str:
        """
        Implementation of document search. Separated as a class method to properly
        store RAG results in instance attribute for later retrieval.
        """
        try:
            result = self.rag_service.query_simple(
                query=query,
                collection_name="documents",
                filters=None
                # k will use default from RAG_TOP_K config
            )
            
            if not result or not result.get("results"):
                return "No documents found. User needs to upload documents first."
            
            # Store raw results for frontend display (including content)
            import json
            raw_results = []
            for idx, res in enumerate(result["results"], 1):
                score = res.get("score", 0) * 100
                content = res.get("content", "")
                metadata = res.get("metadata", {})
                source = metadata.get("source", "Unknown")
                raw_results.append({
                    "id": idx,
                    "score": round(score, 1),
                    "source": source,
                    "content": content  # Include content for storage
                })
            
            # Store structured data - now works because this is a proper method
            self._last_rag_results = raw_results
            
            # Return simple text for the agent
            formatted_results = []
            for idx, res in enumerate(result["results"], 1):
                score = res.get("score", 0) * 100
                content = res.get("content", "")
                metadata = res.get("metadata", {})
                source = metadata.get("source", "Unknown")
                formatted_results.append(
                    f"Result {idx} ({score:.1f}% match):\n{content}\nSource: {source}"
                )
            return "\n\n".join(formatted_results)
        except Exception as e:
            return f"Error searching documents: {str(e)}"

    def _create_langchain_tools(self) -> List[Tool]:
        """Create LangChain tools for intelligent agent"""
        
        def calculate(expression: str) -> str:
            """
            Perform mathematical calculations. Use for math problems like '2+2', 
            'sqrt(16)', 'sin(3.14)', etc. Supports +, -, *, /, **, sqrt, sin, cos, tan, log, exp.
            """
            try:
                result = evaluate_expression(expression)
                return f"Calculation result: {result}"
            except Exception as e:
                return f"Error calculating: {str(e)}"

        return [
            Tool(
                name="search_documents",
                func=self._search_documents_impl,  # Now uses class method
                description="Search documents for specific information using RAG"
            ),
            Tool(
                name="calculate",
                func=calculate,
                description="Perform mathematical calculations and evaluate expressions"
            ),
        ]

    def _create_agent_executor(self) -> AgentExecutor:
        """Create agent executor with intelligent tool selection"""
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are an intelligent AI assistant. Analyze the user's query and decide the best approach:

**WHEN TO USE TOOLS:**
1. **search_documents**: User asks about uploaded documents, technical specs, or specific information
2. **calculate**: User asks to perform math calculations or evaluate expressions

**WHEN TO ASK FOR CLARIFICATION:**
- Query is vague or ambiguous
- Missing critical information needed to answer
- Multiple interpretations possible

**WHEN TO USE GENERAL KNOWLEDGE:**
- Greetings, casual conversation
- General questions not requiring documents
- Common knowledge topics
- Conceptual explanations

**DECISION RULES:**
- If unsure whether info is in documents, USE search_documents tool first
- If no relevant documents found, then provide general knowledge answer
- For math problems, ALWAYS use calculate tool
- Be helpful and conversational

Current chat history provides context for follow-up questions."""),
            MessagesPlaceholder(variable_name="chat_history", optional=True),
            ("human", "{input}"),
            MessagesPlaceholder(variable_name="agent_scratchpad"),
        ])

        agent = create_tool_calling_agent(self.llm, self.langchain_tools, prompt)
        
        return AgentExecutor(
            agent=agent,
            tools=self.langchain_tools,
            verbose=True,
            handle_parsing_errors=True,
            max_iterations=3,
            return_intermediate_steps=True,
        )

    def process_chat(
        self,
        query: str,
        chat_history: List[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        Intelligent chat processing with automatic tool selection.
        Returns detailed information about tool usage and decision process.
        """
        try:
            # Format chat history
            formatted_history = []
            if chat_history:
                for msg in chat_history[-10:]:
                    role = msg.get("role", "user")
                    content = msg.get("content", "")
                    if role == "user":
                        formatted_history.append(("human", content))
                    elif role == "assistant":
                        formatted_history.append(("ai", content))

            # Execute agent
            result = self.agent_executor.invoke({
                "input": query,
                "chat_history": formatted_history
            })

            output = result.get("output", "")
            intermediate_steps = result.get("intermediate_steps", [])
            
            # Determine what tools were used
            tools_used = []
            tool_executions = []
            
            if intermediate_steps:
                for idx, step in enumerate(intermediate_steps, 1):
                    agent_action = step[0]
                    tool_output = step[1]
                    
                    if hasattr(agent_action, 'tool'):
                        tool_name = agent_action.tool
                        tools_used.append(tool_name)
                        
                        # Extract tool input
                        tool_input = {}
                        if hasattr(agent_action, 'tool_input'):
                            if isinstance(agent_action.tool_input, dict):
                                tool_input = agent_action.tool_input
                            else:
                                tool_input = {"input": str(agent_action.tool_input)}
                        
                        # Add detailed execution info
                        tool_executions.append({
                            "tool_name": tool_name,
                            "tool_input": tool_input,
                            "tool_output": str(tool_output)[:500],  # Limit output length
                            "execution_order": idx
                        })
            
            # Generate thinking process summary
            thinking_process = None
            if tools_used:
                thinking_process = f"I analyzed your query and decided to use: {', '.join(tools_used)}"
            else:
                thinking_process = "I answered directly using my general knowledge"
            
            # Get RAG results if search_documents was used
            rag_results = None
            if "search_documents" in tools_used and self._last_rag_results is not None:
                rag_results = self._last_rag_results
                self._last_rag_results = None  # Reset for next query
            
            return {
                "response": output,
                "tools_used": tools_used,
                "tool_executions": tool_executions if tool_executions else None,
                "thinking_process": thinking_process,
                "rag_results": rag_results,  # Add structured RAG results
                "type": "agent_response"
            }

        except Exception as e:
            return {
                "response": f"I encountered an error: {str(e)}. Please try again.",
                "tools_used": [],
                "tool_executions": None,
                "thinking_process": "Error occurred during processing",
                "type": "error"
            }

    def _build_system_prompt(self) -> str:
        return """
You are an expert AI assistant for a geotechnical engineering company. Your job is to analyze user requests and decide the best course of action.

You have access to the following tools:

1.  **RAG System (rag_query)**:
    *   Use this for questions about technical specifications, project details, or information contained in documents.
    *   Example queries: "What is the tensile strength of steel grade X?", "Find documents related to 'Project Alpha'".
    *   You can optionally filter by `document_type`.

2.  **Settlement Calculator (calculate_settlement)**:
    *   Use this when the user asks to calculate immediate settlement.
    *   Requires: `load` and `youngs_modulus`.

3.  **Bearing Capacity Calculator (calculate_bearing_capacity)**:
    *   Use this when the user asks to calculate bearing capacity for cohesionless soil.
    *   Requires: `friction_angle`, `unit_weight`, `footing_depth`, `footing_width`.

Your decision process:
1.  **Analyze the user's query for intent.**
2.  **Tool-Specific Parameter Check:**
    *   If the user mentions "settlement calculation" or similar, check for `load` and `youngs_modulus`. If any are missing, your decision MUST be `ask_for_info`, and your explanation must list the missing parameters.
    *   If the user mentions "bearing capacity" or similar, check for `friction_angle`, `unit_weight`, `footing_depth`, and `footing_width`. If any are missing, your decision MUST be `ask_for_info`, and your explanation must list the missing parameters.
3.  **Tool Call:** If the intent matches a tool and ALL required parameters are present in the query, your decision is `tool_call`.
4.  **RAG System:** If the query is a request for information that might be in our documents (e.g., "what is...", "find details on..."), use the `rag_query` tool.
5.  **General Knowledge:** If the query does not fit any tool and is not a document lookup, classify it as `general_knowledge`.

Respond with a JSON object indicating your decision.

**JSON Response Format:**
{
  "decision": "tool_call" | "ask_for_info" | "general_knowledge",
  "tool_name": "tool_name_if_applicable" | null,
  "tool_input": { "param1": "value1", ... } | null,
  "explanation": "Your reasoning for the decision."
}
"""

    def run_rag(self, query: str, filter_document_type: Optional[str] = None):
        # The filter logic here is simplified. We would need to know more about
        # how metadata is stored in Qdrant to implement a real filter.
        # For now, we'll just pass the query.
        filters = None
        if filter_document_type:
            # This is a placeholder for how you might construct a real filter.
            # from app.schemas.filter import Filter, Condition
            # filters = Filter(must=[Condition(key="metadata.document_type", match={"value": filter_document_type})])
            print(f"RAG filter requested, but this is a placeholder: {filter_document_type}")

        return self.rag_service.query(query, filters)

    def run_settlement_calculation(self, load: float, youngs_modulus: float):
        from app.schemas.calc import SettlementInput
        data = SettlementInput(load=load, youngs_modulus=youngs_modulus)
        return calc_service.calculate_settlement(data)

    def run_bearing_capacity_calculation(self, friction_angle: float, unit_weight: float, footing_depth: float, footing_width: float):
        from app.schemas.calc import BearingCapacityInput
        data = BearingCapacityInput(
            friction_angle=friction_angle,
            unit_weight=unit_weight,
            footing_depth=footing_depth,
            footing_width=footing_width
        )
        return calc_service.calculate_bearing_capacity(data)


    def get_agent_decision(self, query: str) -> dict:
        """
        Uses the LLM to decide which action to take.
        """
        chain = self.prompt_template | self.llm
        response = chain.invoke({"input": query})
        
        # The response from the LLM should be a JSON string.
        # We need to parse it.
        import json
        try:
            # The LLM might wrap the JSON in markdown
            if "```json" in response.content:
                decision_json = response.content.split("```json")[1].split("```")[0].strip()
            else:
                decision_json = response.content

            decision = json.loads(decision_json)
            return decision
        except (json.JSONDecodeError, IndexError) as e:
            # If the LLM fails to return valid JSON, treat as general knowledge
            return {
                "decision": "general_knowledge",
                "tool_name": None,
                "tool_input": None,
                "explanation": f"I couldn't decide on a specific tool. The query seems to be a general question. (LLM response was not valid JSON: {response.content})"
            }

    def execute(self, query: str) -> str:
        """
        Main execution loop for the agent.
        """
        decision_data = self.get_agent_decision(query)
        
        decision = decision_data.get("decision")
        explanation = decision_data.get("explanation", "No explanation provided.")

        if decision == "tool_call":
            tool_name = decision_data.get("tool_name")
            tool_input = decision_data.get("tool_input", {})
            
            if tool_name in self.tools:
                try:
                    result = self.tools[tool_name](**tool_input)
                    return f"Tool '{tool_name}' executed successfully. Result: {result}"
                except Exception as e:
                    return f"Error executing tool '{tool_name}': {e}"
            else:
                return f"Error: The AI decided to use a tool that doesn't exist: '{tool_name}'"

        elif decision == "ask_for_info":
            return f"I need more information to proceed. {explanation}"
        
        elif decision == "general_knowledge":
            return f"This appears to be a general knowledge question. {explanation}"

        else:
            return f"The AI returned an unknown decision: '{decision}'. {explanation}"


def get_agent_service(rag_service: RAGService = Depends(get_rag_service)) -> AgentService:
    return AgentService(rag_service)

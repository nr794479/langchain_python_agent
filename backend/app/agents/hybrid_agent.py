"""
Hybrid Agent with LangChain-based tool selection.
Uses Groq LLM for decision making and structured output parsing.
"""
import json
import logging
from typing import Dict, Any, Optional, List
from pydantic import BaseModel, Field
from enum import Enum
from groq import Groq
from app.config import get_settings
from app.agents.tools import RAGTool, SerpApiWebSearchTool, WeatherTool, SignatureTool, ThemeTool

settings = get_settings()

# Configure detailed logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


class ToolName(str, Enum):
    """Allowed tools"""
    RAG = "RAG"
    WEB_SEARCH = "web_search"
    WEATHER = "weather"
    SIGNATURE = "signature"
    THEME = "theme"
    NONE = "none"


class ActionType(str, Enum):
    """Action types"""
    CALL_TOOL = "call_tool"
    FINAL_ANSWER = "final_answer"


class ToolAction(BaseModel):
    """Schema for tool action"""
    action: ActionType
    tool: Optional[ToolName] = None
    args: Optional[Dict[str, Any]] = Field(default_factory=dict)
    reasoning: Optional[str] = None


class FinalAnswer(BaseModel):
    """Schema for final answer"""
    action: ActionType
    answer: str
    tool_used: Optional[str] = None
    sources: Optional[List[Dict]] = Field(default_factory=list)


class HybridAgent:
    """
    Hybrid agent that decides which tool to use based on user query.
    
    Tools available:
    - RAG: Search uploaded documents
    - web_search: Search the web via SerpAPI
    - weather: Get weather information
    - none: Direct LLM answer without tools
    """
    
    DECISION_PROMPT = """You are a helpful AI assistant with access to multiple tools. Analyze the user's query and decide which tool to use.

Available Tools:
1. RAG - Use for questions about uploaded documents, contracts, proposals, or any content in the document database
2. web_search - Use for current web information, news, recent events not in documents
3. weather - Use for weather forecasts and current weather information
4. signature - Use when user wants to sign a document or add their signature (e.g., "sign this document as John Doe")
5. theme - Use when user wants to change the UI theme, appearance, or enable dark/light mode
6. none - Use for general questions that don't require external data

CRITICAL RULES:
- You MUST respond with valid JSON only
- Choose the most appropriate tool based on the query intent
- If asking about documents/contracts/uploaded files → use RAG
- If asking about current web info/news → use web_search
- If asking about weather → use weather
- For general questions/explanations → use none

Few-Shot Examples:

Query: "Find the contract for ACME signed last June and summarize signatures."
Response: {{"action": "call_tool", "tool": "RAG", "args": {{"query": "contract ACME signed June signatures"}}, "reasoning": "User asking about a contract in documents"}}

Query: "What is the latest news on the Fed interest rate today?"
Response: {{"action": "call_tool", "tool": "web_search", "args": {{"query": "Fed interest rate today"}}, "reasoning": "User asking for current news"}}

Query: "Will it rain in New Delhi tomorrow?"
Response: {{"action": "call_tool", "tool": "weather", "args": {{"location": "New Delhi"}}, "reasoning": "User asking about weather"}}

Query: "Explain what RAG means in simple terms."
Response: {{"action": "final_answer", "answer": "RAG stands for Retrieval-Augmented Generation. It's a technique that combines information retrieval with text generation. First, relevant documents are retrieved from a database, then that information is used to generate accurate, grounded answers.", "tool_used": "none"}}

Query: "Summarize the proposal document uploaded yesterday"
Response: {{"action": "call_tool", "tool": "RAG", "args": {{"query": "summarize proposal document"}}, "reasoning": "User asking about uploaded document"}}

Query: "What's the weather like in Paris right now?"
Response: {{"action": "call_tool", "tool": "weather", "args": {{"location": "Paris"}}, "reasoning": "User asking for current weather"}}

Query: "Sign this document as John Smith"
Response: {{"action": "call_tool", "tool": "signature", "args": {{"name": "John Smith"}}, "reasoning": "User wants to add their signature"}}

Query: "I want to sign the contract as Sarah Johnson"
Response: {{"action": "call_tool", "tool": "signature", "args": {{"name": "Sarah Johnson", "document_name": "contract"}}, "reasoning": "User requesting to sign a specific document"}}

Query: "Switch to dark mode"
Response: {{"action": "call_tool", "tool": "theme", "args": {{"theme": "dark"}}, "reasoning": "User wants to change UI theme to dark mode"}}

Query: "Enable light theme please"
Response: {{"action": "call_tool", "tool": "theme", "args": {{"theme": "light"}}, "reasoning": "User requesting light theme"}}

Now analyze this query and respond with JSON only:

Query: {query}
Response:"""

    def __init__(self):
        self.groq_client = Groq(api_key=settings.groq_api_key)
        self.model = settings.groq_model
        
        # Initialize tools
        self.tools = {
            ToolName.RAG: RAGTool(),
            ToolName.WEB_SEARCH: SerpApiWebSearchTool(),
            ToolName.WEATHER: WeatherTool(),
            ToolName.SIGNATURE: SignatureTool(),
            ToolName.THEME: ThemeTool()
        }
        
        logger.info("HybridAgent initialized with tools: RAG, web_search, weather, signature, theme")
    
    async def decide_action(self, query: str) -> Dict[str, Any]:
        """
        Use LLM to decide which tool to use for the query.
        
        Args:
            query: User query
            
        Returns:
            Parsed action dictionary
        """
        try:
            # Format decision prompt
            prompt = self.DECISION_PROMPT.format(query=query)
            
            logger.info("=" * 80)
            logger.info(f"🔍 AGENT DECISION PHASE")
            logger.info(f"📝 User Query: {query}")
            logger.info("=" * 80)
            
            # Call Groq for decision
            response = self.groq_client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a tool selection assistant. Respond only with valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,  # Low temperature for consistent decisions
                max_tokens=500,
                top_p=1
            )
            
            decision_text = response.choices[0].message.content.strip()
            logger.info(f"🤖 LLM Raw Response:\n{decision_text}")
            logger.info("-" * 80)
            
            # Parse JSON response
            try:
                decision = json.loads(decision_text)
            except json.JSONDecodeError:
                # Try to extract JSON from markdown code blocks
                if "```json" in decision_text:
                    json_str = decision_text.split("```json")[1].split("```")[0].strip()
                    decision = json.loads(json_str)
                elif "```" in decision_text:
                    json_str = decision_text.split("```")[1].split("```")[0].strip()
                    decision = json.loads(json_str)
                else:
                    raise ValueError("Could not parse JSON from LLM response")
            
            # Validate decision structure
            action_type = decision.get("action")
            if action_type not in ["call_tool", "final_answer"]:
                raise ValueError(f"Invalid action type: {action_type}")
            
            # Log parsed decision
            logger.info(f"✅ Parsed Decision:")
            logger.info(f"   Action: {decision.get('action')}")
            logger.info(f"   Tool: {decision.get('tool', 'none')}")
            logger.info(f"   Args: {decision.get('args', {})}")
            logger.info(f"   Reasoning: {decision.get('reasoning', 'N/A')}")
            logger.info("=" * 80)
            
            return decision
            
        except Exception as e:
            logger.error(f"Error in decision making: {str(e)}", exc_info=True)
            # Fallback to safe default
            return {
                "action": "final_answer",
                "answer": "I apologize, but I'm having trouble understanding your request. Could you please rephrase?",
                "tool_used": "none",
                "error": str(e)
            }
    
    async def execute_tool(self, tool_name: str, args: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute a tool with validation.
        
        Args:
            tool_name: Name of tool to execute
            args: Arguments for the tool
            
        Returns:
            Tool execution result
        """
        try:
            logger.info("=" * 80)
            logger.info(f"🛠️  TOOL EXECUTION PHASE")
            logger.info(f"🔧 Tool Selected: {tool_name}")
            logger.info(f"📋 Arguments: {json.dumps(args, indent=2)}")
            logger.info("-" * 80)
            
            # Validate tool name
            if tool_name not in [t.value for t in ToolName if t != ToolName.NONE]:
                logger.error(f"❌ Unknown tool: {tool_name}")
                return {
                    "error": f"Unknown tool: {tool_name}",
                    "tool": tool_name
                }
            
            tool_enum = ToolName(tool_name)
            tool = self.tools.get(tool_enum)
            
            if not tool:
                logger.error(f"❌ Tool not available: {tool_name}")
                return {
                    "error": f"Tool not available: {tool_name}",
                    "tool": tool_name
                }
            
            # Execute tool
            logger.info(f"⚙️  Executing {tool_name}...")
            result = await tool.run(**args)
            
            # Log result summary
            if "error" in result:
                logger.error(f"❌ Tool execution failed: {result.get('error')}")
            else:
                logger.info(f"✅ Tool {tool_name} completed successfully")
                logger.info(f"📤 Result keys: {list(result.keys())}")
                if tool_name == "weather" and "temperature_c" in result:
                    logger.info(f"🌡️  Temperature: {result['temperature_c']}°C, Conditions: {result.get('conditions', 'N/A')}")
                elif tool_name == "web_search" and "results" in result:
                    logger.info(f"🔍 Found {len(result['results'])} web results")
                elif tool_name == "RAG" and "answer" in result:
                    logger.info(f"📄 RAG answer length: {len(result['answer'])} chars, Sources: {len(result.get('sources', []))}")
            logger.info("=" * 80)
            
            return result
            
        except Exception as e:
            logger.error(f"Error executing tool {tool_name}: {str(e)}", exc_info=True)
            return {
                "error": f"Tool execution error: {str(e)}",
                "tool": tool_name
            }
    
    async def generate_final_answer(
        self, 
        query: str, 
        tool_response: Optional[Dict[str, Any]] = None,
        tool_name: Optional[str] = None
    ) -> str:
        """
        Generate final answer using LLM, optionally with tool response context.
        
        Args:
            query: User query
            tool_response: Response from tool execution
            tool_name: Name of tool that was used
            
        Returns:
            Final answer string
        """
        try:
            if tool_response and not tool_response.get("error"):
                # Format tool response into context
                if tool_name == "RAG":
                    context = f"Retrieved from documents:\n{tool_response.get('answer', '')}"
                elif tool_name == "web_search":
                    results = tool_response.get("results", [])
                    context = "Web search results:\n"
                    for i, r in enumerate(results[:3], 1):
                        context += f"{i}. {r['title']}: {r['snippet']}\n"
                elif tool_name == "weather":
                    context = f"Weather data: {json.dumps(tool_response, indent=2)}"
                else:
                    context = f"Tool response: {json.dumps(tool_response, indent=2)}"
                
                prompt = f"""Based on the following information, provide a helpful answer to the user's question.

User Question: {query}

Information:
{context}

Provide a clear, concise answer:"""
                
            else:
                # Direct answer without tool
                prompt = query
            
            # Generate answer
            response = self.groq_client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a helpful assistant. Provide clear, accurate answers."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=1024
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            logger.error(f"Error generating final answer: {str(e)}", exc_info=True)
            return "I apologize, but I encountered an error while generating the answer."
    
    async def generate_final_answer_stream(
        self, 
        query: str, 
        tool_response: Optional[Dict[str, Any]] = None,
        tool_name: Optional[str] = None
    ):
        """
        Stream final answer using LLM, optionally with tool response context.
        
        Args:
            query: User query
            tool_response: Response from tool execution
            tool_name: Name of tool that was used
            
        Yields:
            Content chunks from streaming response
        """
        try:
            if tool_response and not tool_response.get("error"):
                # Format tool response into context
                if tool_name == "RAG":
                    context = f"Retrieved from documents:\n{tool_response.get('answer', '')}"
                elif tool_name == "web_search":
                    results = tool_response.get("results", [])
                    context = "Web search results:\n"
                    for i, r in enumerate(results[:3], 1):
                        context += f"{i}. {r['title']}: {r['snippet']}\n"
                elif tool_name == "weather":
                    context = f"Weather data: {json.dumps(tool_response, indent=2)}"
                else:
                    context = f"Tool response: {json.dumps(tool_response, indent=2)}"
                
                prompt = f"""Based on the following information, provide a helpful answer to the user's question.

User Question: {query}

Information:
{context}

Provide a clear, concise answer:"""
                
            else:
                # Direct answer without tool
                prompt = query
            
            # Stream response from Groq
            # Note: Groq's stream is synchronous, so we use regular for loop
            # and yield control to event loop periodically
            import asyncio
            
            stream = self.groq_client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a helpful assistant. Provide clear, accurate answers."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=1024,
                stream=True
            )
            
            chunk_count = 0
            for chunk in stream:
                if chunk.choices[0].delta.content is not None:
                    content = chunk.choices[0].delta.content
                    yield content
                    chunk_count += 1
                    # Yield control to event loop every few chunks to prevent blocking
                    if chunk_count % 5 == 0:
                        await asyncio.sleep(0)
            
        except Exception as e:
            logger.error(f"Error generating final answer stream: {str(e)}", exc_info=True)
            yield "I apologize, but I encountered an error while generating the answer."
    
    async def run(self, query: str, user_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Main agent execution loop.
        
        Args:
            query: User query
            user_id: Optional user ID for authorization
            
        Returns:
            {
                "status": "ok" | "error",
                "tool_selected": str | None,
                "tool_response": dict,
                "final_answer": str,
                "sources": list,
                "logs": dict
            }
        """
        logs = {
            "query": query,
            "user_id": user_id,
            "decision_prompt": self.DECISION_PROMPT[:200] + "...",
            "parsed_action": None,
            "tool_execution": None
        }
        
        try:
            # Step 1: Decide action
            decision = await self.decide_action(query)
            logs["parsed_action"] = decision
            
            action_type = decision.get("action")
            
            # Step 2: Execute based on decision
            if action_type == "final_answer":
                # Direct answer without tool
                final_answer = decision.get("answer", "")
                if not final_answer:
                    final_answer = await self.generate_final_answer(query)
                
                return {
                    "status": "ok",
                    "tool_selected": None,
                    "tool_response": {},
                    "final_answer": final_answer,
                    "sources": [],
                    "logs": logs
                }
            
            elif action_type == "call_tool":
                tool_name = decision.get("tool")
                tool_args = decision.get("args", {})
                
                # Execute tool
                tool_response = await self.execute_tool(tool_name, tool_args)
                logs["tool_execution"] = {
                    "tool": tool_name,
                    "args": tool_args,
                    "success": "error" not in tool_response
                }
                
                # Generate final answer from tool response
                if tool_name == "RAG" and "answer" in tool_response:
                    # RAG already provides a complete answer
                    final_answer = tool_response["answer"]
                    sources = tool_response.get("sources", [])
                else:
                    # Generate answer from tool response
                    final_answer = await self.generate_final_answer(
                        query, 
                        tool_response, 
                        tool_name
                    )
                    sources = tool_response.get("sources", [])
                
                return {
                    "status": "ok",
                    "tool_selected": tool_name,
                    "tool_response": tool_response,
                    "final_answer": final_answer,
                    "sources": sources,
                    "logs": logs
                }
            
            else:
                raise ValueError(f"Unknown action type: {action_type}")
        
        except Exception as e:
            logger.error(f"Agent execution error: {str(e)}", exc_info=True)
            logs["error"] = str(e)
            
            return {
                "status": "error",
                "tool_selected": None,
                "tool_response": {"error": str(e)},
                "final_answer": "I apologize, but I encountered an error processing your request. Please try again or rephrase your question.",
                "sources": [],
                "logs": logs
            }
    
    async def run_stream(self, query: str, user_id: Optional[str] = None):
        """
        Main agent execution loop with streaming support.
        
        Args:
            query: User query
            user_id: Optional user ID for authorization
            
        Yields:
            JSON strings with different event types:
            - metadata: Initial metadata with tool selection
            - content: Streaming content chunks
            - done: Final metadata with sources and logs
        """
        logs = {
            "query": query,
            "user_id": user_id,
            "decision_prompt": self.DECISION_PROMPT[:200] + "...",
            "parsed_action": None,
            "tool_execution": None
        }
        
        try:
            # Step 1: Decide action
            decision = await self.decide_action(query)
            logs["parsed_action"] = decision
            
            action_type = decision.get("action")
            
            # Send initial metadata
            metadata = {
                "type": "metadata",
                "tool_selected": decision.get("tool"),
                "action": action_type,
                "reasoning": decision.get("reasoning")
            }
            yield json.dumps(metadata)
            
            # Step 2: Execute based on decision
            if action_type == "final_answer":
                # Direct answer without tool - ALWAYS stream from Groq
                # Even if we have an answer in the decision, re-generate it streaming
                async for chunk in self.generate_final_answer_stream(query):
                    yield json.dumps({"type": "content", "content": chunk})
                
                # Send completion metadata
                yield json.dumps({
                    "type": "done",
                    "tool_selected": None,
                    "tool_response": {},
                    "sources": [],
                    "logs": logs
                })
            
            elif action_type == "call_tool":
                tool_name = decision.get("tool")
                tool_args = decision.get("args", {})
                
                # Execute tool
                tool_response = await self.execute_tool(tool_name, tool_args)
                logs["tool_execution"] = {
                    "tool": tool_name,
                    "args": tool_args,
                    "success": "error" not in tool_response
                }
                
                # Send tool response metadata
                yield json.dumps({
                    "type": "tool_response",
                    "tool": tool_name,
                    "response": tool_response
                })
                
                # Generate and stream final answer from tool response
                sources = tool_response.get("sources", [])
                
                # Stream the final answer from Groq
                async for chunk in self.generate_final_answer_stream(query, tool_response, tool_name):
                    yield json.dumps({"type": "content", "content": chunk})
                
                # Send completion metadata
                yield json.dumps({
                    "type": "done",
                    "tool_selected": tool_name,
                    "tool_response": tool_response,
                    "sources": sources,
                    "logs": logs
                })
            
            else:
                raise ValueError(f"Unknown action type: {action_type}")
        
        except Exception as e:
            logger.error(f"Agent execution error: {str(e)}", exc_info=True)
            logs["error"] = str(e)
            
            yield json.dumps({
                "type": "error",
                "error": str(e),
                "message": "I apologize, but I encountered an error processing your request. Please try again or rephrase your question."
            })

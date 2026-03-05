"""
Unit tests for the hybrid agent and its tools.
Tests tool wrappers, decision logic, and the FastAPI endpoint.
"""
import pytest
import json
from unittest.mock import Mock, patch, AsyncMock
from app.agents.tools import RAGTool, SerpApiWebSearchTool, WeatherTool
from app.agents.hybrid_agent import HybridAgent
from app.models.agent_models import AgentChatRequest


class TestRAGTool:
    """Test RAGTool wrapper"""
    
    @pytest.mark.asyncio
    async def test_rag_tool_success(self):
        """Test RAG tool returns formatted response"""
        tool = RAGTool()
        
        # Mock the RAGService.chat method
        with patch.object(tool.rag_service, 'chat', new_callable=AsyncMock) as mock_chat:
            mock_chat.return_value = {
                "response": "This is a summary of the ACME contract.",
                "sources": [
                    {
                        "text": "Contract signed on June 15, 2025",
                        "score": 0.92,
                        "filename": "acme_contract.pdf"
                    }
                ]
            }
            
            result = await tool.run(query="summarize ACME contract")
            
            assert result["tool"] == "RAG"
            assert "answer" in result
            assert result["answer"] == "This is a summary of the ACME contract."
            assert len(result["sources"]) == 1
            assert result["sources"][0]["filename"] == "acme_contract.pdf"
            assert "error" not in result
    
    @pytest.mark.asyncio
    async def test_rag_tool_error_handling(self):
        """Test RAG tool handles errors gracefully"""
        tool = RAGTool()
        
        with patch.object(tool.rag_service, 'chat', new_callable=AsyncMock) as mock_chat:
            mock_chat.side_effect = Exception("Database connection failed")
            
            result = await tool.run(query="test query")
            
            assert "error" in result
            assert result["tool"] == "RAG"
            assert len(result["sources"]) == 0


class TestSerpApiWebSearchTool:
    """Test SerpApiWebSearchTool wrapper"""
    
    @pytest.mark.asyncio
    async def test_web_search_success(self):
        """Test web search returns formatted results"""
        tool = SerpApiWebSearchTool()
        
        # Mock requests.get
        mock_response = Mock()
        mock_response.json.return_value = {
            "organic_results": [
                {
                    "title": "Fed Raises Interest Rates",
                    "snippet": "The Federal Reserve announced a rate increase...",
                    "link": "https://example.com/fed-news"
                },
                {
                    "title": "Interest Rate Analysis",
                    "snippet": "Experts analyze the latest Fed decision...",
                    "link": "https://example.com/analysis"
                }
            ]
        }
        mock_response.raise_for_status = Mock()
        
        with patch('requests.get', return_value=mock_response):
            result = await tool.run(query="Fed interest rate today")
            
            assert result["tool"] == "web_search"
            assert result["query"] == "Fed interest rate today"
            assert len(result["results"]) == 2
            assert result["results"][0]["title"] == "Fed Raises Interest Rates"
            assert "error" not in result
    
    @pytest.mark.asyncio
    async def test_web_search_no_api_key(self):
        """Test web search handles missing API key"""
        with patch('app.agents.tools.settings') as mock_settings:
            mock_settings.serp_api_key = ""
            tool = SerpApiWebSearchTool()
            
            result = await tool.run(query="test")
            
            assert "error" in result
            assert "not configured" in result["error"]
    
    @pytest.mark.asyncio
    async def test_web_search_network_error(self):
        """Test web search handles network errors"""
        tool = SerpApiWebSearchTool()
        tool.api_key = "test_key"
        
        with patch('requests.get', side_effect=Exception("Network error")):
            result = await tool.run(query="test")
            
            assert "error" in result
            assert result["tool"] == "web_search"


class TestWeatherTool:
    """Test WeatherTool wrapper"""
    
    @pytest.mark.asyncio
    async def test_weather_success(self):
        """Test weather tool returns formatted data"""
        tool = WeatherTool()
        
        # Mock geocoding response
        mock_geo_response = Mock()
        mock_geo_response.json.return_value = {
            "results": [
                {
                    "name": "New Delhi",
                    "country": "India",
                    "latitude": 28.6139,
                    "longitude": 77.2090
                }
            ]
        }
        mock_geo_response.raise_for_status = Mock()
        
        # Mock weather response
        mock_weather_response = Mock()
        mock_weather_response.json.return_value = {
            "current_weather": {
                "temperature": 25.5,
                "windspeed": 12.3,
                "weathercode": 2,
                "time": "2026-02-10T15:00"
            }
        }
        mock_weather_response.raise_for_status = Mock()
        
        with patch('requests.get', side_effect=[mock_geo_response, mock_weather_response]):
            result = await tool.run(location="New Delhi, IN")
            
            assert result["tool"] == "weather"
            assert "New Delhi" in result["location"]
            assert result["temperature_c"] == 25.5
            assert result["conditions"] == "Partly cloudy"
            assert "error" not in result
    
    @pytest.mark.asyncio
    async def test_weather_location_not_found(self):
        """Test weather tool handles unknown locations"""
        tool = WeatherTool()
        
        mock_response = Mock()
        mock_response.json.return_value = {"results": []}
        mock_response.raise_for_status = Mock()
        
        with patch('requests.get', return_value=mock_response):
            result = await tool.run(location="InvalidCity123")
            
            assert "error" in result
            assert "not found" in result["error"]


class TestHybridAgent:
    """Test HybridAgent decision and execution logic"""
    
    @pytest.mark.asyncio
    async def test_agent_rag_decision(self):
        """Test agent selects RAG tool for document queries"""
        agent = HybridAgent()
        
        # Mock LLM decision
        mock_decision = {
            "action": "call_tool",
            "tool": "RAG",
            "args": {"query": "contract ACME signed June signatures"},
            "reasoning": "User asking about a contract in documents"
        }
        
        with patch.object(agent, 'decide_action', return_value=mock_decision):
            with patch.object(agent, 'execute_tool', new_callable=AsyncMock) as mock_execute:
                mock_execute.return_value = {
                    "answer": "The ACME contract was signed on June 15, 2025.",
                    "sources": [],
                    "tool": "RAG"
                }
                
                result = await agent.run(
                    query="Find the contract for ACME signed last June and summarize signatures.",
                    user_id="test_user"
                )
                
                assert result["status"] == "ok"
                assert result["tool_selected"] == "RAG"
                assert "ACME" in result["final_answer"]
    
    @pytest.mark.asyncio
    async def test_agent_web_search_decision(self):
        """Test agent selects web_search for current events"""
        agent = HybridAgent()
        
        mock_decision = {
            "action": "call_tool",
            "tool": "web_search",
            "args": {"query": "Fed interest rate today"},
            "reasoning": "User asking for current news"
        }
        
        with patch.object(agent, 'decide_action', return_value=mock_decision):
            with patch.object(agent, 'execute_tool', new_callable=AsyncMock) as mock_execute:
                mock_execute.return_value = {
                    "results": [
                        {"title": "Fed News", "snippet": "Rate increase...", "url": "https://example.com"}
                    ],
                    "query": "Fed interest rate today",
                    "tool": "web_search"
                }
                
                with patch.object(agent, 'generate_final_answer', new_callable=AsyncMock) as mock_final:
                    mock_final.return_value = "The Federal Reserve recently announced an interest rate increase."
                    
                    result = await agent.run(
                        query="What is the latest news on the Fed interest rate today?",
                        user_id="test_user"
                    )
                    
                    assert result["status"] == "ok"
                    assert result["tool_selected"] == "web_search"
    
    @pytest.mark.asyncio
    async def test_agent_weather_decision(self):
        """Test agent selects weather tool for weather queries"""
        agent = HybridAgent()
        
        mock_decision = {
            "action": "call_tool",
            "tool": "weather",
            "args": {"location": "New Delhi, IN"},
            "reasoning": "User asking about weather"
        }
        
        with patch.object(agent, 'decide_action', return_value=mock_decision):
            with patch.object(agent, 'execute_tool', new_callable=AsyncMock) as mock_execute:
                mock_execute.return_value = {
                    "location": "New Delhi, India",
                    "temperature_c": 25.5,
                    "conditions": "Partly cloudy",
                    "tool": "weather"
                }
                
                with patch.object(agent, 'generate_final_answer', new_callable=AsyncMock) as mock_final:
                    mock_final.return_value = "In New Delhi, India, it's currently 25.5°C with partly cloudy conditions."
                    
                    result = await agent.run(
                        query="Will it rain in New Delhi tomorrow?",
                        user_id="test_user"
                    )
                    
                    assert result["status"] == "ok"
                    assert result["tool_selected"] == "weather"
    
    @pytest.mark.asyncio
    async def test_agent_direct_answer(self):
        """Test agent provides direct answer without tools"""
        agent = HybridAgent()
        
        mock_decision = {
            "action": "final_answer",
            "answer": "RAG stands for Retrieval-Augmented Generation. It combines document retrieval with text generation.",
            "tool_used": "none"
        }
        
        with patch.object(agent, 'decide_action', return_value=mock_decision):
            result = await agent.run(
                query="Explain what RAG means in simple terms.",
                user_id="test_user"
            )
            
            assert result["status"] == "ok"
            assert result["tool_selected"] is None
            assert "Retrieval-Augmented Generation" in result["final_answer"]
    
    @pytest.mark.asyncio
    async def test_agent_error_handling(self):
        """Test agent handles errors gracefully"""
        agent = HybridAgent()
        
        with patch.object(agent, 'decide_action', side_effect=Exception("LLM error")):
            result = await agent.run(query="test", user_id="test_user")
            
            assert result["status"] == "error"
            assert "error" in result["logs"]
    
    @pytest.mark.asyncio
    async def test_agent_validates_tool_names(self):
        """Test agent validates tool names"""
        agent = HybridAgent()
        
        result = await agent.execute_tool("invalid_tool", {})
        
        assert "error" in result
        assert "Unknown tool" in result["error"]


class TestAgentEndpoint:
    """Test FastAPI agent endpoint"""
    
    @pytest.mark.asyncio
    async def test_agent_chat_endpoint(self):
        """Test /agent/chat endpoint with valid request"""
        from fastapi.testclient import TestClient
        from app.main import app
        
        client = TestClient(app)
        
        with patch('app.api.routes.hybrid_agent') as mock_agent:
            mock_agent.run = AsyncMock(return_value={
                "status": "ok",
                "tool_selected": "RAG",
                "tool_response": {"answer": "Test answer"},
                "final_answer": "Test answer",
                "sources": [],
                "logs": {}
            })
            
            response = client.post(
                "/agent/chat",
                json={
                    "user_id": "test_user",
                    "query": "What is in the document?"
                }
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "ok"
            assert "final_answer" in data
    
    @pytest.mark.asyncio
    async def test_agent_chat_endpoint_validation(self):
        """Test endpoint validates required fields"""
        from fastapi.testclient import TestClient
        from app.main import app
        
        client = TestClient(app)
        
        # Missing query field
        response = client.post(
            "/agent/chat",
            json={"user_id": "test_user"}
        )
        
        assert response.status_code == 422  # Validation error


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

import { useState } from 'react';
import axios from 'axios';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

/**
 * AgentChat Component - Chat interface with tool usage visualization
 * Shows which tool (RAG, web_search, weather) was used for each query
 */
export default function AgentChat() {
  const [query, setQuery] = useState('');
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [userId] = useState('user_' + Math.random().toString(36).substr(2, 9));

  const getToolIcon = (tool) => {
    switch (tool) {
      case 'RAG':
        return '📚';
      case 'web_search':
        return '🌐';
      case 'weather':
        return '🌤️';
      default:
        return '💬';
    }
  };

  const getToolLabel = (tool) => {
    switch (tool) {
      case 'RAG':
        return 'Document Search';
      case 'web_search':
        return 'Web Search';
      case 'weather':
        return 'Weather Lookup';
      default:
        return 'Direct Answer';
    }
  };

  const getToolColor = (tool) => {
    switch (tool) {
      case 'RAG':
        return 'bg-blue-100 text-blue-800 border-blue-300';
      case 'web_search':
        return 'bg-green-100 text-green-800 border-green-300';
      case 'weather':
        return 'bg-purple-100 text-purple-800 border-purple-300';
      default:
        return 'bg-gray-100 text-gray-800 border-gray-300';
    }
  };

  const sendMessage = async (e) => {
    e.preventDefault();
    if (!query.trim()) return;

    const userMessage = { role: 'user', content: query };
    setMessages((prev) => [...prev, userMessage]);
    setQuery('');
    setLoading(true);

    try {
      const response = await axios.post(`${API_URL}/api/agent/chat`, {
        user_id: userId,
        query: query,
      });

      const agentMessage = {
        role: 'assistant',
        content: response.data.final_answer,
        tool_selected: response.data.tool_selected,
        tool_response: response.data.tool_response,
        sources: response.data.sources,
        logs: response.data.logs,
      };

      setMessages((prev) => [...prev, agentMessage]);
      
      // Log to console for debugging
      console.log('🤖 Agent Response:', response.data);
      console.log('🔧 Tool Used:', response.data.tool_selected);
      console.log('📊 Decision Details:', response.data.logs?.parsed_action);
      
    } catch (error) {
      console.error('Error:', error);
      const errorMessage = {
        role: 'assistant',
        content: 'Sorry, I encountered an error. Please try again.',
        error: true,
      };
      setMessages((prev) => [...prev, errorMessage]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex flex-col h-screen bg-gray-50">
      {/* Header */}
      <div className="bg-white border-b border-gray-200 p-4 shadow-sm">
        <h1 className="text-2xl font-bold text-gray-800">🤖 Hybrid Agent Chat</h1>
        <p className="text-sm text-gray-600 mt-1">
          Ask about documents, web search, weather, or general questions
        </p>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.length === 0 && (
          <div className="text-center text-gray-500 mt-8">
            <p className="text-lg mb-4">👋 Try asking:</p>
            <div className="space-y-2 text-sm">
              <p>📚 "Find the ACME contract and summarize it"</p>
              <p>🌐 "What's the latest news on AI?"</p>
              <p>🌤️ "What's the weather in New York?"</p>
              <p>💬 "Explain what RAG means"</p>
            </div>
          </div>
        )}

        {messages.map((msg, idx) => (
          <div
            key={idx}
            className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
          >
            <div
              className={`max-w-2xl rounded-lg p-4 ${
                msg.role === 'user'
                  ? 'bg-blue-600 text-white'
                  : msg.error
                  ? 'bg-red-100 text-red-800 border border-red-300'
                  : 'bg-white border border-gray-200 shadow-sm'
              }`}
            >
              {/* User message */}
              {msg.role === 'user' && (
                <div className="flex items-start gap-2">
                  <span className="text-xl">👤</span>
                  <p className="flex-1">{msg.content}</p>
                </div>
              )}

              {/* Agent message */}
              {msg.role === 'assistant' && (
                <div className="space-y-3">
                  {/* Tool Badge */}
                  {msg.tool_selected && (
                    <div className="flex items-center gap-2 mb-2">
                      <span
                        className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold border ${getToolColor(
                          msg.tool_selected
                        )}`}
                      >
                        <span className="text-base">{getToolIcon(msg.tool_selected)}</span>
                        {getToolLabel(msg.tool_selected)}
                      </span>
                    </div>
                  )}

                  {/* Answer */}
                  <div className="flex items-start gap-2">
                    <span className="text-xl">🤖</span>
                    <div className="flex-1">
                      <p className="text-gray-800 whitespace-pre-wrap">{msg.content}</p>

                      {/* Weather Details */}
                      {msg.tool_selected === 'weather' && msg.tool_response && !msg.tool_response.error && (
                        <div className="mt-3 p-3 bg-purple-50 rounded-lg border border-purple-200">
                          <p className="font-semibold text-purple-900 mb-2">
                            📍 {msg.tool_response.location}
                          </p>
                          <div className="grid grid-cols-2 gap-2 text-sm">
                            <div>
                              <span className="text-gray-600">Temperature:</span>
                              <span className="ml-2 font-semibold text-purple-900">
                                {msg.tool_response.temperature_c}°C
                              </span>
                            </div>
                            <div>
                              <span className="text-gray-600">Conditions:</span>
                              <span className="ml-2 font-semibold text-purple-900">
                                {msg.tool_response.conditions}
                              </span>
                            </div>
                            {msg.tool_response.wind_speed_kmh && (
                              <div>
                                <span className="text-gray-600">Wind:</span>
                                <span className="ml-2 font-semibold text-purple-900">
                                  {msg.tool_response.wind_speed_kmh} km/h
                                </span>
                              </div>
                            )}
                          </div>
                        </div>
                      )}

                      {/* Web Search Results */}
                      {msg.tool_selected === 'web_search' && msg.tool_response?.results && (
                        <div className="mt-3 space-y-2">
                          <p className="text-sm font-semibold text-gray-700">🔍 Sources:</p>
                          {msg.tool_response.results.slice(0, 3).map((result, i) => (
                            <a
                              key={i}
                              href={result.url}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="block p-2 bg-green-50 rounded border border-green-200 hover:bg-green-100 transition"
                            >
                              <p className="text-sm font-semibold text-green-900">{result.title}</p>
                              <p className="text-xs text-gray-600 mt-1">{result.snippet}</p>
                            </a>
                          ))}
                        </div>
                      )}

                      {/* RAG Sources */}
                      {msg.tool_selected === 'RAG' && msg.sources && msg.sources.length > 0 && (
                        <div className="mt-3 space-y-2">
                          <p className="text-sm font-semibold text-gray-700">📄 Sources:</p>
                          {msg.sources.map((source, i) => (
                            <div
                              key={i}
                              className="p-2 bg-blue-50 rounded border border-blue-200 text-sm"
                            >
                              <p className="font-semibold text-blue-900">{source.filename}</p>
                              <p className="text-xs text-gray-600 mt-1">
                                Score: {source.score?.toFixed(2)}
                              </p>
                            </div>
                          ))}
                        </div>
                      )}

                      {/* Debug Info (expandable) */}
                      {msg.logs && (
                        <details className="mt-3 text-xs">
                          <summary className="cursor-pointer text-gray-500 hover:text-gray-700">
                            🔍 Debug Info
                          </summary>
                          <pre className="mt-2 p-2 bg-gray-100 rounded overflow-x-auto text-gray-700">
                            {JSON.stringify(msg.logs.parsed_action, null, 2)}
                          </pre>
                        </details>
                      )}
                    </div>
                  </div>
                </div>
              )}
            </div>
          </div>
        ))}

        {loading && (
          <div className="flex justify-start">
            <div className="bg-white border border-gray-200 rounded-lg p-4 shadow-sm">
              <div className="flex items-center gap-2">
                <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-blue-600"></div>
                <span className="text-gray-600">Agent is thinking...</span>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Input */}
      <div className="bg-white border-t border-gray-200 p-4 shadow-lg">
        <form onSubmit={sendMessage} className="flex gap-2">
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Ask about documents, web, weather, or anything..."
            className="flex-1 px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
            disabled={loading}
          />
          <button
            type="submit"
            disabled={loading || !query.trim()}
            className="px-6 py-2 bg-blue-600 text-white rounded-lg font-semibold hover:bg-blue-700 disabled:bg-gray-300 disabled:cursor-not-allowed transition"
          >
            {loading ? 'Sending...' : 'Send'}
          </button>
        </form>
      </div>
    </div>
  );
}

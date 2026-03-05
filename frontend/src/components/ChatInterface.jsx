import React, { useState, useRef, useEffect } from 'react';
import ReactMarkdown from 'react-markdown';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { tomorrow } from 'react-syntax-highlighter/dist/esm/styles/prism';
import remarkGfm from 'remark-gfm';
import { Send, Loader2, FileText, User, Bot, ChevronDown, ChevronUp, Sparkles, Cloud, CloudSun, PenTool, Palette } from 'lucide-react';
import { sendMessageStream, sendAgentMessage, sendAgentMessageStream } from '../services/api';
import { executeClientSideTool } from '../utils/clientSideTools';

const ChatInterface = ({ currentDocument }) => {
  const [messages, setMessages] = useState([
    {
      id: 'welcome-msg',
      role: 'assistant',
      content: 'Hello! I\'m your AI assistant. I can search documents, check the weather, search the web, sign documents, or even change the theme! Try asking me anything!',
    },
  ]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [conversationId, setConversationId] = useState(null);
  const [expandedSources, setExpandedSources] = useState({});
  const [agentMode, setAgentMode] = useState(true); // true = hybrid agent, false = regular RAG
  const [expandedDebug, setExpandedDebug] = useState({});
  const [theme, setTheme] = useState(() => {
    // Load theme from localStorage or default to 'light'
    return localStorage.getItem('app-theme') || 'light';
  });
  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!input.trim() || isLoading) return;

    const userMessage = input.trim();
    setInput('');
    setIsLoading(true);

    // Generate unique IDs for this conversation pair
    const userMessageId = `user-${Date.now()}`;
    const assistantMessageId = `assistant-${Date.now()}`;

    // Add user message with unique ID
    setMessages((prev) => [...prev, { id: userMessageId, role: 'user', content: userMessage }]);

    try {
      if (agentMode) {
        // Use Hybrid Agent with Streaming
        // Add assistant message placeholder with unique ID
        setMessages((prev) => [...prev, { 
          id: assistantMessageId,
          role: 'assistant', 
          content: '', 
          isStreaming: true, 
          sources: [], 
          toolUsed: null, 
          toolResponse: null, 
          logs: null 
        }]);
        
        await sendAgentMessageStream(
          userMessage,
          'default_user',
          // onChunk - streaming content
          (chunk) => {
            console.log('[ChatInterface] Received chunk:', chunk);
            // Use regular state update - React will batch efficiently
            setMessages((prev) => {
              const updated = prev.map(msg => 
                msg.id === assistantMessageId 
                  ? { ...msg, content: msg.content + chunk }
                  : msg
              );
              console.log('[ChatInterface] Updated content length:', 
                updated.find(m => m.id === assistantMessageId)?.content.length);
              return updated;
            });
          },
          // onMetadata - initial tool selection
          (data) => {
            setMessages((prev) => {
              return prev.map(msg => 
                msg.id === assistantMessageId 
                  ? { ...msg, toolUsed: data.tool_selected }
                  : msg
              );
            });
          },
          // onToolResponse - tool execution results
          (data) => {
            setMessages((prev) => {
              return prev.map(msg => 
                msg.id === assistantMessageId 
                  ? { ...msg, toolResponse: data.response }
                  : msg
              );
            });
            
            // ===== CLIENT-SIDE TOOL EXECUTION =====
            // Check if this is a client-side tool that needs JavaScript execution
            if (data.response?.action === 'execute_client_tool') {
              const toolName = data.response.client_tool;
              console.log(`🔧 [ChatInterface] Executing client-side tool: ${toolName}`, data.response);
              
              // Execute the client-side JavaScript function
              const executionResult = executeClientSideTool(toolName, data.response);
              console.log(`✅ [ChatInterface] Client-side tool execution result:`, executionResult);
              
              // For theme tool, also update React state
              if (toolName === 'theme' && data.response.theme) {
                setTheme(data.response.theme);
              }
            }
            // ===== END CLIENT-SIDE TOOL EXECUTION =====
          },
          // onDone - final metadata
          (data) => {
            setMessages((prev) => {
              return prev.map(msg => 
                msg.id === assistantMessageId 
                  ? { ...msg, isStreaming: false, sources: data.sources || [], logs: data.logs }
                  : msg
              );
            });
          },
          // onError - error handling
          (data) => {
            console.error('Stream error:', data);
            setMessages((prev) => {
              return prev.map(msg => 
                msg.id === assistantMessageId 
                  ? { ...msg, content: data.message || 'An error occurred', isStreaming: false }
                  : msg
              );
            });
          }
        );
      } else {
        // Use Regular RAG (streaming)
        // Add assistant message placeholder with unique ID
        setMessages((prev) => [...prev, { 
          id: assistantMessageId,
          role: 'assistant', 
          content: '', 
          isStreaming: true, 
          sources: [] 
        }]);
        
        await sendMessageStream(
          userMessage,
          currentDocument?.document_id,
          conversationId,
          (chunk) => {
            console.log('[RAG Stream] Received chunk:', chunk);
            // Use regular state update - React will batch efficiently
            setMessages((prev) => {
              return prev.map(msg => 
                msg.id === assistantMessageId 
                  ? { ...msg, content: msg.content + chunk }
                  : msg
              );
            });
          }
        );

        // Mark streaming as complete
        setMessages((prev) => {
          return prev.map(msg => 
            msg.id === assistantMessageId 
              ? { ...msg, isStreaming: false }
              : msg
          );
        });
      }
    } catch (error) {
      console.error('Chat error:', error);
      setMessages((prev) => {
        return prev.map(msg => 
          msg.id === assistantMessageId 
            ? { 
                ...msg, 
                content: 'Sorry, I encountered an error. Please try again. Error: ' + (error.message || 'Unknown error'),
                isStreaming: false 
              }
            : msg
        );
      });
    } finally {
      setIsLoading(false);
    }
  };

  const toggleSources = (messageIndex) => {
    setExpandedSources((prev) => ({
      ...prev,
      [messageIndex]: !prev[messageIndex],
    }));
  };

  const toggleDebug = (messageIndex) => {
    setExpandedDebug((prev) => ({
      ...prev,
      [messageIndex]: !prev[messageIndex],
    }));
  };

  // Apply theme to document root
  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem('app-theme', theme);
  }, [theme]);

  const getToolIcon = (tool) => {
    switch (tool) {
      case 'RAG':
        return <FileText className="w-4 h-4" />;
      case 'web_search':
        return <Cloud className="w-4 h-4" />;
      case 'weather':
        return <CloudSun className="w-4 h-4" />;
      case 'signature':
        return <PenTool className="w-4 h-4" />;
      case 'theme':
        return <Palette className="w-4 h-4" />;
      default:
        return <Bot className="w-4 h-4" />;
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
      case 'signature':
        return 'Digital Signature';
      case 'theme':
        return 'Theme Changed';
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
      case 'signature':
        return 'bg-amber-100 text-amber-800 border-amber-300';
      case 'theme':
        return 'bg-pink-100 text-pink-800 border-pink-300';
      default:
        return 'bg-gray-100 text-gray-800 border-gray-300';
    }
  };

  const suggestedQuestions = agentMode
    ? [
        "What's the weather in New York?",
        "Latest news on SpaceX",
        "Switch to dark mode",
        "Sign this document as John Smith",
        "Find documents about contracts"
      ]
    : [
        "Summarize this document and highlight the key sections?",
        "What are the main sections and key takeaways?",
        "What is the purpose and conclusion of this PDF?"
      ];

  return (
    <div className="flex flex-col h-full bg-white rounded-lg shadow-sm border">
      {/* Header */}
      <div className="px-6 py-4 border-b bg-gradient-to-r from-primary-600 to-primary-700 text-white rounded-t-lg">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-lg font-semibold flex items-center gap-2">
              {agentMode ? <Sparkles className="w-5 h-5" /> : <Bot className="w-5 h-5" />}
              {agentMode ? 'Hybrid Agent' : 'RAG Assistant'}
            </h2>
            {currentDocument && (
              <p className="text-sm text-primary-100 mt-1 flex items-center gap-1">
                <FileText className="w-3 h-3" />
                {currentDocument.filename}
              </p>
            )}
          </div>
          
          {/* Mode Toggle */}
          <div className="flex items-center gap-2">
            <button
              onClick={() => setAgentMode(!agentMode)}
              className={`px-3 py-1.5 rounded-lg text-sm font-medium transition-colors ${
                agentMode
                  ? 'bg-white text-primary-700'
                  : 'bg-primary-500 text-white hover:bg-primary-400'
              }`}
            >
              {agentMode ? (
                <span className="flex items-center gap-1">
                  <Sparkles className="w-3 h-3" />
                  Agent Mode
                </span>
              ) : (
                <span className="flex items-center gap-1">
                  <Bot className="w-3 h-3" />
                  RAG Mode
                </span>
              )}
            </button>
          </div>
        </div>
        
        {agentMode && (
          <p className="text-xs text-primary-100 mt-2">
            🌐 Web Search • 🌤️ Weather • 📚 Documents • ✍️ Signature • 🎨 Theme • 💬 General
          </p>
        )}
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.length === 1 && !currentDocument && (
          <div className="space-y-3">
            <p className="text-gray-500 text-sm">Try asking:</p>
            {suggestedQuestions.map((question, idx) => (
              <button
                key={idx}
                onClick={() => setInput(question)}
                className="w-full text-left p-3 bg-gray-50 hover:bg-gray-100 rounded-lg text-sm text-gray-700 transition-colors border border-gray-200"
              >
                {question}
              </button>
            ))}
          </div>
        )}

        {messages.map((message) => (
          <div
            key={message.id}
            className={`flex gap-3 ${
              message.role === 'user' ? 'flex-row-reverse' : ''
            }`}
          >
            <div
              className={`w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 ${
                message.role === 'user'
                  ? 'bg-primary-500 text-white'
                  : 'bg-gray-200 text-gray-600'
              }`}
            >
              {message.role === 'user' ? (
                <User className="w-4 h-4" />
              ) : (
                <Bot className="w-4 h-4" />
              )}
            </div>
            
            <div className="max-w-[80%] flex flex-col gap-2">
              {/* Tool Badge - Show if agent mode and tool was used */}
              {message.role === 'assistant' && message.toolUsed && (
                <div className="flex items-center gap-2">
                  <span
                    className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold border ${getToolColor(
                      message.toolUsed
                    )}`}
                  >
                    {getToolIcon(message.toolUsed)}
                    {getToolLabel(message.toolUsed)}
                  </span>
                </div>
              )}
              
              <div
                className={`rounded-lg p-3 message-content ${
                  message.role === 'user'
                    ? 'bg-primary-500 text-white'
                    : 'bg-gray-100 text-gray-800'
                }`}
              >
                {message.role === 'assistant' ? (
                  <div className="prose prose-sm max-w-none">
                    <ReactMarkdown
                      remarkPlugins={[remarkGfm]}
                      components={{
                        code({ node, inline, className, children, ...props }) {
                          const match = /language-(\w+)/.exec(className || '');
                          return !inline && match ? (
                            <SyntaxHighlighter
                              style={tomorrow}
                              language={match[1]}
                              PreTag="div"
                              {...props}
                            >
                              {String(children).replace(/\n$/, '')}
                            </SyntaxHighlighter>
                          ) : (
                            <code className={className} {...props}>
                              {children}
                            </code>
                          );
                        },
                      }}
                    >
                      {message.content}
                    </ReactMarkdown>
                    {message.isStreaming && (
                      <span className="streaming-cursor bg-primary-500" />
                    )}
                  </div>
                ) : (
                  <p>{message.content}</p>
                )}
              </div>
              
              {/* Weather Tool Response Display */}
              {message.toolUsed === 'weather' && message.toolResponse && !message.toolResponse.error && (
                <div className="p-3 bg-purple-50 rounded-lg border border-purple-200">
                  <p className="font-semibold text-purple-900 mb-2 flex items-center gap-1">
                    <CloudSun className="w-4 h-4" />
                    {message.toolResponse.location}
                  </p>
                  <div className="grid grid-cols-2 gap-2 text-sm">
                    <div>
                      <span className="text-gray-600">Temperature:</span>
                      <span className="ml-2 font-semibold text-purple-900">
                        {message.toolResponse.temperature_c}°C
                      </span>
                    </div>
                    <div>
                      <span className="text-gray-600">Conditions:</span>
                      <span className="ml-2 font-semibold text-purple-900">
                        {message.toolResponse.conditions}
                      </span>
                    </div>
                    {message.toolResponse.wind_speed_kmh && (
                      <div>
                        <span className="text-gray-600">Wind:</span>
                        <span className="ml-2 font-semibold text-purple-900">
                          {message.toolResponse.wind_speed_kmh} km/h
                        </span>
                      </div>
                    )}
                  </div>
                </div>
              )}

              {/* Web Search Results Display */}
              {message.toolUsed === 'web_search' && message.toolResponse?.results && (
                <div className="space-y-2">
                  <p className="text-sm font-semibold text-gray-700 flex items-center gap-1">
                    <Cloud className="w-4 h-4" />
                    Web Sources:
                  </p>
                  {message.toolResponse.results.slice(0, 3).map((result, i) => (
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

              {/* Theme Change Display */}
              {message.toolUsed === 'theme' && message.toolResponse && !message.toolResponse.error && (
                <div className="mt-3 p-4 bg-gradient-to-br from-pink-50 to-rose-50 rounded-lg border-2 border-pink-300 shadow-md">
                  {/* Theme Change Header */}
                  <div className="flex items-center justify-between mb-3 pb-2 border-b-2 border-pink-300">
                    <div className="flex items-center gap-2">
                      <div className="w-10 h-10 rounded-full bg-pink-200 border-2 border-pink-400 flex items-center justify-center">
                        <Palette className="w-5 h-5 text-pink-700" />
                      </div>
                      <div>
                        <p className="text-xs font-semibold text-pink-900 uppercase tracking-wide">Theme Changed</p>
                        <p className="text-xs text-pink-700">UI Appearance Updated</p>
                      </div>
                    </div>
                    <div className="text-right">
                      <p className="text-xs text-pink-700">New Theme</p>
                      <p className="text-sm font-semibold text-pink-900 capitalize">{message.toolResponse.theme}</p>
                    </div>
                  </div>

                  {/* Theme Preview */}
                  <div className="bg-white rounded-lg p-4 border border-pink-200 shadow-inner">
                    <div className="mb-3">
                      <p className="text-lg font-bold text-gray-800 capitalize">
                        🎨 {message.toolResponse.theme} Mode Activated
                      </p>
                    </div>

                    {/* Theme Details */}
                    <div className="space-y-2 text-sm">
                      <div className="flex items-center gap-2">
                        <span className="text-gray-600">Theme:</span>
                        <span className="font-semibold text-gray-800 capitalize">{message.toolResponse.theme}</span>
                      </div>
                      {message.toolResponse.original_request && (
                        <div className="flex items-center gap-2">
                          <span className="text-gray-600">Request:</span>
                          <span className="text-gray-700 italic">{message.toolResponse.original_request}</span>
                        </div>
                      )}
                      <div className="flex items-center gap-2">
                        <span className="text-gray-600">Action:</span>
                        <span className="text-gray-700">UI theme updated successfully</span>
                      </div>
                    </div>

                    {/* Theme Color Preview */}
                    <div className="mt-3 pt-3 border-t border-gray-200">
                      <p className="text-xs text-gray-500 mb-2">Color Preview:</p>
                      <div className="flex gap-2">
                        {message.toolResponse.theme === 'dark' && (
                          <>
                            <div className="w-8 h-8 rounded bg-gray-900 border border-gray-700"></div>
                            <div className="w-8 h-8 rounded bg-gray-700 border border-gray-600"></div>
                            <div className="w-8 h-8 rounded bg-blue-500 border border-blue-400"></div>
                          </>
                        )}
                        {message.toolResponse.theme === 'light' && (
                          <>
                            <div className="w-8 h-8 rounded bg-white border border-gray-300"></div>
                            <div className="w-8 h-8 rounded bg-gray-100 border border-gray-300"></div>
                            <div className="w-8 h-8 rounded bg-blue-500 border border-blue-400"></div>
                          </>
                        )}
                        {message.toolResponse.theme === 'blue' && (
                          <>
                            <div className="w-8 h-8 rounded bg-blue-100 border border-blue-300"></div>
                            <div className="w-8 h-8 rounded bg-blue-300 border border-blue-400"></div>
                            <div className="w-8 h-8 rounded bg-blue-600 border border-blue-700"></div>
                          </>
                        )}
                        {message.toolResponse.theme === 'purple' && (
                          <>
                            <div className="w-8 h-8 rounded bg-purple-100 border border-purple-300"></div>
                            <div className="w-8 h-8 rounded bg-purple-300 border border-purple-400"></div>
                            <div className="w-8 h-8 rounded bg-purple-600 border border-purple-700"></div>
                          </>
                        )}
                        {message.toolResponse.theme === 'green' && (
                          <>
                            <div className="w-8 h-8 rounded bg-green-100 border border-green-300"></div>
                            <div className="w-8 h-8 rounded bg-green-300 border border-green-400"></div>
                            <div className="w-8 h-8 rounded bg-green-600 border border-green-700"></div>
                          </>
                        )}
                      </div>
                    </div>
                  </div>

                  {/* Footer */}
                  <div className="mt-3 pt-2 border-t border-pink-300 flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <div className="w-6 h-6 rounded-full bg-pink-400 border border-pink-600 flex items-center justify-center">
                        <span className="text-xs font-bold text-pink-900">✓</span>
                      </div>
                      <p className="text-xs font-semibold text-pink-800">Theme Applied Successfully</p>
                    </div>
                    <p className="text-xs text-pink-600">Saved to Browser</p>
                  </div>
                </div>
              )}

              {/* Signature Stamp Display */}
              {message.toolUsed === 'signature' && message.toolResponse && !message.toolResponse.error && (
                <div className="mt-3 p-4 bg-gradient-to-br from-amber-50 to-orange-50 rounded-lg border-2 border-amber-300 shadow-md">
                  {/* Official Stamp Header */}
                  <div className="flex items-center justify-between mb-3 pb-2 border-b-2 border-amber-300">
                    <div className="flex items-center gap-2">
                      <div className="w-10 h-10 rounded-full bg-amber-200 border-2 border-amber-400 flex items-center justify-center">
                        <PenTool className="w-5 h-5 text-amber-700" />
                      </div>
                      <div>
                        <p className="text-xs font-semibold text-amber-900 uppercase tracking-wide">Digital Signature</p>
                        <p className="text-xs text-amber-700">ID: {message.toolResponse.signature_id}</p>
                      </div>
                    </div>
                    <div className="text-right">
                      <p className="text-xs text-amber-700">Document</p>
                      <p className="text-sm font-semibold text-amber-900">{message.toolResponse.document}</p>
                    </div>
                  </div>

                  {/* Signature Content */}
                  <div className="bg-white rounded-lg p-4 border border-amber-200 shadow-inner">
                    {/* Handwritten-style signature */}
                    <div className="mb-3 pb-3 border-b border-gray-200">
                      <p className="text-3xl font-serif italic text-gray-800" style={{ fontFamily: 'Brush Script MT, cursive' }}>
                        {message.toolResponse.name}
                      </p>
                    </div>

                    {/* Signature Details */}
                    <div className="grid grid-cols-2 gap-3 text-sm">
                      <div>
                        <p className="text-xs text-gray-500 uppercase tracking-wide">Signed By</p>
                        <p className="font-semibold text-gray-800">{message.toolResponse.name}</p>
                      </div>
                      <div>
                        <p className="text-xs text-gray-500 uppercase tracking-wide">Date</p>
                        <p className="font-semibold text-gray-800">{message.toolResponse.date}</p>
                      </div>
                      <div>
                        <p className="text-xs text-gray-500 uppercase tracking-wide">Time</p>
                        <p className="font-semibold text-gray-800">{message.toolResponse.time}</p>
                      </div>
                      <div>
                        <p className="text-xs text-gray-500 uppercase tracking-wide">Timestamp</p>
                        <p className="font-mono text-xs text-gray-600">{message.toolResponse.timestamp}</p>
                      </div>
                    </div>
                  </div>

                  {/* Official Stamp Footer */}
                  <div className="mt-3 pt-2 border-t border-amber-300 flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <div className="w-6 h-6 rounded-full bg-amber-400 border border-amber-600 flex items-center justify-center">
                        <span className="text-xs font-bold text-amber-900">✓</span>
                      </div>
                      <p className="text-xs font-semibold text-amber-800">Verified Digital Signature</p>
                    </div>
                    <p className="text-xs text-amber-600">Legally Binding</p>
                  </div>
                </div>
              )}
              
              {/* Show sources if available */}
              {message.role === 'assistant' && message.sources && message.sources.length > 0 && (
                <div className="text-sm">
                  <button
                    onClick={() => toggleSources(message.id)}
                    className="flex items-center gap-1 text-gray-600 hover:text-gray-800 transition-colors"
                  >
                    <FileText className="w-3 h-3" />
                    <span>{message.sources.length} sources</span>
                    {expandedSources[message.id] ? (
                      <ChevronUp className="w-3 h-3" />
                    ) : (
                      <ChevronDown className="w-3 h-3" />
                    )}
                  </button>
                  
                  {expandedSources[message.id] && (
                    <div className="mt-2 space-y-2">
                      {message.sources.map((source, sourceIdx) => (
                        <div
                          key={sourceIdx}
                          className="bg-white border border-gray-200 rounded p-2 text-xs"
                        >
                          <div className="flex items-center gap-2 mb-1">
                            <FileText className="w-3 h-3 text-primary-500" />
                            <span className="font-medium text-gray-700">
                              {source.filename}
                            </span>
                            <span className="text-gray-400">
                              Score: {(source.score * 100).toFixed(1)}%
                            </span>
                          </div>
                          <p className="text-gray-600 italic">"{source.text}"</p>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
              
              {/* Debug Info - Agent Logs */}
              {message.logs && (
                <div className="text-xs">
                  <button
                    onClick={() => toggleDebug(message.id)}
                    className="flex items-center gap-1 text-gray-500 hover:text-gray-700 transition-colors"
                  >
                    <Sparkles className="w-3 h-3" />
                    <span>Debug Info</span>
                    {expandedDebug[message.id] ? (
                      <ChevronUp className="w-3 h-3" />
                    ) : (
                      <ChevronDown className="w-3 h-3" />
                    )}
                  </button>
                  
                  {expandedDebug[message.id] && (
                    <div className="mt-2 p-2 bg-gray-50 rounded border border-gray-200">
                      <div className="space-y-1">
                        {message.logs.parsed_action && (
                          <>
                            <div>
                              <span className="font-semibold text-gray-700">Action:</span>
                              <span className="ml-2 text-gray-600">{message.logs.parsed_action.action}</span>
                            </div>
                            {message.logs.parsed_action.tool && (
                              <div>
                                <span className="font-semibold text-gray-700">Tool:</span>
                                <span className="ml-2 text-gray-600">{message.logs.parsed_action.tool}</span>
                              </div>
                            )}
                            {message.logs.parsed_action.reasoning && (
                              <div>
                                <span className="font-semibold text-gray-700">Reasoning:</span>
                                <span className="ml-2 text-gray-600">{message.logs.parsed_action.reasoning}</span>
                              </div>
                            )}
                            {message.logs.parsed_action.args && (
                              <div>
                                <span className="font-semibold text-gray-700">Arguments:</span>
                                <pre className="mt-1 p-1 bg-gray-100 rounded text-gray-700 overflow-x-auto">
                                  {JSON.stringify(message.logs.parsed_action.args, null, 2)}
                                </pre>
                              </div>
                            )}
                          </>
                        )}
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>
        ))}
        <div ref={messagesEndRef} />
      </div>

      {/* Input */}
      <form onSubmit={handleSubmit} className="p-4 border-t">
        <div className="flex gap-2">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask anything about your document..."
            className="flex-1 px-4 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500"
            disabled={isLoading}
          />
          <button
            type="submit"
            disabled={isLoading || !input.trim()}
            className="px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
          >
            {isLoading ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Send className="w-4 h-4" />
            )}
            Send
          </button>
        </div>
      </form>
    </div>
  );
};

export default ChatInterface;
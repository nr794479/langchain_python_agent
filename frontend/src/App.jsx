import React, { useState } from 'react';
import { FileText, MessageSquare, Upload, Sparkles } from 'lucide-react';
import FileUpload from './components/FileUpload';
import ChatInterface from './components/ChatInterface';

function App() {
  const [currentDocument, setCurrentDocument] = useState(null);
  const [activeTab, setActiveTab] = useState('chat');

  const handleUploadSuccess = (document) => {
    setCurrentDocument(document);
    setActiveTab('chat');
  };

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white border-b shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center h-16">
            <div className="flex items-center gap-3">
              <div className="bg-primary-600 p-2 rounded-lg">
                <Sparkles className="w-6 h-6 text-white" />
              </div>
              <div>
                <h1 className="text-xl font-bold text-gray-900">RAG Chatbot</h1>
                <p className="text-xs text-gray-500">AI-powered document analysis</p>
              </div>
            </div>
            
            <div className="flex items-center gap-4">
              {currentDocument && (
                <div className="hidden md:flex items-center gap-2 px-3 py-1 bg-green-50 text-green-700 rounded-full text-sm">
                  <FileText className="w-4 h-4" />
                  <span className="truncate max-w-xs">{currentDocument.filename}</span>
                </div>
              )}
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Left Sidebar */}
          <div className="lg:col-span-1 space-y-6">
            {/* Navigation Tabs */}
            <div className="bg-white rounded-lg shadow-sm border overflow-hidden">
              <button
                onClick={() => setActiveTab('upload')}
                className={`w-full px-4 py-3 flex items-center gap-3 text-left transition-colors ${
                  activeTab === 'upload'
                    ? 'bg-primary-50 text-primary-700 border-l-4 border-primary-600'
                    : 'text-gray-700 hover:bg-gray-50'
                }`}
              >
                <Upload className="w-5 h-5" />
                <span className="font-medium">Upload Document</span>
              </button>
              <button
                onClick={() => setActiveTab('chat')}
                className={`w-full px-4 py-3 flex items-center gap-3 text-left transition-colors ${
                  activeTab === 'chat'
                    ? 'bg-primary-50 text-primary-700 border-l-4 border-primary-600'
                    : 'text-gray-700 hover:bg-gray-50'
                }`}
              >
                <MessageSquare className="w-5 h-5" />
                <span className="font-medium">Chat</span>
              </button>
            </div>

            {/* Upload Section */}
            {activeTab === 'upload' && (
              <div className="bg-white rounded-lg shadow-sm border p-6">
                <h3 className="text-lg font-semibold text-gray-900 mb-4">
                  Upload PDF Document
                </h3>
                <FileUpload onUploadSuccess={handleUploadSuccess} />
                
                <div className="mt-6 p-4 bg-blue-50 rounded-lg">
                  <h4 className="font-medium text-blue-900 mb-2">How it works:</h4>
                  <ul className="text-sm text-blue-800 space-y-1">
                    <li>1. Upload your PDF document</li>
                    <li>2. AI extracts and indexes the content</li>
                    <li>3. Ask questions about your document</li>
                    <li>4. Get AI-powered answers with sources</li>
                  </ul>
                </div>
              </div>
            )}

            {/* Document Info */}
            {currentDocument && activeTab === 'chat' && (
              <div className="bg-white rounded-lg shadow-sm border p-6">
                <h3 className="text-lg font-semibold text-gray-900 mb-4">
                  Current Document
                </h3>
                <div className="space-y-3">
                  <div className="flex items-center gap-3 p-3 bg-gray-50 rounded-lg">
                    <FileText className="w-8 h-8 text-primary-600" />
                    <div className="flex-1 min-w-0">
                      <p className="font-medium text-gray-900 truncate">
                        {currentDocument.filename}
                      </p>
                      <p className="text-sm text-gray-500">
                        {currentDocument.chunks_added} chunks indexed
                      </p>
                    </div>
                  </div>
                  <button
                    onClick={() => setActiveTab('upload')}
                    className="w-full py-2 text-sm text-primary-600 hover:text-primary-700 font-medium"
                  >
                    Upload another document →
                  </button>
                </div>
              </div>
            )}
          </div>

          {/* Main Chat Area */}
          <div className="lg:col-span-2 h-[calc(100vh-140px)]">
            {activeTab === 'chat' && (
              <ChatInterface currentDocument={currentDocument} />
            )}
            {activeTab === 'upload' && (
              <div className="h-full flex items-center justify-center bg-white rounded-lg shadow-sm border">
                <div className="text-center p-8">
                  <MessageSquare className="w-16 h-16 text-gray-300 mx-auto mb-4" />
                  <h3 className="text-lg font-medium text-gray-900 mb-2">
                    Switch to Chat Tab
                  </h3>
                  <p className="text-gray-500">
                    Upload a document first, then switch to the Chat tab to start asking questions.
                  </p>
                </div>
              </div>
            )}
          </div>
        </div>
      </main>
    </div>
  );
}

export default App;
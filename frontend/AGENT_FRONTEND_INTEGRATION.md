# Frontend Integration for Hybrid Agent

## Overview

The `AgentChat.jsx` component provides a rich UI for interacting with the hybrid agent, displaying which tool was used and showing relevant metadata.

## Features

### 1. Visual Tool Indicators
- **📚 RAG (Document Search)** - Blue badge
- **🌐 Web Search** - Green badge  
- **🌤️ Weather** - Purple badge
- **💬 Direct Answer** - Gray badge

### 2. Tool-Specific Displays

#### Weather Tool
Shows a formatted card with:
- Location
- Temperature (°C)
- Conditions
- Wind speed

#### Web Search Tool
Displays top 3 results with:
- Clickable links
- Titles
- Snippets

#### RAG Tool
Shows document sources with:
- Filename
- Relevance score

### 3. Debug Information
Expandable debug section showing:
- Tool selection reasoning
- Arguments passed to tool
- Raw decision data

## Integration Steps

### Option 1: Add to Existing App

Update `App.jsx`:

```javascript
import AgentChat from './components/AgentChat';

// Add a route or tab for agent chat
function App() {
  const [mode, setMode] = useState('chat'); // 'chat' or 'agent'
  
  return (
    <div>
      {/* Tab switcher */}
      <div className="tabs">
        <button onClick={() => setMode('chat')}>Regular Chat</button>
        <button onClick={() => setMode('agent')}>Agent Chat</button>
      </div>
      
      {/* Render appropriate component */}
      {mode === 'chat' ? <ChatInterface /> : <AgentChat />}
    </div>
  );
}
```

### Option 2: Standalone Page

Create a new route:

```javascript
// main.jsx or App.jsx
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import ChatInterface from './components/ChatInterface';
import AgentChat from './components/AgentChat';

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<ChatInterface />} />
        <Route path="/agent" element={<AgentChat />} />
      </Routes>
    </BrowserRouter>
  );
}
```

## Console Logging

The component automatically logs to browser console:
- 🤖 Agent Response (full response object)
- 🔧 Tool Used (tool name)
- 📊 Decision Details (reasoning)

Open browser DevTools → Console to see detailed logs.

## Example Queries

Suggest these to users:

```
📚 Document Search:
- "Find the ACME contract"
- "Summarize the proposal from last week"

🌐 Web Search:
- "Latest AI news"
- "Current stock market trends"

🌤️ Weather:
- "Weather in New York"
- "Will it rain in Paris tomorrow?"

💬 General:
- "What is machine learning?"
- "Explain RAG in simple terms"
```

## Styling

Uses Tailwind CSS classes. Ensure Tailwind is configured in your project.

### Color Scheme

| Tool | Background | Text | Border |
|------|-----------|------|--------|
| RAG | blue-100 | blue-800 | blue-300 |
| Web Search | green-100 | green-800 | green-300 |
| Weather | purple-100 | purple-800 | purple-300 |
| Direct | gray-100 | gray-800 | gray-300 |

## API Configuration

Set the API URL in `.env`:

```bash
VITE_API_URL=http://localhost:8000
```

## Testing

1. Start backend: `python main.py`
2. Start frontend: `npm run dev`
3. Navigate to agent chat
4. Try different query types
5. Check console for logs
6. Verify tool badges appear

## Responsive Design

- Mobile-friendly
- Scrollable message area
- Fixed input at bottom
- Collapsible debug info

## Accessibility

- Semantic HTML
- Keyboard navigation
- Screen reader friendly
- Clear visual indicators

## Future Enhancements

- [ ] Streaming responses
- [ ] Voice input
- [ ] Export conversation
- [ ] Tool usage analytics
- [ ] Custom tool badges
- [ ] Dark mode support

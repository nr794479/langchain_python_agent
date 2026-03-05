import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const uploadDocument = async (file) => {
  const formData = new FormData();
  formData.append('file', file);
  
  const response = await api.post('/upload', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });
  return response.data;
};

export const sendMessage = async (message, documentId = null, conversationId = null) => {
  const response = await api.post('/chat', {
    message,
    document_id: documentId,
    conversation_id: conversationId,
  });
  return response.data;
};

export const sendMessageStream = async (message, documentId = null, conversationId = null, onChunk) => {
  const response = await fetch(`${API_BASE_URL}/chat/stream`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      message,
      document_id: documentId,
      conversation_id: conversationId,
    }),
  });

  const reader = response.body.getReader();
  const decoder = new TextDecoder();

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    
    const chunk = decoder.decode(value);
    const lines = chunk.split('\n\n');
    
    for (const line of lines) {
      if (line.startsWith('data: ')) {
        const data = line.slice(6);
        if (data === '[DONE]') {
          return;
        }
        onChunk(data);
      }
    }
  }
};

export const listDocuments = async () => {
  const response = await api.get('/documents');
  return response.data;
};

export const deleteDocument = async (documentId) => {
  const response = await api.delete(`/documents/${documentId}`);
  return response.data;
};

// Hybrid Agent API
export const sendAgentMessage = async (message, userId = 'default_user') => {
  const response = await api.post('/agent/chat', {
    user_id: userId,
    query: message,
  });
  return response.data;
};

// Hybrid Agent Streaming API
export const sendAgentMessageStream = async (message, userId = 'default_user', onChunk, onMetadata, onToolResponse, onDone, onError) => {
  console.log('[API] Starting stream request...');
  const startTime = Date.now();
  
  const response = await fetch(`${API_BASE_URL}/agent/chat/stream`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      user_id: userId,
      query: message,
    }),
  });

  console.log('[API] Response received, starting to read stream...');
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';
  let chunkCount = 0;
  
  // Throttle helper - add small delay between chunks for smoother display
  const sleep = (ms) => new Promise(resolve => setTimeout(resolve, ms));
  const CHUNK_DELAY = 20; // 20ms delay between chunks for smooth typing effect

  try {
    while (true) {
      const { done, value } = await reader.read();
      
      if (done) {
        console.log('[API] Stream complete. Total chunks:', chunkCount, 'Time:', Date.now() - startTime, 'ms');
        break;
      }
      
      // Decode the chunk
      const text = decoder.decode(value, { stream: true });
      buffer += text;
      
      console.log('[API] Received raw data:', text);
      
      // Process complete lines
      const lines = buffer.split('\n');
      buffer = lines.pop() || ''; // Keep incomplete line in buffer
      
      for (const line of lines) {
        if (line.trim() === '') continue;
        
        if (line.startsWith('data: ')) {
          const data = line.slice(6).trim();
          
          if (data === '[DONE]') {
            console.log('[API] Received [DONE] signal');
            return;
          }
          
          try {
            const parsed = JSON.parse(data);
            const timestamp = Date.now() - startTime;
            
            // Handle different event types
            switch (parsed.type) {
              case 'metadata':
                console.log(`[API] [${timestamp}ms] Metadata:`, parsed);
                if (onMetadata) {
                  onMetadata(parsed);
                }
                break;
              
              case 'tool_response':
                console.log(`[API] [${timestamp}ms] Tool Response:`, parsed.tool);
                if (onToolResponse) {
                  onToolResponse(parsed);
                }
                break;
              
              case 'content':
                chunkCount++;
                console.log(`[API] [${timestamp}ms] Chunk #${chunkCount}:`, JSON.stringify(parsed.content));
                if (onChunk) {
                  onChunk(parsed.content);
                  // Add small delay for smoother visual display
                  await sleep(CHUNK_DELAY);
                }
                break;
              
              case 'done':
                console.log(`[API] [${timestamp}ms] Done event`);
                if (onDone) {
                  onDone(parsed);
                }
                break;
              
              case 'error':
                console.error(`[API] [${timestamp}ms] Error:`, parsed);
                if (onError) {
                  onError(parsed);
                }
                break;
              
              default:
                console.warn(`[API] [${timestamp}ms] Unknown event type:`, parsed.type);
            }
          } catch (e) {
            console.error('[API] Error parsing JSON:', e, 'Data:', data);
          }
        }
      }
    }
  } catch (error) {
    console.error('[API] Stream error:', error);
    if (onError) {
      onError({ error: error.message, message: 'Stream failed' });
    }
  }
};
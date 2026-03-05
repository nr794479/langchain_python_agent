import uuid
from typing import List, Dict, Optional, AsyncGenerator
from groq import Groq
from app.config import get_settings
from app.services.vector_store import VectorStore

settings = get_settings()


class RAGService:
    def __init__(self):
        self.vector_store = VectorStore()
        self.groq_client = Groq(api_key=settings.groq_api_key)
        self.model = settings.groq_model
        
        # Store conversations in memory (use Redis/DB in production)
        # Format: {conversation_id: [{"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}, ...]}
        self.conversations: Dict[str, List[Dict]] = {}
    
    def _build_system_prompt(self, context: str) -> str:
        """Build system prompt with context"""
        return f"""You are a helpful AI assistant that answers questions based on provided documents.
        
Context from documents:
{context}

Instructions:
- Answer based on the provided context
- If the answer is not in the context, say so clearly
- Be concise but thorough
- Cite sources when possible"""
    
    def _format_conversation_history(self, conversation_id: str) -> List[Dict]:
        """Format conversation history for Groq API (last 10 messages)"""
        history = self.conversations.get(conversation_id, [])
        
        # Return last 10 messages
        recent_history = history[-10:] if len(history) > 10 else history
        
        # Format as required by Groq API
        formatted_messages = []
        for msg in recent_history:
            formatted_messages.append({
                "role": msg["role"],  # "user" or "assistant"
                "content": msg["content"]
            })
        
        return formatted_messages
    
    def _get_conversation_summary(self, conversation_id: str) -> str:
        """Get a text summary of conversation history for context"""
        history = self.conversations.get(conversation_id, [])
        if not history:
            return ""
        
        # Take last 10 messages
        recent = history[-10:]
        
        summary_parts = []
        for i, msg in enumerate(recent, 1):
            if msg["role"] == "user":
                summary_parts.append(f"User message {i}: {msg['content'][:100]}...")
            else:
                summary_parts.append(f"Assistant response {i}: {msg['content'][:100]}...")
        
        return "\n".join(summary_parts)
    
    async def chat(
        self, 
        message: str, 
        document_id: Optional[str] = None,
        conversation_id: Optional[str] = None
    ) -> Dict:
        """Process chat message with RAG using Groq"""
        
        # Get or create conversation ID
        if not conversation_id:
            conversation_id = str(uuid.uuid4())
        
        # Retrieve relevant documents
        search_results = await self.vector_store.search_similar(
            query=message,
            document_id=document_id,
            top_k=5
        )
        
        # Format context from retrieved documents
        context = "\n\n".join([f"[Source {i+1}]: {result['text']}" 
                              for i, result in enumerate(search_results)])
        
        # Get conversation history
        conversation_history = self._format_conversation_history(conversation_id)
        
        # Build messages for Groq
        messages = [
            {"role": "system", "content": self._build_system_prompt(context)}
        ]
        
        # Add conversation history if exists
        if conversation_history:
            messages.extend(conversation_history)
        
        # Add current user message
        messages.append({"role": "user", "content": message})
        
        # Call Groq API
        response = self.groq_client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=0.7,
            max_tokens=4096,
            top_p=1,
            stream=False
        )
        
        assistant_response = response.choices[0].message.content
        
        # Update conversation history
        if conversation_id not in self.conversations:
            self.conversations[conversation_id] = []
        
        self.conversations[conversation_id].append({
            "role": "user",
            "content": message
        })
        self.conversations[conversation_id].append({
            "role": "assistant", 
            "content": assistant_response
        })
        
        return {
            "response": assistant_response,
            "sources": [
                {
                    "text": result["text"][:200] + "..." if len(result["text"]) > 200 else result["text"],
                    "filename": result["metadata"].get("filename", "Unknown"),
                    "score": result["score"]
                }
                for result in search_results
            ],
            "conversation_id": conversation_id,
            "history_count": len(self.conversations[conversation_id])
        }
    
    async def chat_stream(
        self, 
        message: str, 
        document_id: Optional[str] = None,
        conversation_id: Optional[str] = None
    ) -> AsyncGenerator[str, None]:
        """Stream chat response from Groq"""
        
        if not conversation_id:
            conversation_id = str(uuid.uuid4())
        
        # Retrieve relevant documents
        search_results = await self.vector_store.search_similar(
            query=message,
            document_id=document_id,
            top_k=5
        )
        
        # Format context
        context = "\n\n".join([f"[Source {i+1}]: {result['text']}" 
                              for i, result in enumerate(search_results)])
        
        # Get conversation history
        conversation_history = self._format_conversation_history(conversation_id)
        
        # Build messages
        messages = [
            {"role": "system", "content": self._build_system_prompt(context)}
        ]
        
        if conversation_history:
            messages.extend(conversation_history)
        
        messages.append({"role": "user", "content": message})
        
        # Stream response from Groq
        full_response = []
        
        stream = self.groq_client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=0.7,
            max_tokens=4096,
            top_p=1,
            stream=True
        )
        
        for chunk in stream:
            if chunk.choices[0].delta.content is not None:
                content = chunk.choices[0].delta.content
                full_response.append(content)
                yield content
        
        # Update conversation history after streaming completes
        if conversation_id not in self.conversations:
            self.conversations[conversation_id] = []
        
        self.conversations[conversation_id].append({
            "role": "user",
            "content": message
        })
        self.conversations[conversation_id].append({
            "role": "assistant",
            "content": "".join(full_response)
        })
    
    def get_conversation_history(self, conversation_id: str) -> List[Dict]:
        """Get conversation history in structured format
        
        Returns list of messages in format:
        [
            {"role": "user", "content": "..."},
            {"role": "assistant", "content": "..."},
            ...
        ]
        Last 10 messages are maintained.
        """
        return self.conversations.get(conversation_id, [])
    
    def get_conversation_context(self, conversation_id: str) -> str:
        """Get conversation context formatted as a string for display"""
        history = self.conversations.get(conversation_id, [])
        if not history:
            return "No conversation history"
        
        context_parts = []
        for i, msg in enumerate(history[-10:], 1):
            role = "User" if msg["role"] == "user" else "Assistant"
            context_parts.append(f"{i}. {role}: {msg['content'][:150]}...")
        
        return "\n".join(context_parts)

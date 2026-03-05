# RAG Chatbot

A production-grade Retrieval-Augmented Generation (RAG) chatbot built with FastAPI, React, LangChain, Docling, and Qdrant. The application allows users to upload PDF documents and ask questions about their content using AI-powered natural language processing.

## Features

- **PDF Document Processing**: Extract and process PDF content using Docling
- **Vector Search**: Store and retrieve document embeddings using Qdrant
- **AI Chat**: Natural language Q&A with context-aware responses
- **Streaming Responses**: Real-time chat with streaming AI responses
- **Modern UI**: Clean, responsive React interface with Tailwind CSS
- **Multiple LLM Support**: Powered by Groq Cloud with local Ollama embeddings
- **Conversation Memory**: Maintains context with last 10 messages

## Tech Stack

### Backend
- **FastAPI** - Modern, fast web framework for building APIs
- **LangChain** - Framework for developing applications powered by language models
- **Groq** - Cloud LLM API (llama-3.1-8b-instant)
- **Docling** - Document extraction and conversion library
- **Qdrant** - Vector database for similarity search
- **Ollama** - Local embeddings (nomic-embed-text)

### Frontend
- **React 18** - JavaScript library for building user interfaces
- **Vite** - Next generation frontend tooling
- **Tailwind CSS** - Utility-first CSS framework
- **Axios** - HTTP client for API requests
- **React Markdown** - Markdown renderer for chat messages

## Prerequisites

- Python 3.10+
- Node.js 18+
- Ollama installed locally (for embeddings only)
- Qdrant account (cloud or local)
- Groq API key ([Get one free](https://console.groq.com/keys))

## Quick Start

### 1. Clone and Setup

```bash
# Clone the repository
cd rag-chatbot

# Run setup script (creates venv, installs dependencies)
# For Linux/Mac:
chmod +x setup.sh
./setup.sh

# For Windows:
setup.bat
```

### 2. Configure Environment

Edit `backend/.env` with your settings:

```env
# Ollama Configuration (for embeddings only)
OLLAMA_BASE_URL=http://localhost:11434

# Embedding Model (local Ollama)
EMBED_MODEL=nomic-embed-text

# Groq Configuration (for LLM)
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=llama-3.1-8b-instant

# Qdrant Configuration (Cloud)
QDRANT_HOST=https://your-cluster-url.gcp.cloud.qdrant.io
QDRANT_PORT=6333
QDRANT_API_KEY=your_api_key_here
QDRANT_COLLECTION_NAME=documents
```

### 3. Setup Ollama (for Embeddings)

```bash
# Start Ollama server
ollama serve

# Pull embedding model only (LLM is handled by Groq)
ollama pull nomic-embed-text
```

### 4. Start the Application

Terminal 1 - Backend:
```bash
cd backend
source venv/bin/activate  # On Windows: venv\Scripts\activate
python main.py
```

Terminal 2 - Frontend:
```bash
cd frontend
npm run dev
```

Visit http://localhost:3000 to use the application.

## API Endpoints

### Health Check
```
GET /health
```

### Upload Document
```
POST /api/upload
Content-Type: multipart/form-data

file: <PDF file>
```

Response:
```json
{
  "document_id": "uuid",
  "filename": "document.pdf",
  "message": "Document processed successfully",
  "chunks_added": 42
}
```

### Chat
```
POST /api/chat
Content-Type: application/json

{
  "message": "What is this document about?",
  "document_id": "uuid",
  "conversation_id": "uuid"
}
```

### Chat Stream
```
POST /api/chat/stream
Content-Type: application/json

{
  "message": "What is this document about?",
  "document_id": "uuid",
  "conversation_id": "uuid"
}
```

## Architecture

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐
│   React     │────▶│   FastAPI    │────▶│   Ollama    │
│  Frontend   │     │   Backend    │     │  LLM/Embed  │
└─────────────┘     └──────────────┘     └─────────────┘
                           │
                           ▼
                    ┌──────────────┐
                    │   Qdrant     │
                    │ Vector Store │
                    └──────────────┘
                           │
                           ▼
                    ┌──────────────┐
                    │   Docling    │
                    │ PDF Extractor│
                    └──────────────┘
```

## Project Structure

```
rag-chatbot/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── routes.py          # API endpoints
│   │   ├── models/
│   │   │   └── schemas.py         # Pydantic models
│   │   ├── services/
│   │   │   ├── document_processor.py  # Docling PDF processing
│   │   │   ├── vector_store.py        # Qdrant integration
│   │   │   └── rag_service.py         # LangChain RAG
│   │   └── config.py              # Configuration
│   ├── main.py                    # FastAPI entry point
│   ├── requirements.txt           # Python dependencies
│   └── .env                       # Environment variables
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── ChatInterface.jsx  # Chat UI
│   │   │   └── FileUpload.jsx     # File upload UI
│   │   ├── services/
│   │   │   └── api.js             # API client
│   │   ├── App.jsx                # Main app
│   │   └── main.jsx               # Entry point
│   ├── package.json               # Node dependencies
│   └── .env                       # Frontend config
├── setup.sh                       # Linux/Mac setup
├── setup.bat                      # Windows setup
└── README.md                      # This file
```

## Customization

### Using Different Groq Models

Update `GROQ_MODEL` in your `.env` file:
- `llama-3.1-8b-instant` (default, fastest - recommended for RAG)
- `llama3-70b-8192` (more capable, slower)
- `mixtral-8x7b-32768` (good balance)
- `gemma2-9b-it` (Google's model)

Get model IDs from [Groq Console](https://console.groq.com/docs/models)

### Adjusting Chunk Size

Modify in `backend/.env`:
```env
CHUNK_SIZE=1000        # Characters per chunk
CHUNK_OVERLAP=200      # Overlap between chunks
```

### Using Local Qdrant

```bash
# Run Qdrant with Docker
docker run -p 6333:6333 qdrant/qdrant
```

Then update `.env`:
```env
QDRANT_HOST=localhost
QDRANT_PORT=6333
QDRANT_API_KEY=
```

## Troubleshooting

### Ollama Connection Issues
- Ensure Ollama is running: `ollama serve`
- Check the URL in `.env` matches your Ollama installation
- Verify models are pulled: `ollama list`

### Qdrant Connection Issues
- Verify your API key is correct
- Check if the cluster URL includes `https://`
- Ensure port 6333 is used for cloud instances

### Document Processing Errors
- Ensure PDF is not password protected
- Check file size is under 50MB
- Verify PDF is not corrupted

## License

MIT License - feel free to use this project for personal or commercial purposes.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## Conversation Memory
- The system maintains memory of the last 10 messages (optionally expressed as userMessN / botResN).
- The memory is included in the Groq LLM prompt to provide context across turns.
- If desired, memory can be replaced with an explicit memory map for slots like userMess1, botRes1, ..., userMess10, botRes10.

# BizGenie AI Chatbot

## Demo Video

This video demonstrates the working of this application: [BizGenie Demo Video](output/bizgenie-rev-0.0.mp4)

## Goal

*This section will be updated with the goal of each commit.*

An intelligent document Q&A chatbot powered by Claude AI, featuring RAG (Retrieval Augmented Generation) and LLM-as-a-judge evaluation.

## Solution

*This section will be updated with the solution implemented in each commit.*

## Architecture

```mermaid
graph TD
    subgraph Frontend
        A[User] -- Uploads Document --> B(DocumentUpload.js);
        A -- Asks Question --> C(ChatInterface.js);
    end

    subgraph Backend
        subgraph "Document Processing Pipeline"
            B -- POST /documents/upload --> D(documents.py Route);
            D --> E(document_processor.py);
            E -- Chunks Document --> F(vector_store.py);
            F -- Stores Embeddings --> G((ChromaDB));
        end

        subgraph "Chat Pipeline"
            C -- POST /chat/query --> H(chat.py Route);
            H --> I(llm_service.py);
            I -- Retrieves Relevant Chunks --> F;
            I -- Sends Query + Chunks --> J(Claude AI);
            J -- Generates Answer --> I;
            I -- Sends Answer for Evaluation --> K(evaluator.py);
            K -- Returns Evaluation --> I;
            I -- Returns Answer + Evaluation --> C;
        end
    end

    subgraph Logging
        L(app.log)
    end

    Backend -- Logs to --> L;
```

## Tech Stack

### Backend
- **FastAPI**: Modern Python web framework
- **Claude AI**: Anthropic's Claude Sonnet 4.5
- **ChromaDB**: Vector database for embeddings
- **Python Logging**: Comprehensive logging system

### Frontend
- **React**: UI framework
- **Axios**: HTTP client
- **Nginx**: Production web server

## Features

- **Document Upload**: Support for PDF, TXT, DOCX, and MD files
- **Semantic Chunking**: Intelligent text segmentation preserving context
- **Vector Database**: ChromaDB for efficient similarity search
- **RAG Pipeline**: Retrieve relevant context and generate accurate answers
- **LLM-as-a-Judge**: Automatic evaluation of answer quality
- **Comprehensive Logging**: Track all operations with Python logging
- **Modern UI**: Clean React interface with real-time chat
- **Docker Support**: Easy deployment with docker-compose

## Prerequisites

- Docker and Docker Compose
- Anthropic API key ([Get one here](https://console.anthropic.com/))

## Quick Start

### 1. Clone the repository

```bash
cd /home/virus/Documents/repo/bizgenie
```

### 2. Set up environment variables

```bash
cp .env.example .env
```

Edit `.env` and add your Anthropic API key:
```
ANTHROPIC_API_KEY=your_api_key_here
```

### 3. Build and run with Docker

```bash
docker-compose up --build
```

This will:
- Build both backend and frontend containers
- Start the backend API on http://localhost:8000
- Start the frontend UI on http://localhost:3000

### 4. Access the application

Open your browser and navigate to:
- **Frontend**: http://localhost:3000
- **Backend API Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

## Usage

### 1. Upload a Document

- Click on the upload area
- Select a PDF, TXT, DOCX, or MD file
- Click "Upload Document"
- Wait for processing (document will be chunked and stored in vector DB)

### 2. Ask Questions

- Type your question in the chat input
- Click "Send" or press Enter
- View the AI-generated answer
- Check the evaluation score and feedback
- Expand "View retrieved chunks" to see the source context

### 3. Evaluation System

Each answer is automatically evaluated on:
- **Relevance**: Does it address the question?
- **Accuracy**: Is it factually correct?
- **Completeness**: Does it fully answer the query?
- **Grounding**: Is it based on the provided context?
- **Clarity**: Is it easy to understand?

Scores:
- **≥70%**: Passed (green badge)
- **<70%**: Failed (red badge) with suggestions for improvement

## Project Structure

```
bizgenie/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI application
│   │   ├── config.py            # Configuration & logging
│   │   ├── models.py            # Pydantic models
│   │   ├── services/
│   │   │   ├── document_processor.py   # Document handling & chunking
│   │   │   ├── vector_store.py         # ChromaDB operations
│   │   │   ├── llm_service.py          # Claude integration
│   │   │   └── evaluator.py            # LLM-as-a-judge
│   │   └── routes/
│   │       ├── documents.py     # Document upload endpoints
│   │       └── chat.py          # Chat query endpoints
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── App.js
│   │   ├── App.css
│   │   └── components/
│   │       ├── DocumentUpload.js
│   │       └── ChatInterface.js
│   ├── package.json
│   ├── nginx.conf
│   └── Dockerfile
├── docker-compose.yml
└── README.md
```

## API Endpoints

### Documents

- `POST /documents/upload` - Upload and process a document
- `GET /documents/stats` - Get vector store statistics
- `DELETE /documents/{document_id}` - Delete a document

### Chat

- `POST /chat/query` - Query the chatbot

### System

- `GET /` - API information
- `GET /health` - Health check

## Configuration

Edit `.env` to customize:

```bash
# API Configuration
ANTHROPIC_API_KEY=your_key_here
CLAUDE_MODEL=claude-sonnet-4-5-20250929

# Logging
LOG_LEVEL=INFO  # DEBUG, INFO, WARNING, ERROR

# Document Processing
CHUNK_SIZE=512          # Words per chunk
CHUNK_OVERLAP=50        # Overlap between chunks
TOP_K_RESULTS=5         # Number of chunks to retrieve
```

## Development

### Running Backend Locally

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Running Frontend Locally

```bash
cd frontend
npm install
npm start
```

## Logs

Logs are stored in `backend/logs/app.log` and include:
- Document upload and processing events
- Query processing steps
- Vector DB operations
- LLM API calls
- Evaluation results
- Error tracking

## Troubleshooting

### Backend won't start
- Check that ANTHROPIC_API_KEY is set in .env
- Verify Docker has enough memory (recommended: 4GB+)
- Check logs: `docker logs bizgenie-backend`

### Frontend can't connect to backend
- Ensure backend is running: `docker ps`
- Check backend health: http://localhost:8000/health
- Verify REACT_APP_API_URL in docker-compose.yml

### Upload fails
- Check file format (PDF, TXT, DOCX, MD only)
- Verify file is not corrupted
- Check backend logs for errors

### No results when querying
- Ensure document was uploaded successfully
- Check that vector DB has chunks: http://localhost:8000/documents/stats
- Try rephrasing your question

## Performance Tips

1. **Chunk Size**: Smaller chunks (256-512 words) work better for specific questions
2. **Top K Results**: Increase for complex questions, decrease for faster responses
3. **Model Selection**: Claude Sonnet 4.5 balances quality and speed

## Security Notes

- Never commit `.env` file to version control
- Use environment-specific API keys
- In production, restrict CORS origins in `backend/app/main.py`
- Consider rate limiting for public deployments

## License

MIT License - feel free to use and modify for your projects!

## Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Submit a pull request

## Support

For issues and questions:
- Check the troubleshooting section
- Review backend logs
- Open an issue on GitHub

## Limitations/TODOs

- Evaluator is hallucinating, it looks like it evaluating the retrieval, rather than the final response 
- Logging is present, but not great, we can make it a bit more comprehensive
- The current implementation stops once the first reponse is generated, agent does nt attempt to draft new responses based on feedback
- There is no memory integration to this
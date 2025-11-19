# DocBot - Agentic RAG Chatbot

**An intelligent document Q&A system with autonomous retrieval, self-evaluation, and iterative refinement.**

---

## 📑 Table of Contents

- [Overview](#overview)
- [Demo Video](#demo-video)
- [Key Features](#key-features)
- [Architecture](#architecture)
- [Installation](#installation)
- [Usage](#usage)
  - [Sample Conversation Log (PDF)](#sample-conversation-log-pdf)
- [Testing](#testing)
  - [Sample Evaluation Report (PDF)](#sample-evaluation-report-pdf)
- [Roadmap](#roadmap)
- [Tech Stack](#tech-stack)
- [Contributing](#contributing)
- [License](#license)

---

## Overview

DocBot is an **agentic RAG (Retrieval-Augmented Generation) chatbot** that goes beyond simple document Q&A by:

- 🤖 **Autonomously searching** for missing information when initial context is insufficient.
- 🎯 **Generating clarifying questions** when queries are ambiguous.
- 🔄 **Iteratively refining** answers based on evaluation feedback.
- 💬 **Maintaining conversation context** across multi-turn dialogues.
- 📊 **Providing full transparency** through comprehensive logging.

Unlike traditional RAG systems that retrieve once and generate, DocBot **actively seeks** the information it needs through multiple targeted searches, evaluates its own answers, and asks for clarification when necessary.

---

## Demo Video

**Latest Version (v0.2 - Agentic RAG)**: [DocBot v0.2 Demo](output/docbot-rev-0.2.mp4)

*Previous versions:*
- [Rev 0.1 - Iterative Refinement](output/docbot-rev-0.1.mp4)
- [Rev 0.0 - Basic RAG](output/docbot-rev-0.0.mp4)

---

## Key Features

### 🤖 Agentic Capabilities
- **Autonomous retrieval**: LLM decides when and what to search for.
- **Tool use**: Native Anthropic tool use API for `search_documents`.
- **Iterative search**: Up to 3 additional retrieval rounds.
- **Smart stopping**: LLM stops searching when satisfied.

### 🎯 Intelligent Evaluation
- **Context sufficiency detection**: Distinguishes "good answer" from "insufficient context".
- **Clarifying question generation**: Asks specific, actionable questions when ambiguous.
- **Iterative refinement**: Auto-retry with evaluation feedback.

### 💬 Conversation Management
- **Session-based memory**: Remembers the last 10 messages.
- **Context-aware responses**: Uses conversation history in prompts.

### 📊 Observability
- **Request correlation IDs**: UUID for full request tracing.
- **Structured JSON logging**: Every LLM call, search, and evaluation is logged. You can view a sample conversation log [here](output/conversation_log.pdf).
- **Tool use tracking**: Search queries, reasoning, and duplicates are logged.

---

## Architecture

```mermaid
graph TD
    subgraph User Interaction
        A[User] -- Uploads Document --> B(Frontend: DocumentUpload.js)
        A -- Asks Question --> C(Frontend: ChatInterface.js)
    end

    subgraph Backend API
        subgraph "Document Processing Pipeline"
            B -- POST /documents/upload --> D(documents.py Route);
            D --> E(document_processor.py);
            E -- Chunks Document --> F(vector_store.py);
            F -- Stores Embeddings --> G[(ChromaDB)];
        end

        subgraph "Agentic RAG Pipeline"
            C -- POST /chat/query --> H(chat.py Route)
            H --> I{1. Initial Retrieval}
            I --> F
            F -- Top-K Chunks --> J{2. Agentic Generation}

            J --> K(llm_service.py)
            K -- Decide: Need More? --> L{Tool Use Decision}
            L -- Yes --> M[search_documents tool]
            M --> F
            F -- Additional Chunks --> K
            L -- No --> N{3. Evaluate Answer}

            N --> O(evaluator.py)
            O -- Check Context --> P{Context Sufficient?}
            P -- No --> Q[Generate Clarifying Questions]
            P -- Yes --> R{Score >= 0.7?}

            R -- No --> S{4. Regenerate}
            S -- Feedback --> K
            R -- Yes --> T[Return Response]
            Q --> T
            T --> C
        end
    end

    subgraph Logging
        U[(app.log)]
        V[(conversations.jsonl)]
    end

    H -- Correlation ID --> U
    H -- Full Conversation --> V
```

### Agentic Retrieval Flow (Detail)

```mermaid
sequenceDiagram
    participant User
    participant API as chat.py
    participant LLM as llm_service
    participant VDB as vector_store
    participant Eval as evaluator

    User->>API: "Can Viresh apply to senior DevOps role?"
    API->>VDB: Initial search (top-5)
    VDB-->>API: 5 chunks (headers, skills)

    API->>LLM: Generate with tool access

    Note over LLM: Examines context<br/>Decides: "Need work experience"
    LLM->>API: Tool use: search_documents("senior devops work experience")
    API->>VDB: Execute search
    VDB-->>API: 5 chunks (3 duplicates, 2 unique)
    API-->>LLM: Tool result: 2 unique chunks

    Note over LLM: Examines updated context<br/>Decides: "Need infrastructure details"
    LLM->>API: Tool use: search_documents("infrastructure automation")
    API->>VDB: Execute search
    VDB-->>API: 5 chunks (1 duplicate, 4 unique)
    API-->>LLM: Tool result: 4 unique chunks

    Note over LLM: Examines full context<br/>Decides: "Sufficient now"
    LLM-->>API: Final answer (using 11 chunks)

    API->>Eval: Evaluate answer
    Eval-->>API: Score: 0.78, context_sufficient: true
    API-->>User: Comprehensive answer + evaluation
```

---

## Installation

### Prerequisites

- **Docker** (v20.10+) and **Docker Compose** (v2.0+)
- **Anthropic API Key** ([Get one here](https://console.anthropic.com/))
- **Minimum 4GB RAM** recommended for Docker

### Step-by-Step Installation

1.  **Clone Repository**
    ```bash
    git clone <repository-url>
    cd docbot
    ```

2.  **Configure Environment**
    ```bash
    # Copy example environment file
    cp .env.example .env

    # Edit .env file and add your Anthropic API key
    nano .env
    ```
    **Required:**
    ```
    ANTHROPIC_API_KEY=sk-ant-xxxxxxxxxxxxxxxxxxxxx
    ```

3.  **Build and Start**
    ```bash
    # Build and start all containers
    docker-compose up --build
    ```

4.  **Access Application**
    - **Frontend**: `http://localhost:3000`
    - **Backend API Docs**: `http://localhost:8000/docs`
    - **Health Check**: `http://localhost:8000/health`

---

## Usage

1.  **Upload a document** (PDF, TXT, DOCX, MD).
2.  **Ask questions**. The system will:
    - Retrieve relevant information.
    - Search for additional context if needed.
    - Generate a comprehensive answer.
    - Evaluate the quality.
    - Ask clarifying questions if ambiguous.
3.  **Ask follow-up questions**. Conversation context is maintained.

### Sample Conversation Log (PDF)
[View Sample Conversation Log](output/conversation_log.pdf)

---

## Testing

A comprehensive test suite with **52 queries** across **10 categories** is available to validate the agent's behavior. You can view a sample evaluation report [here](output/evaluation_log.pdf).

### Sample Evaluation Report (PDF)
[View Sample Evaluation Report](output/evaluation_log.pdf)

### Running Tests

-   **Quick Sanity Check** (6 tests, ~2-3 minutes)
    ```bash
    python backend/tests/run_evaluation.py --quick
    ```

-   **Full Exhaustive Test** (52 tests, ~20-30 minutes)
    ```bash
    python backend/tests/run_evaluation.py --full
    ```

-   **Single Query Test**
    ```bash
    python backend/tests/run_evaluation.py --query "Your custom query" --verbose
    ```

---

## Roadmap

-   **v0.3 - Persistent Memory & Multi-Tenancy**: PostgreSQL/MongoDB for conversation persistence, user authentication, and team workspaces.
-   **v0.4 - Human-in-the-Loop & Analytics**: User feedback integration, metrics dashboard, and A/B testing.
-   **v0.5 - Advanced RAG & Caching**: Hybrid search, re-ranking, query expansion, and semantic caching.

---

## Tech Stack

-   **Backend**: FastAPI, Claude AI, ChromaDB
-   **Frontend**: React, Axios, Nginx
-   **Infrastructure**: Docker, Docker Compose

---

## Contributing

Contributions are welcome! Please fork the repository, create a feature branch, and open a pull request.

---

## License

This project is licensed under the MIT License.
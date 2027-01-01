# DocQuery

A modular Retrieval-Augmented Generation (RAG) application for document-grounded question answering, semantic retrieval, and retrieval strategy experimentation.

DocQuery combines vector search with large language models to generate contextual answers supported by source citations. Its modular architecture enables independent improvements to document processing, retrieval strategies, and generation providers.

## Features

- Text and Markdown document ingestion
- Structure-aware chunking and batched embedding generation
- Semantic search using PostgreSQL and pgvector
- Context-grounded answers with inline source citations
- Markdown-formatted chat responses
- Retrieved passage inspection and similarity scores
- Document management with cascading deletion
- Configurable generation models and temperature
- Optional conversational memory with query rewriting
- Token usage and response latency tracking
- Extensible generation provider architecture
- Automated core functionality tests

## Technology Stack

| Component | Technology |
| --- | --- |
| Programming Language | Python |
| User Interface | Streamlit |
| Database | Supabase PostgreSQL |
| Vector Search | pgvector |
| Embedding Model | Gemini Embedding 2 |
| Generation Provider | Google Gemini |
| Database Client | Supabase Python SDK |
| Configuration | python-dotenv |
| Testing | unittest |

## Architecture

```mermaid
flowchart TD
    UI[Streamlit Interface]

    UI --> DS[Document Service]
    DS --> CH[Document Chunking]
    CH --> EMB[Embedding Service]
    EMB --> DB[(PostgreSQL + pgvector)]

    UI --> RAG[RAG Service]
    RAG --> RET[Retrieval Service]
    RET --> EMB
    RET --> DB
    DB --> RET

    RET --> CTX[Context Construction]
    CTX --> GEN[Generation Provider]
    GEN --> LLM[Gemini API]
    LLM --> UI
```

### Document Ingestion

1. Validate and extract text from uploaded documents.
2. Divide documents into overlapping, heading-aware chunks.
3. Generate embeddings in batches.
4. Store document metadata, chunk content, and embeddings in PostgreSQL.

### Question Answering

1. Receive the user's question.
2. Optionally rewrite follow-up questions using conversation history.
3. Generate a query embedding.
4. Retrieve relevant chunks using cosine similarity.
5. Construct a numbered context from retrieved passages.
6. Generate a grounded answer using the selected language model.
7. Return the answer, references, token usage, and retrieval diagnostics.

## Project Structure

```text
DocQuery/
├── app.py
├── config.py
│
├── core/
│   ├── chunking.py
│   ├── embeddings.py
│   ├── prompts.py
│   ├── rag.py
│   ├── runtime.py
│   └── errors.py
│
├── services/
│   ├── database.py
│   ├── documents.py
│   └── retrieval.py
│
├── providers/
│   ├── base.py
│   ├── gemini.py
│   └── registry.py
│
├── scripts/
│   └── embed_demo.py
│
├── supabase/
│   ├── migrations/
│   └── README.md
│
├── tests/
│   └── test_core.py
│
├── .streamlit/
│   └── config.toml
├── .env.example
├── requirements.txt
└── README.md
```

### Module Responsibilities

| Module | Responsibility |
| --- | --- |
| `app.py` | Streamlit interface and session management |
| `config.py` | Environment variables and application configuration |
| `core/chunking.py` | Document segmentation |
| `core/embeddings.py` | Embedding generation and validation |
| `core/prompts.py` | Prompt construction and citation processing |
| `core/rag.py` | RAG pipeline orchestration |
| `services/database.py` | Database communication |
| `services/documents.py` | Document lifecycle management |
| `services/retrieval.py` | Semantic retrieval |
| `providers/` | Model-specific generation implementations |

## Getting Started

### Prerequisites

- Python 3.10+
- Supabase project
- Gemini API key

### Installation

Create a virtual environment:

```bash
python -m venv .venv
```

Activate the environment:

```powershell
# Windows
.\.venv\Scripts\Activate.ps1
```

```bash
# macOS / Linux
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

### Environment Configuration

Create a `.env` file using `.env.example` as a template.

```env
SUPABASE_URL=https://PROJECT_REF.supabase.co
SUPABASE_SECRET_KEY=sb_secret_...
GEMINI_API_KEY=your_api_key
ENABLE_DOCUMENT_DELETION=false
```

| Variable | Description |
| --- | --- |
| `SUPABASE_URL` | Supabase project URL |
| `SUPABASE_SECRET_KEY` | Server-side database credential |
| `GEMINI_API_KEY` | Gemini API credential |
| `ENABLE_DOCUMENT_DELETION` | Enables confirmed document deletion |

Credentials must remain server-side and must not be committed to version control.

### Database Setup

Database schema and migration instructions are available in the [database documentation](supabase/README.md).

### Run the Application

```bash
python -m streamlit run app.py
```

The application is available at:

http://localhost:8501

## Retrieval Configuration

| Parameter | Default Value |
| --- | --- |
| Embedding Model | `gemini-embedding-2` |
| Embedding Dimensions | 768 |
| Chunk Size | 1000 characters |
| Chunk Overlap | 150 characters |
| Embedding Batch Size | 32 |
| Retrieval Strategy | Dense semantic search |
| Similarity Metric | Cosine similarity |
| Similarity Threshold | 0.6 |
| Top K | 5 |
| Default Generation Model | `gemini-3.5-flash-lite` |
| Maximum Output Tokens | 1024 |
| Conversation Memory | Disabled |

Core retrieval settings are centralized in `config.py`.

## Model Provider Architecture

Generation providers implement a common interface that standardizes answer generation and usage metadata.

```text
GenerationProvider
        |
        +-- GeminiProvider
        |
        +-- Future Providers
```

The provider registry enables additional generation providers to be integrated independently of the RAG pipeline.

Embedding and generation models are decoupled, allowing the generation provider to change without regenerating existing document embeddings.

## Observability

DocQuery exposes retrieval and generation diagnostics, including:

- Retrieved document passages
- Cosine similarity scores
- Source citation indices
- Generation input and output tokens
- Query rewriting usage
- Embedding latency
- Database retrieval latency
- Generation latency
- Total response time

These diagnostics provide a foundation for comparative retrieval and generation experiments. Token statistics currently exclude embedding API usage.

## Testing

Run the offline test suite:

```bash
python -m unittest discover -s tests -v
```

The test suite covers:

- Chunking behavior
- Embedding validation
- Retrieval configuration
- Citation processing
- Document ingestion
- Document deletion safeguards
- Conversation-aware query rewriting
- Generation provider integration with mocked responses

Live integration tests require valid database and model-provider credentials.

## Current Limitations

- Single-pass dense semantic retrieval.
- Fixed similarity threshold and retrieval result limit.
- Limited evidence coverage for complex multi-document questions.
- Text and Markdown document support only.
- Document ingestion is not yet fully transactional.
- Citation index validation does not guarantee factual citation correctness.
- Single-user local execution without multi-tenant authentication.

The application uses a server-side administrative database credential and is intended for private local use. Public deployment requires authentication, authorization, Row Level Security, and rate limiting.

## Roadmap

- Hybrid retrieval using lexical and semantic search
- Reciprocal Rank Fusion
- Query decomposition
- Retrieval reranking
- Alternative chunking strategies
- Retrieval benchmarking and evaluation metrics
- Additional generation providers
- Adaptive retrieval strategy selection
- Authentication and document-level access control

## Database Documentation

For database architecture, migrations, vector search, and security details, refer to the [Supabase documentation](supabase/README.md).
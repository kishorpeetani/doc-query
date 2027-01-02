# DocQuery

DocQuery is a modular Retrieval-Augmented Generation (RAG) application for document-grounded question answering, semantic retrieval, and retrieval strategy evaluation.

It combines vector similarity search with large language models to generate contextual answers supported by source citations. Its modular architecture allows independent experimentation with document processing, retrieval strategies, and generation providers.

The evaluation framework supports reproducible benchmarking and model comparisons using identical retrieved contexts.

## Features

- Text and Markdown document ingestion
- Structure-aware chunking and batched embedding generation
- Semantic search using PostgreSQL and pgvector
- Multi-provider LLM support with Google Gemini and Groq
- Context-grounded answers with inline source citations
- Markdown-formatted chat responses
- Retrieved passage inspection and similarity scores
- Document management with cascading deletion
- Configurable generation models and temperature
- Optional conversational memory with query rewriting
- Token usage and response latency tracking
- Retrieval and generation evaluation framework
- Context replay for controlled model comparisons
- Automated core functionality tests

## Technology Stack

| Component | Technology |
| --- | --- |
| Programming Language | Python |
| User Interface | Streamlit |
| Database | Supabase PostgreSQL |
| Vector Search | pgvector |
| Embedding Model | Gemini Embedding 2 |
| Generation Providers | Google Gemini, Groq |
| Database Client | Supabase Python SDK |
| Configuration | python-dotenv |
| Evaluation | Custom Python evaluation framework |
| Testing | unittest |

## Evaluation

DocQuery includes an evaluation framework for measuring retrieval effectiveness, answer correctness, citation support, and generation performance across different language models.

### Benchmark — v1.1

| Parameter | Configuration |
| --- | --- |
| Dataset | 18 Northwind policy documents |
| Test Questions | 10 |
| Answerable Questions | 8 |
| Unanswerable Questions | 2 |
| Retrieval Strategy | Dense vector search |
| Embedding Dimensions | 768 |
| Similarity Threshold | 0.6 |
| Top-K | 5 |

The benchmark covers factual questions, semantic retrieval, error-code lookup, multi-document reasoning, complex queries, and unsupported questions.

### Retrieval Performance

| Metric | Result |
| --- | ---: |
| Evidence Coverage | 71.4% |
| Complete Retrieval Rate | 75.0% |
| Single-Document Retrieval | 100% |
| Multi-Document Retrieval | 33.3% |
| Complex Query Evidence Coverage | 54.5% |

### Model Comparison

| Metric | Gemini 3.5 Flash Lite | GPT-OSS 120B |
| --- | ---: | ---: |
| Overall Accuracy | 80% | 80% |
| Answerable Correctness | 75% | 75% |
| Semantic Citation Support | 100% | 87.5% |
| Citation Recognition | 100% | 37.5% |
| Abstention Accuracy | 100% | 100% |
| Median Generation Latency | 1,011 ms | 505 ms |
| Total Input Tokens | 5,145 | 5,213 |
| Total Output Tokens | 639 | 1,201 |
| Total Tokens | 5,784 | 6,414 |

Both models were evaluated using identical retrieved passages and prompt content to isolate differences in generation quality.

Latency and token statistics cover all ten successful questions. Token usage excludes embedding requests.

### Key Findings

- Both models correctly answered all six questions with complete retrieved evidence.
- Incomplete evidence retrieval was the primary limitation observed in multi-document questions.
- The complex query required eight distinct policy sections across six documents, exceeding the current five-chunk retrieval limit.
- GPT-OSS demonstrated lower generation latency across all ten paired requests.
- Gemini consumed fewer generation tokens and achieved higher semantic citation support.
- Differences in citation formatting exposed limitations in the application's citation parser.

The benchmark uses AI-assisted grading and one response per model per question. Results represent the current implementation and dataset rather than general model rankings.

[View the complete v1.1 evaluation report](evaluation/reports/v1.1.md)

## Architecture

```mermaid
flowchart TD
    UI[Streamlit Interface]

    UI -->|Upload Documents| DS[Document Service]
    DS --> CH[Document Chunking]
    CH --> EMB[Gemini Embedding Service]
    EMB --> DB[(PostgreSQL + pgvector)]

    UI -->|Ask Question| RAG[RAG Service]
    RAG --> QUERY[Query Processing]
    QUERY --> QE[Query Embedding]
    QE --> RET[Retrieval Service]

    DB --> RET

    RET --> CTX[Context Construction]
    CTX --> GEN{Generation Provider}

    GEN --> GEMINI[Google Gemini]
    GEN --> GROQ[Groq]

    GEMINI --> RES[Answer and Citations]
    GROQ --> RES

    RES --> UI
```

### Document Ingestion

1. Validate and extract text from uploaded documents.
2. Divide documents into overlapping, heading-aware chunks.
3. Generate vector embeddings in batches.
4. Store document metadata, chunk content, and embeddings in PostgreSQL.

### Question Answering

1. Receive the user's question.
2. Optionally rewrite follow-up questions using conversation history.
3. Generate a query embedding.
4. Retrieve relevant chunks using cosine similarity.
5. Construct a numbered context from retrieved passages.
6. Generate a grounded answer using the selected language model.
7. Return the answer, references, token usage, and retrieval diagnostics.

When no relevant passages are retrieved, the application skips answer generation and returns an insufficient-evidence response.

## Project Structure

```text
DocQuery/
├── app.py
├── config.py
├── evaluate.py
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
│   ├── groq.py
│   └── registry.py
│
├── evaluation/
│   └── reports/
│       └── v1.1.md
│
├── demo-docs/
│   └── northwind/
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
│
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

### Module Responsibilities

| Module | Responsibility |
| --- | --- |
| `app.py` | Streamlit interface and session management |
| `config.py` | Environment variables and application configuration |
| `evaluate.py` | Benchmark execution, replay, grading, and comparison |
| `core/chunking.py` | Document segmentation |
| `core/embeddings.py` | Embedding generation and validation |
| `core/prompts.py` | Prompt construction and citation processing |
| `core/rag.py` | RAG pipeline orchestration |
| `core/runtime.py` | Service initialization and dependency management |
| `core/errors.py` | Application and provider error handling |
| `services/database.py` | Database communication |
| `services/documents.py` | Document lifecycle management |
| `services/retrieval.py` | Semantic retrieval |
| `providers/` | Model-specific generation implementations |
| `evaluation/` | Versioned benchmark reports |
| `demo-docs/` | Evaluation dataset |

## Getting Started

### Prerequisites

- Python 3.10+
- Supabase project with pgvector enabled
- Gemini API key
- Groq API key (optional)

### Installation

Create a virtual environment.

```bash
python -m venv .venv
```

Activate the virtual environment.

**Windows PowerShell**

```powershell
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux**

```bash
source .venv/bin/activate
```

Install dependencies.

```bash
python -m pip install -r requirements.txt
```

### Environment Configuration

Create a `.env` file using `.env.example` as a template.

```env
SUPABASE_URL=https://PROJECT_REF.supabase.co
SUPABASE_SECRET_KEY=sb_secret_...
GEMINI_API_KEY=your_gemini_api_key
GROQ_API_KEY=
ENABLE_DOCUMENT_DELETION=false
```

| Variable | Required | Description |
| --- | --- | --- |
| `SUPABASE_URL` | Yes | Supabase project URL |
| `SUPABASE_SECRET_KEY` | Yes | Server-side database credential |
| `GEMINI_API_KEY` | Yes | Embedding and Gemini generation credential |
| `GROQ_API_KEY` | No | Enables Groq generation models |
| `ENABLE_DOCUMENT_DELETION` | No | Enables confirmed document deletion |

Gemini remains responsible for embedding generation regardless of the selected answer generation provider.

Credentials must remain server-side and must not be committed to version control.

### Database Setup

The application requires the following database components:

- pgvector extension
- `documents` table
- `document_chunks` table
- `match_chunks` similarity search function

Database schema, migrations, and configuration instructions are available in the [database documentation](supabase/README.md).

### Run the Application

```bash
python -m streamlit run app.py
```

Open [http://localhost:8501](http://localhost:8501) in a browser.

### Usage

1. Upload one or more Text or Markdown documents.
2. Index the uploaded documents.
3. Select a generation provider and model.
4. Ask a question about the indexed documents.
5. Inspect the generated answer, citations, retrieved passages, and performance diagnostics.

## Retrieval Configuration

| Parameter | Default Value |
| --- | --- |
| Embedding Model | `gemini-embedding-2` |
| Embedding Dimensions | 768 |
| Chunk Size | 1,000 characters |
| Chunk Overlap | 150 characters |
| Embedding Batch Size | 32 |
| Retrieval Strategy | Dense semantic search |
| Similarity Metric | Cosine similarity |
| Similarity Threshold | 0.6 |
| Top-K | 5 |
| Default Generation Model | `gemini-3.5-flash-lite` |
| Maximum Output Tokens | 1,024 |
| Conversation Memory | Disabled |
| Document Deletion | Disabled |

Core retrieval settings are centralized in `config.py`.

## Model Provider Architecture

Generation providers implement a common interface that standardizes answer generation and usage metadata.

```text
GenerationProvider
│
├── GeminiProvider
│   └── Google Gemini API
│
└── GroqProvider
    └── Groq Chat Completions API
```

### Configured Models

| Provider | Model |
| --- | --- |
| Gemini | `gemini-3.5-flash-lite` |
| Gemini | `gemini-3.8-flash` |
| Groq | `openai/gpt-oss-20b` |
| Groq | `openai/gpt-oss-120b` |
| Groq | `qwen/qwen3.8-27b` |

Model availability depends on provider access and API limits.

The provider registry enables additional generation providers to be integrated independently of the RAG pipeline.

Embedding and generation models are decoupled, allowing the generation provider to change without regenerating existing document embeddings.

## Evaluation Framework

The evaluation framework supports controlled experiments across generation models and retrieval configurations.

### Evaluation Pipeline

```mermaid
flowchart TD
    DS[Evaluation Dataset] --> Q[Benchmark Questions]
    Q --> RET[Retrieval Pipeline]
    RET --> CTX[Retrieved Context]

    CTX --> G1[Gemini]
    CTX --> G2[GPT-OSS]

    G1 --> RESULTS[Generated Responses]
    G2 --> RESULTS

    RESULTS --> REVIEW[Answer and Citation Review]
    REVIEW --> METRICS[Evaluation Metrics]
    METRICS --> REPORT[Comparison Report]
```

### Evaluation Metrics

| Metric | Description |
| --- | --- |
| Evidence Coverage | Proportion of expected evidence excerpts retrieved |
| Complete Retrieval Rate | Proportion of answerable questions with all required evidence |
| Answer Correctness | Proportion of complete and factually correct answers |
| Semantic Citation Support | Proportion of answers whose factual claims are supported by cited passages |
| Citation Recognition | Proportion of answers containing application-recognized references |
| Abstention Accuracy | Proportion of unsupported questions correctly declined |
| Generation Latency | Time spent generating model responses |
| Token Usage | Provider-reported input and output token consumption |

Evidence coverage uses normalized excerpt matching and is distinct from conventional Recall@K.

### Running a Baseline Evaluation

Index the documents from `demo-docs/northwind/` before running the benchmark.

```bash
python evaluate.py run baseline --provider gemini --model gemini-3.5-flash-lite
```

Evaluation results are stored locally in `.eval-results/`.

### Comparing Generation Models

Replay the baseline's retrieved context using another generation model.

```bash
python evaluate.py run groq120 --provider groq --model openai/gpt-oss-120b --replay baseline
```

Replay mode reuses the original retrieved passages, avoiding additional embedding and retrieval operations during model comparison.

### Reviewing Responses

```bash
python evaluate.py review baseline
python evaluate.py review groq120
```

The review process evaluates answer correctness and citation support against expected evidence.

### Comparing Results

```bash
python evaluate.py compare baseline groq120
```

### Comparing Retrieval Strategies

For retrieval experiments, keep the evaluation dataset and generation model fixed while modifying the retrieval configuration.

Run a fresh evaluation without replay mode.

```bash
python evaluate.py run candidate --provider gemini --model gemini-3.5-flash-lite
python evaluate.py review candidate
python evaluate.py compare baseline candidate
```

Raw evaluation files are excluded from version control because they contain retrieved document content and generated responses.

### Evaluation Reports

| Version | Description | Report |
| --- | --- | --- |
| v1.1 | Dense retrieval and multi-model generation benchmark | [View report](evaluation/reports/v1.1.md) |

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

These diagnostics support comparative retrieval and generation experiments.

Token statistics currently exclude embedding API usage.

## Testing

Run the offline test suite.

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

## Security and Privacy

DocQuery is designed for private, single-user execution.

- API credentials are loaded through environment variables.
- Database credentials remain within the Python application.
- Document deletion requires explicit configuration and confirmation.
- Document content is processed by external embedding services.
- Retrieved passages are sent to the selected generation provider.
- Raw evaluation results should remain excluded from version control.

Public deployment requires authentication, authorization, document-level access control, appropriate Row Level Security policies, and rate limiting.

## Current Limitations

- Single-pass dense semantic retrieval.
- Fixed similarity threshold and retrieval result limit.
- Limited evidence coverage for complex multi-document questions.
- Standalone metadata chunks can occupy retrieval slots.
- Citation parsing supports a limited range of reference formats.
- Citation index validation does not guarantee factual citation correctness.
- Text and Markdown document support only.
- Document ingestion is not fully transactional.
- Evaluation currently uses a small benchmark dataset.
- Single-user execution without multi-tenant authentication.

## Roadmap

### Retrieval Optimization

- Retrieval depth and similarity threshold experiments
- Metadata-aware chunking
- Alternative chunking strategies
- Hybrid lexical and semantic retrieval
- Reciprocal Rank Fusion
- Retrieval reranking
- Multi-query decomposition
- Adaptive retrieval strategy selection

### Evaluation

- Expanded benchmark datasets
- Fact-level answer evaluation
- Automated faithfulness assessment
- Precision@K and Recall@K
- Mean Reciprocal Rank (MRR)
- Normalized Discounted Cumulative Gain (NDCG)
- Cross-version performance comparison

### Application Improvements

- Extended citation format support
- Additional document formats
- Transactional document ingestion
- Additional generation providers
- Authentication and document-level access control

## Database Documentation

For database architecture, migrations, vector search, and security configuration, refer to the [Supabase documentation](supabase/README.md).
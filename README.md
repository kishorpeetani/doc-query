# DocQuery — Basic RAG (v1)

A document question-answering application built with Retrieval-Augmented Generation (RAG). Upload text documents, ask questions in natural language, and receive answers grounded in retrieved document chunks with source citations.

This version is the baseline for experimenting with and evaluating different retrieval strategies in future versions.

## Features

- Upload plain-text (`.txt`) and Markdown (`.md`) documents.
- View uploaded documents and their chunk counts.
- Ask questions through a responsive chat interface.
- Retrieve relevant passages using vector similarity search.
- Generate contextual answers with inline citations and source excerpts.
- Support light and dark themes.

## Tech stack

| Layer | Technology |
| --- | --- |
| Frontend | React, TypeScript, Vite |
| Styling | Tailwind CSS |
| Backend | Supabase Edge Functions (Deno, TypeScript) |
| Database | PostgreSQL, pgvector |
| Embeddings | Gemini Embedding 2 — 768 dimensions |
| Answer generation | Gemini Flash-Lite |
| Database versioning | Supabase CLI and SQL migrations |

## Architecture

```mermaid
flowchart TD
    U[User] --> UI[React frontend]
    UI -->|Upload document| I[Ingest Edge Function]
    I --> C[Chunk text]
    C --> E[Gemini embeddings]
    E --> DB[(PostgreSQL + pgvector)]
    UI -->|Ask question| Q[Chat Edge Function]
    Q --> QE[Embed question]
    QE --> R[Semantic search: match_chunks]
    DB --> R
    R --> CT[Numbered context]
    CT --> G[Gemini answer generation]
    G --> UI
```

### Document ingestion

1. The frontend reads the selected text file and sends its title and content to the `ingest` Edge Function.
2. The function splits the text into chunks and generates embeddings.
3. Document metadata, chunk content and embeddings are stored in Supabase.

### Question answering

1. The frontend sends the question to the `chat` Edge Function.
2. Gemini converts the question into a 768-dimensional embedding.
3. PostgreSQL retrieves up to five chunks using cosine similarity and a similarity threshold of 0.6.
4. The retrieved chunks are numbered and included in the generation prompt.
5. Gemini returns an answer with citations to the retrieved context.

The model is instructed to say when the supplied context does not contain an answer. This instruction is not a guarantee of factual correctness or complete retrieval.

## Project structure

```text
.
├── src/                  # React frontend
│   ├── components/        # Document and chat UI
│   ├── api.ts             # Supabase API calls
│   ├── App.tsx
│   └── index.css          # Theme and global styles
├── supabase/
│   ├── functions/         # embed, ingest and chat
│   ├── migrations/        # Database schema and retrieval SQL
│   └── README.md          # Backend documentation
├── package.json
└── README.md
```

## Getting started

### Prerequisites

- Node.js and npm
- A Supabase project
- A Gemini API key
- Supabase CLI (run through `npx`)

### 1. Install dependencies

From the repository root:

```bash
npm install
```

### 2. Configure the backend

Follow the [Supabase setup guide](supabase/README.md) to link a Supabase project, apply migrations, configure the Gemini API secret and deploy the Edge Functions.

### 3. Configure the frontend

Create a `.env.local` file in the project root:

```dotenv
VITE_SUPABASE_URL=https://YOUR_PROJECT_REF.supabase.co
VITE_SUPABASE_PUBLISHABLE_KEY=YOUR_SUPABASE_PUBLISHABLE_KEY
```

Use the project URL and publishable key from the Supabase dashboard. Never put the Gemini API key or a Supabase secret/service-role key in a `VITE_*` variable or commit a file containing secrets.

### 4. Run the application

```bash
npm run dev
```

Open the local URL printed by Vite.

To generate a production frontend build:

```bash
npm run build
```

## Usage

1. Upload a Markdown or plain-text document.
2. Confirm that the document appears in the list with a nonzero chunk count.
3. Ask a question that the uploaded document can answer.
4. Inspect the returned answer and source excerpts.
5. Try an unrelated question to check how the system handles missing information.

## Baseline evaluation

The application was manually tested with a collection of 18 company policy documents. Simple questions worked, while a complex question combining travel, reimbursement, remote work, IT support and security policies retrieved only part of the required evidence.

This is an important baseline limitation: a single semantic search with a global top-five result limit can miss relevant evidence across multiple documents, even when that evidence exists in the database.

An automated evaluation suite and quantitative retrieval benchmarks are not yet implemented.

## Current limitations

- A single dense-vector retrieval pass; no keyword or hybrid retrieval.
- Fixed similarity threshold and top-k.
- No query decomposition, reranking or multi-step retrieval.
- Plain-text and Markdown ingestion; no PDF or DOCX parsing.
- No production-ready user authentication, per-user document isolation or rate limiting.
- Answers depend on the quality and coverage of the retrieved context.

## Versioning and roadmap

| Branch | Description |
| --- | --- |
| `v1-basic-rag` | Current baseline: document ingestion, semantic retrieval and answer generation |
Future improvements will be evaluated against the baseline using the same test documents and questions, including retrieval recall, ranking quality, answer correctness and latency.

Git branches preserve source code, not the deployed Supabase state. Use isolated Supabase projects or carefully redeploy compatible backend versions when comparing branches.

## Backend documentation

See [supabase/README.md](supabase/README.md) for database tables, migrations, function contracts, retrieval parameters and deployment instructions.
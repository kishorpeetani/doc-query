# DocQuery — Database Layer

The database layer manages persistent document storage, embedding vectors, and semantic retrieval using Supabase PostgreSQL and pgvector.

Application orchestration, document processing, embedding generation, and answer generation are handled by Python services.

## Database Architecture

```mermaid
erDiagram
    DOCUMENTS ||--o{ DOCUMENT_CHUNKS : contains

    DOCUMENTS {
        bigint id PK
        text title
        timestamptz created_at
    }

    DOCUMENT_CHUNKS {
        bigint id PK
        bigint document_id FK
        int chunk_index
        text content
        vector embedding
    }

    DEMO_QUERIES {
        text q PK
        vector embedding
    }
```

## Database Schema

### Documents

Stores metadata for indexed documents.

| Column | Type | Description |
| --- | --- | --- |
| `id` | bigint | Primary key |
| `title` | text | Document title |
| `created_at` | timestamptz | Creation timestamp |

### Document Chunks

Stores document passages and their corresponding embedding vectors.

| Column | Type | Description |
| --- | --- | --- |
| `id` | bigint | Primary key |
| `document_id` | bigint | Reference to the parent document |
| `chunk_index` | integer | Chunk position within the document |
| `content` | text | Chunk text |
| `embedding` | vector(768) | Semantic embedding |

The foreign key uses `ON DELETE CASCADE`, ensuring that associated chunks and embeddings are automatically removed when a document is deleted.

### Demo Queries

Stores query embeddings for development and retrieval diagnostics.

| Column | Type | Description |
| --- | --- | --- |
| `q` | text | Primary key and query text |
| `embedding` | vector(768) | Query embedding |

This table is not required for the normal RAG pipeline.

## Vector Search

The database uses the pgvector extension to store and compare high-dimensional embedding vectors.

### Configuration

| Parameter | Value |
| --- | --- |
| Embedding Model | `gemini-embedding-2` |
| Vector Dimensions | 768 |
| Similarity Metric | Cosine similarity |
| Default Threshold | 0.6 |
| Default Top K | 5 |

### Cosine Similarity

pgvector provides the cosine distance operator:

```sql
embedding <=> query_embedding
```

Cosine similarity is calculated as:

```sql
1 - (embedding <=> query_embedding)
```

Higher similarity values generally represent greater semantic relevance.

## Retrieval Function

The `match_chunks` PostgreSQL function performs semantic retrieval against stored document embeddings.

### Parameters

| Parameter | Type | Description |
| --- | --- | --- |
| `query_embedding` | vector(768) | Embedded user query |
| `match_threshold` | double precision | Similarity threshold |
| `match_count` | integer | Maximum number of results |

### Retrieval Process

1. Compare the query vector with stored document vectors.
2. Filter candidates using the similarity threshold.
3. Rank matching chunks by cosine distance.
4. Join document metadata to retrieve source titles.
5. Return the highest-ranked matching passages.

Result ordering is preserved during context construction so that citation numbers correspond to the correct retrieved passages.

## Database Operations

Database communication is centralized in `services/database.py`.

| Method | Description |
| --- | --- |
| `list_documents()` | Retrieve document metadata and chunk counts |
| `create_document()` | Insert document metadata |
| `insert_chunks()` | Bulk-insert document chunks and embeddings |
| `delete_document()` | Delete a document and its associated chunks |
| `match_chunks()` | Execute semantic retrieval |
| `save_demo_query()` | Store or update a test query embedding |

## Database Migrations

Database schema changes are version-controlled using SQL migrations.

```text
supabase/
├── migrations/
└── README.md
```

### Configure the Supabase CLI

```bash
supabase login
supabase link --project-ref PROJECT_REF
```

### Apply Migrations

Preview pending migrations:

```bash
supabase db push --remote --dry-run
```

Apply pending migrations:

```bash
supabase db push --remote
```

Migrations must be applied to the intended database environment. Existing schemas created manually must be reconciled with migration history before deployment.

## Retrieval Debugging

The query embedding utility can be used to store test embeddings:

```bash
python -m scripts.embed_demo "What is the travel policy?"
```

Execute a semantic search using the saved query embedding:

```sql
select *
from public.match_chunks(
    (
        select embedding
        from public.demo_queries
        where q = 'What is the travel policy?'
    ),
    0.6,
    5
);
```

This allows retrieval rankings, similarity scores, and chunk contents to be inspected independently of answer generation.

## Data Integrity

- Document and query embeddings must use compatible embedding models and dimensions.
- Embeddings are validated before database insertion.
- Chunk positions are preserved for retrieval inspection and future context expansion.
- Document deletion uses primary-key filtering and cascading foreign keys.
- Parent document creation and bulk chunk insertion are separate operations; fully transactional ingestion is a planned improvement.

## Security

The current application is designed for private, single-user local execution.

Database credentials are loaded from environment variables and used exclusively by the server-side Python process.

The administrative Supabase secret key bypasses Row Level Security and must not be exposed to browsers, untrusted users, or source control.

A multi-user deployment requires:

- User authentication
- Document ownership
- Row Level Security policies
- User-scoped retrieval and document management
- Least-privilege database permissions
- Request rate limiting
- Restricted anonymous access

## Planned Database Improvements

- Full-text search and hybrid retrieval
- Retrieval index optimization
- HNSW indexing and performance evaluation
- Transactional document ingestion
- Document ownership and access control

## Application Documentation

Refer to the [project README](../README.md) for application architecture, installation, configuration, testing, and the development roadmap.
# Supabase Backend — Basic RAG (v1)

The backend manages document ingestion, embedding generation, vector retrieval and grounded answer generation using Supabase Edge Functions, PostgreSQL and pgvector.

## Structure

```text
supabase/
├── functions/
│   ├── embed/
│   │   └── index.ts
│   ├── ingest/
│   │   └── index.ts
│   └── chat/
│       └── index.ts
├── migrations/
└── README.md
```

Keep database changes in SQL migrations and Edge Function source code in Git so the backend can be reproduced from the repository.

## Database

The `vector` extension provides pgvector's vector data type and similarity operators. The embedding dimension must match the model output: **768**.

When pgvector is installed in the `extensions` schema, use the schema-qualified type `extensions.vector(768)` in migrations. If needed, a migration can enable the extension:

```sql
create extension if not exists vector with schema extensions;
```

If the extension already exists, check which schema it is installed in.

### Tables

| Table | Purpose |
| --- | --- |
| `documents` | Document metadata: ID, title and creation timestamp |
| `document_chunks` | Chunk index, text, embedding and reference to its parent document |
| `demo_queries` | Saved test questions and their embeddings for SQL retrieval experiments |

`document_chunks.document_id` references `documents.id` with cascading deletion. Embeddings are stored as 768-dimensional vectors. The `demo_queries` table uses the question text as its primary key, allowing a repeated question to update its stored embedding.

The `demo_queries` table is a development/testing aid, not a requirement of normal RAG inference.

### Retrieval function: `match_chunks`

A PostgreSQL RPC function searches chunk embeddings using cosine distance and returns matching content, document titles and similarity scores.

```text
cosine similarity = 1 - cosine distance
```

The pgvector cosine distance operator is `<=>`. Candidates must pass the similarity threshold and are ordered by distance, with the closest chunks returned first. The retrieval function joins the document table to include titles in source citations.

| Parameter | v1 value |
| --- | --- |
| Embedding model | `gemini-embedding-2` |
| Embedding dimensions | 768 |
| Retrieval method | Dense vector similarity |
| Similarity metric | Cosine |
| `match_threshold` | 0.6 |
| `match_count` (top-k) | 5 |

The baseline does not use hybrid search, reranking or an approximate nearest-neighbor index.

## Edge Functions

The functions use the Google Gen AI SDK to communicate with Gemini. API credentials are read from Supabase secrets rather than the frontend.

### `embed` — development utility

Produces an embedding for a test string and upserts it into `demo_queries` for later inspection in the SQL Editor.

Request:

```json
{
  "input": "What is the hotel reimbursement limit?"
}
```

Response shape:

```ts
{
  embedding: number[] // 768 values
}
```

The main application does not need to invoke this endpoint. Both ingestion and chat generate their own embeddings.

### `ingest` — index a document

Request:

```json
{
  "title": "travel-policy.md",
  "content": "The nightly hotel reimbursement limit is $180."
}
```

Processing:

1. Insert the document metadata.
2. Split the document content into smaller chunks, respecting Markdown sections where possible.
3. Embed the chunks in batches using Gemini.
4. Store the chunk content, position, document ID and embedding.

The endpoint returns the inserted document information and chunk count. It accepts text supplied by the frontend, not binary PDF or DOCX files.

### `chat` — retrieve and answer

Request:

```json
{
  "question": "What is the hotel reimbursement limit?"
}
```

Processing:

1. **Retrieve:** Generate the question embedding and call `match_chunks` with `match_threshold: 0.6` and `match_count: 5`.
2. **Augment:** Format the retrieved passages as numbered context, including document titles.
3. **Generate:** Pass the context and original question to Gemini (`gemini-3.5-flash-lite`, up to 1024 output tokens).
4. Return the generated answer together with the retrieved sources, preserving their order for citations.

Response shape:

```ts
{
  answer: string;
  sources: {
    title: string;
    content: string;
    similarity: number;
  }[];
}
```

The system prompt instructs the model to answer using only the supplied context, cite sources like `[1]`, and acknowledge unavailable information instead of guessing.

## Setup and deployment

Run the following commands from the repository root. These instructions assume a new or compatible hosted Supabase project and the repository's existing configuration and migrations.

### 1. Authenticate and link

```bash
npx supabase login
npx supabase link --project-ref YOUR_PROJECT_REF
```

### 2. Apply migrations

Inspect the migration changes before applying them remotely:

```bash
npx supabase db push --remote --dry-run
npx supabase db push --remote
```

If tables or functions were previously created manually through the SQL Editor, reconcile them with the migration history before pushing. Do not reset a database containing data you need.

### 3. Configure the API secret

In the Supabase dashboard, open **Edge Functions → Secrets** and set:

```text
GEMINI_API_KEY=YOUR_GEMINI_API_KEY
```

The key must stay server-side. Do not commit it or include it in the frontend environment.

The functions use the project's publishable-key authentication mode. Ensure their gateway configuration is compatible with `withSupabase({ auth: 'publishable' })` (the tutorial disables gateway JWT verification for these functions). This mode does not establish a signed-in user's identity.

### 4. Deploy Edge Functions

```bash
npx supabase functions deploy embed --use-api
npx supabase functions deploy ingest --use-api
npx supabase functions deploy chat --use-api
```

The API deployment route is intended for a hosted-first workflow without local Docker.

### 5. Verify

- Upload a small text document through the frontend.
- Check that rows appear in `documents` and `document_chunks`.
- Ask a question whose answer is in the document.
- Check the returned sources and similarity scores.
- Ask an unrelated question and inspect the fallback response.

For SQL-only retrieval testing, call the `embed` function first to save an example query in `demo_queries`, then run:

```sql
select *
from public.match_chunks(
  (select embedding from public.demo_queries
   where q = 'What is the hotel reimbursement limit?'),
  0.6,
  5
);
```

Use the exact question that was saved by the `embed` endpoint.

## Permissions and security

The tutorial baseline supports anonymous access using a Supabase publishable key and the required database grants. Table grants and row-level security are different: a grant alone does not override an RLS policy.

This version is intended for development and controlled testing with non-sensitive documents. Before exposing it publicly:

- Add authentication and document ownership.
- Enable and enforce appropriate RLS policies.
- Restrict access to development-only endpoints, including `embed`.
- Add upload and request validation, rate limits and abuse protection.
- Treat retrieved text as untrusted input and test for prompt injection.
- Remember that document text and questions are sent to Gemini for embeddings or generation.

Document ingestion should also be made robust against partial failures: inserting the parent document before chunk storage can leave an incomplete record if embedding generation or chunk insertion fails.

## Retrieval limitations

The current architecture embeds the entire question once and retrieves a single global set of up to five passages. It can retrieve from different documents, but does not ensure that every part of a multi-topic question is covered.

The next retrieval experiments should measure which expected passages are missing before changing parameters or adding complexity. Keep the test documents, questions and evaluation criteria consistent when comparing strategies.

## Git and deployed versions

- Store schema changes as migrations and function changes as source code.
- Use a new migration for later schema changes rather than rewriting an already-applied migration.
- Keep `v1-basic-rag` as the baseline before experimenting with other retrieval methods.
- Switching Git branches does not switch the remote Supabase database or deployed functions. Deploy each version to an appropriate environment for reproducible comparisons.

See the [root README](../README.md) for application setup and frontend usage.
create extension if not exists vector
with schema extensions;

create table documents(
    id bigserial primary key,
    title text not null,
    created_at timestamptz default now() 
);

create table document_chunks (
    id bigserial primary key,
    document_id bigint not null references documents on delete cascade,
    chunk_index int not null,
    content text not null,
    embedding extensions.vector(768)
);
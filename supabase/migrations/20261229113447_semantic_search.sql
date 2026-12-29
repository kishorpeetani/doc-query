create or replace function public.match_chunks(
    query_embedding extensions.vector(768),
    match_threshold double precision default 0.6,
    match_count integer default 5
)
returns table (
    id bigint,
    document_id bigint,
    title text,
    content text,
    similarity double precision
)
language sql
stable
security invoker
set search_path = public, extensions
as $$
    select
        c.id,
        c.document_id,
        d.title,
        c.content,
        1 - (c.embedding <=> query_embedding) as similarity
    from public.document_chunks c
    join public.documents d on d.id = c.document_id
    where
        1 - (c.embedding <=> query_embedding) > match_threshold
    order by c.embedding <=> query_embedding
    limit match_count;
$$;

grant execute on function public.match_chunks(
    extensions.vector,
    double precision,
    integer
) to anon;
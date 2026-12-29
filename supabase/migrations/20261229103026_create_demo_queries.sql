create table public.demo_queries (
    q text primary key,
    embedding extensions.vector(768)
);

grant select, insert, update
on demo_queries to anon;
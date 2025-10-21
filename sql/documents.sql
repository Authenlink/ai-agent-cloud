-- Activez l'extension pgvector pour travailler avec des vecteurs intégrés.
CREATE EXTENSION IF NOT EXISTS vector;

-- Créez un tableau pour stocker vos documents
CREATE TABLE IF NOT EXISTS documents (
  id bigserial primary key,
  content text, -- correspond au Document.pageContent
  metadata jsonb, -- correspond aux Document.metadata
  embedding vector(1536) -- 1536 fonctionne pour les intégrations OpenAI, modifiez si nécessaire, par exemple 768 pour nomic-embed-text (Ollama)
);

-- Create a function to search for documents
CREATE OR REPLACE FUNCTION match_documents (
  query_embedding vector(1536), -- 1536 fonctionne pour les intégrations OpenAI, modifiez si nécessaire, par exemple 768 pour nomic-embed-text (Ollama)
  match_count int default null,
  filter jsonb DEFAULT '{}'
) returns table (
  id bigint,
  content text,
  metadata jsonb,
  similarity float
)
language plpgsql
as $$
#variable_conflict use_column
begin
  return query
  select
    id,
    content,
    metadata,
    1 - (documents.embedding <=> query_embedding) as similarity
  from documents
  where metadata @> filter
  order by documents.embedding <=> query_embedding
  limit match_count;
end;
$$;

from app.rag import rag_query, ingest_text, retrieve_context
from app.db import create_vector_index

print("--- 1. Creating Index ---")
create_vector_index()

print("\n--- 2. Ingesting Data ---")
text = "GraphRAG combines graph databases with vector search for better context."
result = ingest_text(text)
print(f"Ingested ID: {result['doc_id']}")

print("\n--- 3. Hybrid Search ---")
query = "vector search context"
context = retrieve_context(query)
print(f"Retrieved {len(context)} items:")
for item in context:
    print(f"- {item['content'][:50]}... ({item['source']})")

print("\n--- 4. Generation ---")
answer = rag_query(query)
print(f"Answer: {answer}")

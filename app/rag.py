import re
import os
import json
from app.db import run_query
from google import genai
from google.genai import types
from dotenv import load_dotenv
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
)
from google.api_core import exceptions

load_dotenv()

# Initialize client conditionally
api_key = os.getenv("GEMINI_API_KEY")
client = None
if api_key:
    try:
        client = genai.Client(api_key=api_key)
    except Exception as e:
        print(f"Failed to initialize Gemini client: {e}")


# Retry configuration
def is_rate_limit_error(exception):
    return "429" in str(exception) or isinstance(
        exception, exceptions.ResourceExhausted
    )


# Configuration
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash-exp")


@retry(
    retry=retry_if_exception_type(
        Exception
    ),  # Broad exception catch because 429 might be wrapped
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=4, max=60),
    reraise=True,
)
def generate_with_retry(model, contents, config=None):
    if not client:
        raise ValueError("Gemini Client not initialized")
    return client.models.generate_content(model=model, contents=contents, config=config)


def extract_entities(text: str):
    try:
        if not client:
            # Fallback if no client
            return list(set(re.findall(r"\b[A-Z][a-z]+\b", text)))

        prompt = """
        Extract all significant entities (people, places, organizations, technical terms) from the text.
        If the text is in Japanese, extract Japanese entities.
        Return ONLY a JSON array of strings. 
        Example: ["Neo4j", "GraphDatabase", "API", "人工知能"]
        Do not include markdown formatting (```json ... ```). Just the raw JSON array.
        """

        response = generate_with_retry(
            model=GEMINI_MODEL,
            contents=f"{prompt}\nText: {text}",
            config=types.GenerateContentConfig(response_mime_type="application/json"),
        )
        print(f"Entity Extraction Response: {response.text}")  # Debug log

        try:
            return json.loads(response.text)
        except json.JSONDecodeError:
            # Try to clean markdown code blocks if present (despite instructions)
            clean_text = response.text.replace("```json", "").replace("```", "").strip()
            return json.loads(clean_text)
    except Exception as e:
        print(f"Gemini Error: {e}")
        # Fallback
        return list(set(re.findall(r"\b[A-Z][a-z]+\b", text)))



def embed_text(text: str):
    if not client:
        return []
    try:
        response = client.models.embed_content(
            model="text-embedding-004", contents=text
        )
        return response.embeddings[0].values
    except Exception as e:
        print(f"Embedding Error: {e}")
        return []


def ingest_text(text: str):
    # Calculate embedding
    embedding = embed_text(text)
    
    # Create Document node with embedding
    query_doc = """
    CREATE (d:Document {content: $text, id: randomUUID(), embedding: $embedding})
    RETURN d.id as id
    """
    result = run_query(query_doc, {"text": text, "embedding": embedding})
    doc_id = result[0]["id"]

    # Extract and link entities
    entities = extract_entities(text)
    for entity in entities:
        # Simple schema: Document -> MENTIONS -> Entity
        query_entity = """
        MERGE (e:Entity {name: $name})
        WITH e
        MATCH (d:Document {id: $doc_id})
        MERGE (d)-[:MENTIONS]->(e)
        """
        run_query(query_entity, {"name": entity, "doc_id": doc_id})

    return {"doc_id": doc_id, "entities": entities}


def retrieve_context(query_text: str):
    # 1. Search for entities in the query (Graph Search)
    entities = extract_entities(query_text)
    
    # 2. Vector Search
    embedding = embed_text(query_text)
    vector_results = []
    if embedding:
        cypher_vector = """
        CALL db.index.vector.queryNodes('doc_embedding', 5, $embedding)
        YIELD node, score
        RETURN node.content as content, 'Vector (Score: ' + toString(score) + ')' as source, elementId(node) as id
        """
        try:
            vector_results = run_query(cypher_vector, {"embedding": embedding})
        except Exception as e:
            print(f"Vector search warning: {e}")

    # 3. Find related documents via Graph (1-hop)
    graph_results = []
    
    if entities:
        for entity in entities:
            # Find documents mentioning these entities
            cypher = """
            MATCH (e:Entity {name: $name})<--(d:Document)
            RETURN d.content as content, 'Graph Linked to ' + $name as source, elementId(d) as id
            LIMIT 5
            """
            results = run_query(cypher, {"name": entity})
            graph_results.extend(results)
    
    # 4. Hybrid Fusion (Simple de-duplication)
    all_results = vector_results + graph_results
    unique_results = {}
    for r in all_results:
        # Use content as key for deduplication if IDs are elusive, but we fetched ID
        # Prefer graph source description if both exist? Or just keep first?
        # Let's keep first (Vector usually has high score, but Graph is explicit)
        # Vector is good for semantic, Graph for specific entities.
        # Let's prioritize Graph matches if overlap?
        key = r.get('id', r['content'])
        if key not in unique_results:
            unique_results[key] = r
            
    # If absolutely no results, fallback to text search
    if not unique_results:
         cypher = """
        MATCH (d:Document)
        WHERE d.content CONTAINS $query
        RETURN d.content as content, 'Text Match' as source
        LIMIT 5
        """
         fallback_results = run_query(cypher, {"query": query_text})
         return fallback_results

    return list(unique_results.values())


def generate_answer(query_text: str, context: list):
    if not context:
        return "グラフに関連情報が見つかりませんでした。"

    context_str = "\n".join(
        [f"- {item['content']} (Source: {item['source']})" for item in context]
    )

    prompt = f"""
    以下のコンテキストのみに基づいて、ユーザーの質問に**日本語で**答えてください。
    
    Context:
    {context_str}
    
    Question:
    {query_text}
    """

    if not client:
        return "Gemini Clientが初期化されていません。.envファイルにGEMINI_API_KEYを設定してください。"

    try:
        response = generate_with_retry(model=GEMINI_MODEL, contents=prompt)
        return response.text
    except Exception as e:
        return (
            f"回答の生成中にエラーが発生しました（レート制限の可能性があります）: {e}"
        )


def rag_query(query_text: str):
    # Wrapper for backward compatibility if needed, or Main RAG function
    context = retrieve_context(query_text)
    return generate_answer(query_text, context)

from neo4j import GraphDatabase
import os
from dotenv import load_dotenv

load_dotenv()

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "password")

driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))


def get_db():
    return driver.session()


def close_db():
    driver.close()


def run_query(query, parameters=None):
    with get_db() as session:
        result = session.run(query, parameters)
        return [record.data() for record in result]


def create_vector_index():
    query = """
    CREATE VECTOR INDEX doc_embedding IF NOT EXISTS 
    FOR (d:Document) 
    ON (d.embedding) 
    OPTIONS {indexConfig: {
      `vector.dimensions`: 768,
      `vector.similarity_function`: 'cosine'
    }}
    """
    try:
        run_query(query)
        print("Vector index 'doc_embedding' ensured.")
    except Exception as e:
        print(f"Failed to create vector index: {e}")

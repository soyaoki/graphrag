from fastapi import FastAPI, Request, Form
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from app.db import run_query, create_vector_index
import uvicorn
from app.rag import ingest_text, retrieve_context, generate_answer
from app.eval_logic import load_eval_set, save_eval_set, run_evaluation
import uuid
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    create_vector_index()
    yield

app = FastAPI(lifespan=lifespan)

templates = Jinja2Templates(directory="app/templates")


# Helper for Layout vs Partial
def render_view(request: Request, template_name: str, context: dict = {}):
    if request.headers.get("HX-Request"):
        return templates.TemplateResponse(
            template_name, {"request": request, **context}
        )
    # Direct access: render full layout with partial included
    return templates.TemplateResponse(
        "index.html", {"request": request, "partial_template": template_name, **context}
    )


@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    return render_view(request, "ingest.html")


# UI Fragments
@app.get("/ingest", response_class=HTMLResponse)
async def ui_ingest(request: Request):
    return render_view(request, "ingest.html")


@app.get("/search", response_class=HTMLResponse)
async def ui_search(request: Request):
    return render_view(request, "search.html")


@app.get("/chat", response_class=HTMLResponse)
async def ui_chat(request: Request):
    return render_view(request, "chat.html")


@app.get("/graph", response_class=HTMLResponse)
async def ui_graph(request: Request):
    return render_view(request, "graph.html")


@app.get("/eval", response_class=HTMLResponse)
async def ui_eval(request: Request):
    dataset = load_eval_set()
    return render_view(request, "eval.html", {"dataset": dataset})


# Actions
@app.post("/query", response_class=HTMLResponse)  # Legacy support
async def legacy_query(request: Request, query: str = Form(...)):
    return await chat(request, query)


@app.post("/chat", response_class=HTMLResponse)
async def chat(request: Request, query: str = Form(...)):
    context = retrieve_context(query)
    answer = generate_answer(query, context)
    return templates.TemplateResponse(
        "results.html", {"request": request, "query": query, "answer": answer}
    )


@app.post("/search", response_class=HTMLResponse)
async def search_action(request: Request, query: str = Form(...)):
    results = retrieve_context(query)
    return templates.TemplateResponse(
        "search_results.html", {"request": request, "query": query, "results": results}
    )


@app.post("/ingest", response_class=HTMLResponse)
async def ingest(request: Request, text: str = Form(...)):
    result = ingest_text(text)
    entities_str = ", ".join(result["entities"])
    msg = f"ドキュメント {result['doc_id']} を登録しました。検出エンティティ: {entities_str}"
    return f"<div class='p-4 bg-green-100 text-green-700 rounded'>{msg}</div>"


@app.get("/api/graph")
async def get_graph_data():
    cypher = "MATCH (n)-[r]->(m) RETURN n, r, m LIMIT 100"
    results = run_query(cypher)

    nodes = []
    edges = []
    node_ids = set()

    def get_label(props, labels):
        if "name" in props:
            return props["name"]
        if "content" in props:
            return props["content"][:20] + "..."
        if "id" in props:
            return str(props["id"])[:8]
        return list(labels)[0] if labels else "Node"

    def get_group(labels):
        return list(labels)[0] if labels else "Default"

    # Process results logic (simplified for brevity, ensuring it matches previous logic)
    # Re-implementing explicit query for reliability as before
    cypher_explicit = """
    MATCH (n)-[r]->(m)
    RETURN 
        elementId(n) as source_id, labels(n) as source_labels, properties(n) as source_props,
        elementId(m) as target_id, labels(m) as target_labels, properties(m) as target_props,
        elementId(r) as edge_id, type(r) as edge_type
    LIMIT 100
    """
    results = run_query(cypher_explicit)

    for row in results:
        src_id = row["source_id"]
        tgt_id = row["target_id"]
        if src_id not in node_ids:
            nodes.append(
                {
                    "id": src_id,
                    "label": get_label(row["source_props"], row["source_labels"]),
                    "group": get_group(row["source_labels"]),
                    "title": str(row["source_props"]),
                }
            )
            node_ids.add(src_id)
        if tgt_id not in node_ids:
            nodes.append(
                {
                    "id": tgt_id,
                    "label": get_label(row["target_props"], row["target_labels"]),
                    "group": get_group(row["target_labels"]),
                    "title": str(row["target_props"]),
                }
            )
            node_ids.add(tgt_id)
        edges.append(
            {"from": src_id, "to": tgt_id, "label": row["edge_type"], "arrows": "to"}
        )

    return {"nodes": nodes, "edges": edges}


@app.post("/api/eval/add", response_class=HTMLResponse)
async def api_eval_add(request: Request, question: str = Form(...)):
    dataset = load_eval_set()
    dataset.append({"id": str(uuid.uuid4()), "question": question})
    save_eval_set(dataset)
    return templates.TemplateResponse(
        "eval_list.html", {"request": request, "dataset": dataset}
    )


@app.post("/api/eval/delete", response_class=HTMLResponse)
async def api_eval_delete(request: Request, id: str = Form(...)):
    dataset = load_eval_set()
    dataset = [d for d in dataset if d["id"] != id]
    save_eval_set(dataset)
    return templates.TemplateResponse(
        "eval_list.html", {"request": request, "dataset": dataset}
    )


@app.post("/api/eval/run", response_class=HTMLResponse)
async def api_eval_run(request: Request):
    dataset = load_eval_set()
    questions = [d["question"] for d in dataset]
    results = run_evaluation(questions)
    return templates.TemplateResponse(
        "eval_results.html", {"request": request, "results": results}
    )


if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)

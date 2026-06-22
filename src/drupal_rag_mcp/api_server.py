from pathlib import Path
import subprocess
import yaml
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import uvicorn
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings

from drupal_rag_mcp.config import DB_DIR, DRUPAL_ROOT, ALLOWED_COMMANDS

def main():
    uvicorn.run(
        "drupal_rag_mcp.api_server:app",
        host="127.0.0.1",
        port=8000,
        reload=False,
    )



app = FastAPI()


embedding = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)

vectorstore = Chroma(
    persist_directory=DB_DIR,
    embedding_function=embedding,
)

retriever = vectorstore.as_retriever(search_kwargs={"k": 8})

from drupal_rag_mcp.config import (
    ALLOWED_COMMANDS,
    CODE_EXTS,
    DRUPAL_ROOT,
    IGNORE_EXTS,
    IGNORE_DIRS
)

# -------------------------
# Helpers
# -------------------------

def safe_path(relative_path: str) -> Path:
    """
    Prevents the API from reading/writing outside your Drupal project.
    """
    path = (DRUPAL_ROOT / relative_path).resolve()

    if not str(path).startswith(str(DRUPAL_ROOT.resolve())):
        raise HTTPException(status_code=400, detail="Unsafe path")

    return path

def should_skip(path: Path) -> bool:
    parts = set(path.relative_to(DRUPAL_ROOT).parts)
    if parts & IGNORE_DIRS:
        return True
    return path.suffix.lower() in IGNORE_EXTS
# -------------------------
# Request models
# -------------------------

class SearchRequest(BaseModel):
    query: str

class FindRoutesRequest(BaseModel):
    query: str = ""
    max_results: int = 50

class FileRequest(BaseModel):
    path: str


class WriteFileRequest(BaseModel):
    path: str
    content: str


class CommandRequest(BaseModel):
    command: list[str]

class ListFilesRequest(BaseModel):
    directory: str = "."
    max_files: int = 300
# -------------------------
# Tool 1: Search RAG
# -------------------------

@app.post("/search")
def search_docs(request: SearchRequest):
    docs = retriever.invoke(request.query)

    return {
        "results": [
            {
                "source": doc.metadata.get("source"),
                "type": doc.metadata.get("type"),
                "content": doc.page_content,
            }
            for doc in docs
        ]
    }


# -------------------------
# Tool 2: Read file
# -------------------------

@app.post("/read-file")
def read_file(request: FileRequest):
    path = safe_path(request.path)

    if not path.exists():
        raise HTTPException(status_code=404, detail="File not found")

    if not path.is_file():
        raise HTTPException(status_code=400, detail="Path is not a file")

    return {
        "path": request.path,
        "content": path.read_text(encoding="utf-8"),
    }


# -------------------------
# Tool 3: Write file
# -------------------------

@app.post("/write-file")
def write_file(request: WriteFileRequest):
    path = safe_path(request.path)

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(request.content, encoding="utf-8")

    return {
        "status": "written",
        "path": request.path,
    }


# -------------------------
# Tool 4: Run safe command
# -------------------------

@app.post("/run-command")
def run_command(request: CommandRequest):
    if not request.command:
        raise HTTPException(status_code=400, detail="Empty command")

    executable = request.command[0]

    if executable not in ALLOWED_COMMANDS:
        raise HTTPException(
            status_code=403,
            detail=f"Command not allowed: {executable}",
        )

    result = subprocess.run(
        request.command,
        cwd=DRUPAL_ROOT,
        text=True,
        capture_output=True,
        timeout=60,
    )

    return {
        "command": request.command,
        "returncode": result.returncode,
        "stdout": result.stdout,
        "stderr": result.stderr,
    }

# -------------------------
# Tool 5: List Project Files
# -------------------------

@app.post("/list-files")
def list_files(request: ListFilesRequest):
    directory = safe_path(request.directory)

    if not directory.exists():
        raise HTTPException(status_code=404, detail="Directory not found")

    if not directory.is_dir():
        raise HTTPException(status_code=400, detail="Path is not a directory")

    files: list[str] = []

    for path in directory.rglob("*"):
        if len(files) >= request.max_files:
            break

        if not path.is_file():
            continue

        if should_skip(path):
            continue

        if path.suffix.lower() not in CODE_EXTS:
            continue

        files.append(str(path.relative_to(DRUPAL_ROOT)))

    return {
        "root": str(DRUPAL_ROOT),
        "directory": request.directory,
        "count": len(files),
        "files": files,
    }

# -------------------------
# Tool 6: Find - Routes
# -------------------------
@app.post("/find-routes")
def find_routes(request: FindRoutesRequest):
    routes = []

    for path in DRUPAL_ROOT.rglob("*.routing.yml"):
        if should_skip(path):
            continue

        try:
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
        except Exception:
            continue

        if not isinstance(data, dict):
            continue

        for route_name, route_info in data.items():
            if not isinstance(route_info, dict):
                continue

            route_path = route_info.get("path", "")
            defaults = route_info.get("defaults", {})
            requirements = route_info.get("requirements", {})

            controller = defaults.get("_controller", "")
            form = defaults.get("_form", "")
            title = defaults.get("_title", "")
            permission = requirements.get("_permission", "")

            searchable = " ".join([
                str(route_name),
                str(route_path),
                str(controller),
                str(form),
                str(title),
                str(permission),
                str(path.relative_to(DRUPAL_ROOT)),
            ]).lower()

            if request.query and request.query.lower() not in searchable:
                continue

            routes.append({
                "route_name": route_name,
                "path": route_path,
                "controller": controller,
                "form": form,
                "title": title,
                "permission": permission,
                "source": str(path.relative_to(DRUPAL_ROOT)),
            })

            if len(routes) >= request.max_results:
                break

    return {
        "query": request.query,
        "count": len(routes),
        "routes": routes,
    }
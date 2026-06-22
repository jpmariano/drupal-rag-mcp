import requests
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("drupal-rag")

RAG_API = "http://127.0.0.1:8000"


@mcp.tool()
def search_drupal_docs(query: str) -> dict:
    """Search the local Drupal RAG knowledge base."""
    response = requests.post(
        f"{RAG_API}/search",
        json={"query": query},
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


@mcp.tool()
def read_drupal_file(path: str) -> dict:
    """Read a file from the Drupal project using a relative path."""
    response = requests.post(
        f"{RAG_API}/read-file",
        json={"path": path},
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


@mcp.tool()
def write_drupal_file(path: str, content: str) -> dict:
    """Write a file in the Drupal project using a relative path."""
    response = requests.post(
        f"{RAG_API}/write-file",
        json={"path": path, "content": content},
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


@mcp.tool()
def run_drupal_command(command: list[str]) -> dict:
    """Run an allowed Drupal command such as drush, composer, or phpunit."""
    response = requests.post(
        f"{RAG_API}/run-command",
        json={"command": command},
        timeout=120,
    )
    response.raise_for_status()
    return response.json()

@mcp.tool()
def list_project_files(directory: str = ".", max_files: int = 300) -> dict:
    """List code and text files in the project. No embeddings or vector database are used."""
    response = requests.post(
        f"{RAG_API}/list-files",
        json={"directory": directory, "max_files": max_files},
        timeout=30,
    )
    response.raise_for_status()
    return response.json()

@mcp.tool()
def find_routes(query: str = "", max_results: int = 50) -> dict:
    """Find Drupal routes by route name, path, controller, form, title, permission, or routing file."""
    response = requests.post(
        f"{RAG_API}/find-routes",
        json={"query": query, "max_results": max_results},
        timeout=30,
    )
    response.raise_for_status()
    return response.json()

def main():
    mcp.run()

if __name__ == "__main__":
    main()
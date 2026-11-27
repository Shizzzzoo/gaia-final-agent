"""Run web tools in disposable processes so stalled HTTP calls can be killed."""
import json
import re
from pathlib import Path
import subprocess
import sys
from urllib.parse import urlparse


def relevant_results(query, results):
    """Reject obvious first-word-only results and ignored site restrictions."""
    sites = re.findall(r"(?i)\bsite:([^\s]+)", query)
    cleaned = re.sub(r"(?i)\bsite:[^\s]+", "", query)
    stopwords = {"the", "and", "for", "with", "from", "what", "who", "how", "was", "are", "this", "that", "only", "or"}
    terms = {word.casefold() for word in re.findall(r"[^\W_]{3,}", cleaned, re.UNICODE)
             if word.casefold() not in stopwords}
    minimum = min(2, len(terms))
    accepted = []
    for item in results:
        url = item.get("href", item.get("link", ""))
        host = (urlparse(url).hostname or "").lower()
        if not url.startswith(("https://", "http://")):
            continue
        if sites and not any(host == site.lower() or host.endswith("." + site.lower()) for site in sites):
            continue
        evidence = " ".join([item.get("title", ""), item.get("body", item.get("description", "")), url]).casefold()
        if sum(term in evidence for term in terms) < minimum:
            continue
        accepted.append({"title": item.get("title", ""), "link": url,
                         "description": item.get("body", item.get("description", ""))})
    return accepted


def bounded_request(action, arguments, timeout):
    try:
        result = subprocess.run(
            [sys.executable, str(Path(__file__).resolve()), action],
            input=json.dumps(arguments), text=True, capture_output=True, timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": f"{action} exceeded its {timeout}-second time limit"}
    if result.returncode:
        return {"ok": False, "error": f"{action} worker failed"}
    try:
        return json.loads(result.stdout)
    except ValueError:
        return {"ok": False, "error": f"{action} returned an invalid response"}


def search_web(query):
    failures = []
    # DDGS supports these backends. Bing RSS returned unrelated results in Colab.
    # Each child has a wall-clock limit, independent of library HTTP timeouts.
    for engine in ["google", "brave", "duckduckgo"]:
        result = bounded_request("search", {"query": query, "engine": engine}, timeout=12)
        if result.get("ok"):
            return result["text"]
        failures.append(f"{engine}: {result.get('error', 'failed')}")
    return "Search unavailable: " + "; ".join(failures) + ". Use a known source URL with visit_webpage."


def visit_page(url):
    if not url.startswith(("https://", "http://")):
        return "Only HTTP and HTTPS source pages can be opened."
    result = bounded_request("visit", {"url": url}, timeout=20)
    return result["text"] if result.get("ok") else "Page unavailable: " + result.get("error", "failed")


def build_web_tools():
    from smolagents import Tool

    class BoundedWebSearchTool(Tool):
        name = "web_search"
        description = "Search for evidence using Google, Brave, and DuckDuckGo. Rejects obvious unrelated results and enforces site: restrictions. Each engine has a 12-second limit."
        inputs = {"query": {"type": "string", "description": "Search query"}}
        output_type = "string"

        def forward(self, query: str) -> str:
            return search_web(query)

    class BoundedVisitWebpageTool(Tool):
        name = "visit_webpage"
        description = "Read a source webpage, with a 20-second wall-clock limit."
        inputs = {"url": {"type": "string", "description": "HTTP or HTTPS URL to read"}}
        output_type = "string"

        def forward(self, url: str) -> str:
            return visit_page(url)

    return [BoundedWebSearchTool(), BoundedVisitWebpageTool()]


def worker():
    action = sys.argv[1]
    arguments = json.load(sys.stdin)
    try:
        if action == "search":
            from ddgs import DDGS
            results = DDGS(timeout=7).text(arguments["query"], backend=arguments["engine"],
                                           max_results=6, safesearch="on")
            results = relevant_results(arguments["query"], results)
            if not results:
                raise ValueError("No sufficiently relevant results")
            text = "## Search Results\n\n" + "\n\n".join(
                f"[{item['title']}]({item['link']})\n{item['description']}" for item in results)
        elif action == "visit":
            from smolagents import VisitWebpageTool
            text = VisitWebpageTool(max_output_length=25000)(arguments["url"])
        else:
            raise ValueError("Unknown action")
        result = {"ok": True, "text": str(text)}
    except Exception as error:
        # Do not return raw request dumps, environment, or credentials.
        result = {"ok": False, "error": type(error).__name__}
    print(json.dumps(result))


if __name__ == "__main__":
    worker()

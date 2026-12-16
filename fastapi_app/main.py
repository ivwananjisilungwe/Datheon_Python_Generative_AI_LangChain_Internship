"""FastAPI backend placeholder for the future Next.js frontend.

Only a health endpoint exists in the foundation phase; task endpoints
(/extract, /query, /agent) arrive with their phases. No secrets are
ever exposed here.
"""

from fastapi import FastAPI

from datheon import __version__

app = FastAPI(title="Datheon GenAI Studio API", version=__version__)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "datheon-genai-studio", "version": __version__}

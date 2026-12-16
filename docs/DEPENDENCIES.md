# Dependency & Environment Compatibility Matrix

Evidence gathered 2026-12-16 on this machine. **No result below is claimed
without a command behind it.**

## Machine baseline (verified)

| Tool | Version | How verified |
|---|---|---|
| Python (Anaconda base) | 3.14.6 | `python --version` |
| Conda | 26.5.3 | `conda --version` |
| JupyterLab | 4.5.9 | `jupyter-lab --version` |
| Node.js | v26.13.1 | `node --version` |
| pnpm | 12.16.1 | `pnpm --version` |
| Git | 2.53.0 | `git --version` |
| GitHub CLI auth | present (`~/.config/gh`) | earlier `gh repo view` calls |

## Installed & working in Anaconda base (fallback env)

Python 3.14.6 base is the **documented fallback environment** for Phase 00.

| Package | Version | Evidence |
|---|---|---|
| pydantic / pydantic-settings | 2.13.4 / 2.14.2 | pip list + tests import |
| numpy / pandas | 2.4.6 / 3.0.3 | pip list |
| streamlit | 1.58.0 | pip list |
| fastapi / uvicorn | 0.165.2 / 0.40.0 | pip list + `/health` test passes |
| python-dotenv | 1.2.1 | pip list |
| pytest / ruff / mypy | 9.0.3 / 0.15.1 / 1.20.2 | gates run green |
| jupyterlab | 4.5.9 | pip list |
| httpx / jiter | 0.28.1 / 0.19.0 | pip list (jiter installed this session) |
| protobuf | 4.25.9 | downgraded deliberately for google-generativeai range |

## Blocked installs (actual errors, not guesses)

| Target | Blocker (verbatim essence) |
|---|---|
| Conda env `datheon-genai` (Python 3.12) | `CondaHTTPError: HTTP 000 CONNECTION FAILED for https://repo.anaconda.com/pkgs/main/linux-64/repodata.json` |
| venv `.venv-datheon-genai` + pydantic | `No matching distribution found for pydantic` (no cp314 wheel/sdist published) |
| `google-generativeai==0.8.6` | `ResolutionImpossible` — `grpcio` has no cp314 wheel |
| `chromadb==1.5.9` | `chroma-hnswlib` build dep + numpy 2.5.5 wheel `incomplete-download` (network) |
| `duckduckgo-search==8.1.1` | lxml 6.2.1 cp314 wheel: `Download failed after 6 attempts` (786 kB / 5.3 MB) |
| `tiktoken==0.9.0` | sdist build isolation: `setuptools>=62.4` not found in isolated build env |
| `openai` (latest) | **Dry-run resolves** (`Would install openai-3.71.0 …`) — real install pending stable network |
| `langchain==1.7.0`, `faiss-cpu==1.16.1`, `sentence-transformers==4.1.0` | Metadata resolved; install interrupted by server restarts / network. Retry on stable network or in a Python 3.12 env. |

## Strategy

1. **Phase 00–01 code** uses lazy SDK imports + mock providers, so it runs
   today in base on Python 3.14 with zero installs.
2. **Target environment** remains Python 3.12 (`datheon-genai` conda env,
   `environment.yml`) where grpcio/chroma-hnswlib/tiktoken wheels exist.
   Create it when `repo.anaconda.com` is reachable.
3. **Live verification** additionally requires a free-tier API key in `.env`
   (currently: none set — verified `env | grep -c` = 0).

## Reproducing

```bash
bash scripts/verify_foundation.sh   # ruff + mypy + pytest + secret scan
pip install -r requirements.txt     # verified-working subset for base env
```

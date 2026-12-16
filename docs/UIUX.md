# UI/UX Design Specification — Datheon GenAI Studio

**Mission:** DATHEON-GENAI-00 §G. Streamlit (Task 4) is the official deliverable;
the Next.js frontend is a later portfolio supplement, never a replacement.

## Honesty rules (non-negotiable)

- Provider status shown from real checks (`Settings.has_live_provider`, `/health`),
  never hardcoded "connected".
- Mock output is visually labelled `[MOCK]` until a live key is configured.
- No fabricated analytics, fake charts, placeholder metrics, or simulated results.
- Empty/error states say what is actually wrong and what to do next.

## Surfaces

| Surface | Streamlit (Phase 04) | Next.js (Phase 05) |
|---|---|---|
| Overview dashboard | Task cards + provider status | Same, richer layout |
| Structured extractor | File/text input → validated JSON view | Same via FastAPI `/extract` |
| Document Q&A workspace | Upload → ask → answer + citations | Same via FastAPI `/query` |
| Autonomous agent workspace | Task input → step/tool trace | Same via FastAPI `/agent` |
| Conversational AI workspace | Chat + streaming + history | Same via FastAPI streaming |
| Document library | List indexed docs (local FS) | Same, read-only listing |
| Settings & provider status | Read-only status (keys never editable in UI) | Same |

## Required states (every surface)

- **Loading:** spinner/skeleton + `aria-live="polite"` status text.
- **Empty:** explanatory message + primary action (e.g. "Upload a document").
- **Error:** plain-language cause + retry; raw exception text only in logs.
- **Streaming:** tokens append progressively; reduced-motion users get
  complete-message updates (respect `prefers-reduced-motion`).
- **Citations:** source filename + page shown under every RAG claim;
  ungrounded answers explicitly say "no supporting context found".

## Accessibility

- Semantic landmarks (`header/nav/main`), labelled inputs, visible focus rings.
- Full keyboard operability; chat streaming announced via polite live region.
- Colour is never the only signal (status also has text/icon).
- Contrast: body text ≥ 4.5:1.

## Responsive

- Single-column stacking below 768px; sidebar collapses to top bar.
- Touch targets ≥ 44px; tables of extracted JSON wrap/scroll on mobile.

## Deployment honesty

- Streamlit: local-first (`streamlit run streamlit_app/main.py`).
- Next.js: Vercel-ready as static/serverless frontend only.
  Persistent Python services, ChromaDB and FAISS **cannot** run on
  Vercel free tier — the plan is frontend-on-Vercel with a documented
  local/remote FastAPI backend, not a pretend full deployment.

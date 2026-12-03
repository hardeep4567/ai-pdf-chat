# AI PDF Chat

AI PDF Chat is a full-stack app for uploading PDFs, asking questions grounded in
their contents, and returning to saved documents and chat history. The client
uses Next.js; the API uses FastAPI, MySQL, ChromaDB, and Ollama.

## Features

- Sign up and log in with hashed passwords and JWT authentication.
- Short-lived access tokens and rotating HttpOnly refresh-token cookies.
- Upload PDFs, extract and chunk text, generate Ollama embeddings, and store
  vectors in ChromaDB.
- Ask questions about a selected PDF and save each exchange in MySQL.
- Browse user-owned documents and chat history after signing in.
- Keep document and chat history isolated between accounts.

## Project layout

```text
ai-pdf-chat/
├── server/
│   ├── app/
│   │   ├── api/routes/       # auth, documents, and chat endpoints
│   │   ├── core/             # config, PDF parsing, embeddings, vector store
│   │   ├── models/           # SQLAlchemy models
│   │   ├── schemas/          # API request and response schemas
│   │   └── services/         # auth, document, retrieval, and chat logic
│   ├── migrations/           # Alembic database migrations
│   ├── tests/
│   └── requirements.txt
├── client/
│   ├── src/app/              # Next.js route, layout, and styles
│   ├── src/components/       # AuthScreen, ConversationPanel, Icon,
│   │                         # WorkspaceSidebar
│   ├── src/lib/api.ts        # API calls and access-token refresh
│   └── src/types.ts          # Shared client types
└── README.md
```

`client/src/app/page.tsx` coordinates auth, API requests, and workspace state.
The UI is split into focused components under `client/src/components`.

## Prerequisites

- Python 3.10 or later
- Node.js 18.18 or later and npm
- MySQL
- Ollama for local language-model and embedding requests

The existing Windows virtual environment may be located at `backend/venv`.
Virtual environments should not be moved; for a fresh setup, create one at
`server/venv`.

## 1. Create the MySQL database

Create a database for the app using your MySQL client:

```sql
CREATE DATABASE ai_pdf_chat
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;
```

Use a MySQL account that can create and alter tables in this database. The
backend URL format is:

```text
mysql+pymysql://<user>:<password>@localhost:3306/ai_pdf_chat
```

URL-encode special characters in the username or password.

## 2. Install and connect Ollama

Install Ollama for Windows from [ollama.com/download/windows](https://ollama.com/download/windows).
Ollama usually starts as a background service after installation. If it is not
running, start it in a separate terminal:

```powershell
ollama serve
```

Download the default chat and embedding models:

```powershell
ollama pull qwen2.5:0.5b
ollama pull qwen3-embedding:0.6b
ollama list
```

By default, the API connects to Ollama at `http://localhost:11434`. Check that
the service responds:

```powershell
curl.exe http://localhost:11434/api/tags
```

The API reads `OLLAMA_BASE_URL`, `LLM_MODEL`, and `EMBEDDING_MODEL` from
`server/.env`. Change them if Ollama is hosted at a different address or you
want to use other installed models. The backend must be able to reach
`OLLAMA_BASE_URL` (for example, `localhost` inside a container refers to that
container, not the Windows host).

## 3. Configure and run the backend

From the repository root, create and activate a virtual environment, then
install dependencies:

```powershell
Set-Location server
py -3 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `server/.env` and set at least:

```dotenv
DATABASE_URL=mysql+pymysql://<user>:<password>@localhost:3306/ai_pdf_chat
OLLAMA_BASE_URL=http://localhost:11434
LLM_MODEL=qwen2.5:0.5b
EMBEDDING_MODEL=qwen3-embedding:0.6b
JWT_SECRET_KEY=replace-with-a-private-random-secret
AUTH_COOKIE_SECURE=false
```

Generate a signing secret locally:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

Set `AUTH_COOKIE_SECURE=false` only for local HTTP development. Set it to
`true` when the API is served over HTTPS. The default CORS origins include
`http://localhost:3000`, `http://127.0.0.1:3000`, and their port-3001
equivalents. Set `FRONTEND_ORIGINS` to a comma-separated list of your deployed
frontend origins in other environments.

Apply the database migration before starting the API:

```powershell
python -m alembic upgrade head
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The API root is `http://localhost:8000/`; interactive API documentation is at
`http://localhost:8000/docs`.

## 4. Configure and run the frontend

Open a second terminal from the repository root:

```powershell
Set-Location client
Copy-Item .env.local.example .env.local
npm ci
npm run dev
```

`NEXT_PUBLIC_API_URL` defaults to `http://localhost:8000`. Open the URL printed
by Next.js, normally `http://localhost:3000`. If port 3000 is occupied, Next.js
may use port 3001; both local ports are in the default backend CORS allowlist.

## Using the app

1. Create an account or sign in.
2. Upload a text-based PDF by dropping it into the workspace or selecting it.
3. Ask a question about the selected document.
4. Choose a saved document or a saved question in the sidebar to reopen its
   conversation.

Scanned/image-only PDFs need OCR before their text can be used; OCR is not
currently included.

## API endpoints

All routes are under `/api/v1`. Protected routes require an
`Authorization: Bearer <access-token>` header. Signup, login, refresh, and
logout use the refresh-cookie flow instead.

| Method | Route | Purpose |
| --- | --- | --- |
| `POST` | `/auth/signup` | Create an account and start a session |
| `POST` | `/auth/login` | Sign in and start a session |
| `POST` | `/auth/refresh` | Rotate the refresh cookie and issue an access token |
| `POST` | `/auth/logout` | Revoke the refresh-token family |
| `GET` | `/auth/me` | Return the signed-in user |
| `POST` | `/documents/upload` | Process and save a PDF |
| `GET` | `/documents/` | List the signed-in user's documents |
| `POST` | `/chat/` | Ask a question about a document |
| `GET` | `/chat/history` | List the signed-in user's saved exchanges |
| `GET` | `/chat/{document_id}` | Get chat history for one owned document |

Refresh tokens are kept in an HttpOnly cookie and stored in the database only
as hashes. Access tokens are short-lived; refresh tokens rotate on use.

## Tests

Run the backend tests from the `server` directory:

```powershell
python -m unittest discover -s tests -v
```

Build the frontend from the `client` directory:

```powershell
npm run build
```

## Troubleshooting

- **Database errors or missing columns:** From `server`, run
  `python -m alembic upgrade head`, then restart the API.
- **“Failed to fetch” in the browser:** Confirm the API is running on port
  8000, `NEXT_PUBLIC_API_URL` points to it, and the frontend origin is listed
  in `FRONTEND_ORIGINS`.
- **Ollama connection or model errors:** Check
  `http://localhost:11434/api/tags`, confirm both models appear in `ollama
  list`, and ensure the backend can reach the configured Ollama URL.
- **PDF upload says no text was found:** The PDF may be scanned or image-only;
  OCR is required before upload.
- **Older documents are missing from account history:** The migration preserves
  legacy records but cannot determine their owner. Sign in and re-upload them
  to associate them with your account.

Keep `.env` and `.env.local` private and out of version control. Never commit
database passwords or JWT signing secrets.

# AI PDF Chat

AI PDF Chat is a local-first web app for chatting with PDF documents. It uses
Next.js for the browser UI, FastAPI for the API, MySQL for accounts and chat
records, ChromaDB for document vectors, and Ollama for local language-model
and embedding requests.

This guide explains what each folder does and how to set up and run the whole
project on Windows from a fresh checkout.

## What the app does

1. A user creates an account or signs in.
2. The browser uploads a PDF to the FastAPI server.
3. The server extracts PDF text, splits it into overlapping chunks, asks Ollama
   to create an embedding for each chunk, and stores the vectors in ChromaDB.
4. The server saves the document owner and file location in MySQL.
5. When the user asks a question, the server embeds the question and retrieves
   up to five relevant chunks from that document.
6. Ollama generates an answer using the retrieved text. The question and answer
   are saved in MySQL and displayed in the chat history.

```text
Browser (Next.js :3000)
        | HTTP + access token / refresh cookie
        v
FastAPI (:8000) ------ MySQL (:3306)
        |              accounts, documents, chat, refresh sessions
        +------------- ChromaDB (local files)
        |              PDF text chunks and embeddings
        v
Ollama (:11434)
  chat model + embedding model
```

## Project map

```text
ai-pdf-chat/
├── client/                         Next.js browser application
│   ├── .env.local.example          Browser-to-API URL example
│   ├── package.json                npm scripts and dependencies
│   └── src/
│       ├── app/
│       │   ├── page.tsx            Auth, API calls, and workspace state
│       │   ├── layout.tsx          Root HTML layout and page metadata
│       │   └── globals.css         App and responsive styles
│       ├── components/
│       │   ├── AuthScreen.tsx      Login and signup screens
│       │   ├── ConversationPanel.tsx Chat, upload area, and message composer
│       │   ├── Icon.tsx            Shared SVG icons
│       │   └── WorkspaceSidebar.tsx Documents, chat history, and account
│       ├── lib/api.ts              Authenticated API requests and token refresh
│       └── types.ts                Shared UI data types
└── server/                         FastAPI backend
    ├── .env.example                Backend settings template
    ├── alembic.ini                 Database migration configuration
    ├── requirements.txt            Python dependencies
    ├── app/
    │   ├── main.py                 FastAPI app, lifecycle, CORS, routes
    │   ├── api/
    │   │   ├── dependencies.py     Current-user authentication
    │   │   └── routes/
    │   │       ├── auth.py         Signup, login, refresh, logout, /me
    │   │       ├── documents.py    PDF upload, list, and delete
    │   │       └── chat.py         Ask questions and manage chat history
    │   ├── core/
    │   │   ├── config.py           Environment variables and defaults
    │   │   ├── database.py         SQLAlchemy engine and sessions
    │   │   ├── pdf_parser.py       PDF text extraction
    │   │   ├── chunking.py         Text splitting
    │   │   ├── embeddings.py       Ollama embedding API client
    │   │   ├── ollama.py           Ollama text-generation API client
    │   │   └── vector_store.py     ChromaDB operations
    │   ├── models/                 MySQL/SQLAlchemy table definitions
    │   ├── schemas/                API input and output validation
    │   └── services/               Auth, PDF, retrieval, and chat logic
    ├── migrations/                 Alembic schema changes
    └── tests/                      Backend tests
```

### Where app data is stored

When commands are run from the `server` directory as shown below:

- MySQL stores users, document metadata, chat exchanges, and refresh-session
  hashes.
- `server/data/uploads/` stores uploaded PDF files.
- `server/data/chroma_db/` stores ChromaDB's local vector database.
- `server/.env` stores local backend settings. It is private and must not be
  committed.
- `client/.env.local` stores the browser's API base URL. It must not contain
  private server secrets.

The upload and ChromaDB paths are relative to the backend's current working
directory. Start the backend from `server` to use the paths above consistently.
Back up MySQL and the two `server/data/` directories if you need to preserve
all app data.

## Requirements

- Windows 10/11
- Python 3.10 or later
- Node.js 18.18 or later and npm
- MySQL Server 8 or compatible MySQL installation
- Ollama for Windows

The repository may have an existing environment at `backend/venv`. Do not move
virtual environments; they contain machine-specific paths. For a new setup,
create a separate environment at `server/venv`.

## Setup from scratch

Use separate PowerShell terminals for MySQL setup, Ollama, the API, and the
frontend. Leave MySQL and Ollama running while you use the app.

### 1. Create a MySQL database and user

Install MySQL Server from the
[official MySQL Installer downloads](https://dev.mysql.com/downloads/installer/),
start its Windows service, then connect with MySQL Workbench or the `mysql`
command-line client. Create a database and a dedicated local user:

```sql
CREATE DATABASE ai_pdf_chat
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

CREATE USER 'pdf_chat_user'@'localhost'
  IDENTIFIED BY 'replace-this-with-a-private-password';

GRANT ALL PRIVILEGES ON ai_pdf_chat.*
  TO 'pdf_chat_user'@'localhost';
```

Keep the password private. The application connects using a SQLAlchemy URL
like:

```text
mysql+pymysql://pdf_chat_user:your-password@localhost:3306/ai_pdf_chat
```

If the username or password contains URL-reserved characters (such as `@`,
`/`, `:`, or `#`), URL-encode those characters in `DATABASE_URL`.

### 2. Install Ollama and its models

Install Ollama from
[ollama.com/download/windows](https://ollama.com/download/windows). The
Windows installer normally starts Ollama as a background service. If it is
not already running, open a separate terminal and run:

```powershell
ollama serve
```

Download the models used by the default backend configuration:

```powershell
ollama pull qwen2.5:0.5b
ollama pull qwen3-embedding:0.6b
ollama list
```

Check that the Ollama service responds:

```powershell
curl.exe http://localhost:11434/api/tags
```

The chat model generates answers; the embedding model converts document
chunks and questions into vectors used for retrieval. The backend calls
Ollama's `/api/generate` and `/api/embed` endpoints. If a model is changed in
`server/.env`, first download it with `ollama pull <model-name>`.

### 3. Create and configure the backend environment

From the repository root, open a PowerShell terminal:

```powershell
Set-Location .\server
py -3 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

If `server\venv` already exists, do not recreate it; activate it and continue
with dependency installation and configuration.

If PowerShell blocks environment activation, either enable script activation
for your user or run the environment's Python directly as
`.\venv\Scripts\python.exe`.

Open `server/.env` and replace the database URL and JWT secret. A local
development configuration looks like this:

```dotenv
DATABASE_URL=mysql+pymysql://pdf_chat_user:your-password@localhost:3306/ai_pdf_chat
OLLAMA_BASE_URL=http://localhost:11434
LLM_MODEL=qwen2.5:0.5b
EMBEDDING_MODEL=qwen3-embedding:0.6b
JWT_SECRET_KEY=paste-a-private-random-secret-here
ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=7
AUTH_COOKIE_SECURE=false
FRONTEND_ORIGINS=http://localhost:3000,http://127.0.0.1:3000,http://localhost:3001,http://127.0.0.1:3001
```

Generate a signing secret locally:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

Paste the generated value into `JWT_SECRET_KEY`; do not share or commit it.
`AUTH_COOKIE_SECURE=false` is for local HTTP development only. Use
`AUTH_COOKIE_SECURE=true` when serving the API over HTTPS. `FRONTEND_ORIGINS`
must contain the exact browser origin, including scheme and port. Separate
multiple origins with commas and no need for a trailing slash.

| Setting | What it controls |
| --- | --- |
| `DATABASE_URL` | MySQL connection used for accounts and saved records |
| `OLLAMA_BASE_URL` | Address of the Ollama service |
| `LLM_MODEL` | Ollama model that writes chat answers |
| `EMBEDDING_MODEL` | Ollama model that embeds PDF chunks and questions |
| `JWT_SECRET_KEY` | Private signing key for authentication tokens |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Lifetime of an access token |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Lifetime of the rotating refresh session |
| `AUTH_COOKIE_SECURE` | Require HTTPS for the refresh cookie; `false` for local HTTP only |
| `FRONTEND_ORIGINS` | Comma-separated browser origins allowed by CORS |

### 4. Create the database tables and start the API

Keep the terminal in `server` with the virtual environment active:

```powershell
python -m alembic upgrade head
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The first command applies the database migrations. Run it again after
installing a project update that adds a migration. `create_tables()` at app
startup creates missing tables, but it does not replace Alembic migrations
that change existing tables.

Check the API in a browser:

- Health check: <http://localhost:8000/>
- Interactive endpoint documentation: <http://localhost:8000/docs>

The API terminal must remain open. It needs to connect to both MySQL and
Ollama.

### 5. Configure and start the frontend

Open a second PowerShell terminal from the repository root:

```powershell
Set-Location .\client
Copy-Item .env.local.example .env.local
npm ci
npm run dev
```

By default, `client/.env.local` contains:

```dotenv
NEXT_PUBLIC_API_URL=http://localhost:8000
```

Open the address printed by Next.js, usually
<http://localhost:3000>. If port 3000 is already in use, Next.js may use
<http://localhost:3001>; the backend's default CORS list permits both ports.
Restart the Next.js dev server after changing `.env.local`.

## Use the app

1. Choose **Create an account**, enter an email and a password of at least
   eight characters, and submit the form.
2. Choose a PDF from the workspace. The PDF must contain selectable text;
   scanned/image-only PDFs need OCR, which is not currently included.
3. Ask a question in the chat composer. Answers are generated from the
   retrieved content for the selected PDF.
4. Use **Your documents** to switch PDFs and **Chat history** to reopen a
   saved question and answer.
5. Use the trash icon beside a chat to delete that exchange. Use the trash
   icon beside a document to permanently delete the PDF, its vectors, and all
   chat exchanges associated with it. Both actions ask for confirmation.
6. Use **Sign out** to end the refresh-token session.

## How answer generation works (and why an answer can be wrong)

This app uses retrieval-augmented generation (RAG). It does not send the whole
PDF to the language model for every question:

- Text is extracted from the PDF and split into chunks of 500 characters with
  50 characters of overlap.
- Ollama creates an embedding for each chunk. ChromaDB stores the vectors with
  the document ID.
- A question embedding is compared against vectors for the selected document.
  At most five matching chunks are passed to the chat model.
- The chat model is instructed to answer from that context and say when the
  answer is not present.

Answers are not guaranteed to be accurate. The default `qwen2.5:0.5b` chat
model is very small, may misunderstand complex text, and can still make
mistakes even with a grounding prompt. Retrieval can also miss an answer when
the PDF is scanned, has unusual formatting, uses different terminology, or
the relevant information is spread across the document. For important
decisions, verify the response against the original PDF. A larger Ollama chat
model may improve response quality, but it needs more memory and processing
power; set `LLM_MODEL` to a model you have pulled with Ollama.

## Backend API

All endpoints are prefixed with `/api/v1`. Protected routes require a bearer
access token; the browser handles access-token refresh automatically. Refresh
tokens are issued in an HttpOnly cookie and are stored in the database as
hashes. The API allows `GET`, `POST`, and `DELETE` from configured CORS
origins.

| Method | Route | Purpose |
| --- | --- | --- |
| `POST` | `/auth/signup` | Create an account and start a session |
| `POST` | `/auth/login` | Sign in and start a session |
| `POST` | `/auth/refresh` | Rotate the refresh cookie and issue an access token |
| `POST` | `/auth/logout` | Revoke the refresh-token family |
| `GET` | `/auth/me` | Return the signed-in user |
| `POST` | `/documents/upload` | Process and save a PDF |
| `GET` | `/documents/` | List the signed-in user's documents |
| `DELETE` | `/documents/{document_id}` | Delete an owned PDF and its related data |
| `POST` | `/chat/` | Ask a question about a document |
| `GET` | `/chat/history` | List the signed-in user's saved exchanges |
| `DELETE` | `/chat/history/{chat_id}` | Delete one owned chat exchange |
| `GET` | `/chat/{document_id}` | Get chat history for one owned document |

Deleting a document also deletes its chat records, uploaded PDF, and ChromaDB
vectors. Deletions are permanent.

## Run tests and build

Backend tests, from the `server` directory with its virtual environment
activated:

```powershell
python -m unittest discover -s tests -v
```

Frontend production build, from the `client` directory:

```powershell
npm run build
npm start
```

`npm start` serves that production build (normally on port 3000). Keep
`npm run dev` for local development.

## Troubleshooting

### Browser says “Failed to fetch”

- Confirm the API is running at `http://localhost:8000/`.
- Check `NEXT_PUBLIC_API_URL` in `client/.env.local`, then restart Next.js.
- Check that the exact frontend origin is included in `FRONTEND_ORIGINS` in
  `server/.env`, then restart the API.
- If login works but document/chat deletion is blocked, restart the API and
  check that its CORS methods include `DELETE`.

### Database connection or missing-table errors

- Confirm the MySQL service is running and the database/user were created.
- Check `DATABASE_URL` in `server/.env`; URL-encode reserved characters in
  credentials.
- From `server`, activate `venv` and run `python -m alembic upgrade head`.

### Ollama connection or model errors

- Confirm `curl.exe http://localhost:11434/api/tags` responds.
- Run `ollama list` and check that both `LLM_MODEL` and `EMBEDDING_MODEL` are
  installed.
- Check `OLLAMA_BASE_URL` in `server/.env`. If the API runs in a container,
  `localhost` refers to that container, not the Windows host.

### PDF upload says no text was found

The uploaded PDF may be scanned or image-only. The current PDF parser extracts
embedded text; it does not run OCR.

### Chat answer is incomplete or inaccurate

Check that the selected PDF contains searchable text and that the answer is
actually present in the retrieved parts of the document. Try a more specific
question or a larger Ollama chat model. This application does not guarantee
that AI-generated answers are correct.

### Existing documents do not appear after signup

The migration preserves pre-existing documents but cannot safely determine
which account owns them. Unassigned documents are hidden from user accounts.
Sign in and upload those PDFs again to associate them with your account.

## Security and deployment notes

- Never commit `server/.env`, `client/.env.local`, database credentials, or
  JWT signing secrets.
- Use HTTPS and set `AUTH_COOKIE_SECURE=true` outside local HTTP development.
- Set `FRONTEND_ORIGINS` to only the frontend origins you control; do not use
  `*` with credentialed cookies.
- Keep MySQL and Ollama reachable only by trusted services/users.

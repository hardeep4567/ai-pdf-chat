# ai-pdf-chat

Project layout:

```text
ai-pdf-chat/
├── server/
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py
│   │   ├── api/
│   │   ├── core/
│   │   ├── services/
│   │   ├── schemas/
│   │   └── utils/
│   ├── data/
│   │   ├── uploads/
│   │   └── chroma_db/
│   └── tests/
├── client/
│   ├── public/
│   ├── package.json
│   ├── .env.local.example
│   └── src/
│       ├── app/
│       │   ├── page.tsx
│       │   ├── layout.tsx
│       │   └── globals.css
│       ├── components/
│       ├── hooks/
│       ├── lib/
│       └── types/
├── docs/
└── README.md
```

The existing Windows virtual environment is kept at `backend/venv` because it
was in use and moving a virtual environment can invalidate its executables.
Create a new environment under `server/venv` when setting up the server in its
new location.

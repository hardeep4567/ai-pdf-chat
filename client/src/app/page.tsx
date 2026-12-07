"use client";

import type { ChangeEvent, FormEvent } from "react";
import { useEffect, useRef, useState } from "react";
import {
  API_BASE_URL,
  authenticatedFetch,
  refreshSession,
  setAccessToken,
  type AuthSession,
  type AuthUser,
} from "../lib/api";
import { AuthLoadingScreen, AuthScreen } from "../components/AuthScreen";
import { ConversationPanel } from "../components/ConversationPanel";
import { WorkspaceSidebar } from "../components/WorkspaceSidebar";
import type {
  ActiveDocument,
  ApiStatus,
  AuthMode,
  ChatHistoryEntry,
  Message,
  SavedDocument,
} from "../types";

type UploadResponse = {
  document_id: string;
  total_chunks: number;
  message: string;
};

type SavedChat = {
  id: number;
  document_id: string;
  question: string;
  answer: string;
  created_at: string;
};

function isSavedDocument(value: unknown): value is SavedDocument {
  return (
    typeof value === "object" &&
    value !== null &&
    "document_id" in value &&
    typeof value.document_id === "string" &&
    "filename" in value &&
    typeof value.filename === "string" &&
    (!("uploaded_at" in value) || typeof value.uploaded_at === "string")
  );
}

function isSavedChat(value: unknown): value is SavedChat {
  return (
    typeof value === "object" &&
    value !== null &&
    "id" in value &&
    typeof value.id === "number" &&
    "document_id" in value &&
    typeof value.document_id === "string" &&
    "question" in value &&
    typeof value.question === "string" &&
    "answer" in value &&
    typeof value.answer === "string" &&
    "created_at" in value &&
    typeof value.created_at === "string"
  );
}

function isChatHistoryEntry(value: unknown): value is ChatHistoryEntry {
  return (
    isSavedChat(value) &&
    "document_name" in value &&
    typeof value.document_name === "string"
  );
}

function isAuthSession(value: unknown): value is AuthSession {
  if (
    typeof value !== "object" ||
    value === null ||
    !("user" in value) ||
    typeof value.user !== "object" ||
    value.user === null
  ) {
    return false;
  }

  return (
    "access_token" in value &&
    typeof value.access_token === "string" &&
    "token_type" in value &&
    value.token_type === "bearer" &&
    "email" in value.user &&
    typeof value.user.email === "string" &&
    "id" in value.user &&
    typeof value.user.id === "number" &&
    "created_at" in value.user &&
    typeof value.user.created_at === "string"
  );
}

async function getApiError(response: Response): Promise<string> {
  const body: unknown = await response.json().catch(() => undefined);
  if (
    body &&
    typeof body === "object" &&
    "detail" in body &&
    typeof body.detail === "string"
  ) {
    return body.detail;
  }

  return `The API returned an error (${response.status}).`;
}

export default function Home() {
  const [apiStatus, setApiStatus] = useState<ApiStatus>("checking");
  const [authChecked, setAuthChecked] = useState(false);
  const [authUser, setAuthUser] = useState<AuthUser | null>(null);
  const [authMode, setAuthMode] = useState<AuthMode>("login");
  const [authEmail, setAuthEmail] = useState("");
  const [authPassword, setAuthPassword] = useState("");
  const [authBusy, setAuthBusy] = useState(false);
  const [authError, setAuthError] = useState("");
  const [uploading, setUploading] = useState(false);
  const [sending, setSending] = useState(false);
  const [deletingItem, setDeletingItem] = useState<string | null>(null);
  const [savedDocuments, setSavedDocuments] = useState<SavedDocument[]>([]);
  const [chatHistory, setChatHistory] = useState<ChatHistoryEntry[]>([]);
  const [activeDocument, setActiveDocument] = useState<ActiveDocument | null>(
    null,
  );
  const [messages, setMessages] = useState<Message[]>([]);
  const [draft, setDraft] = useState("");
  const fileInputRef = useRef<HTMLInputElement>(null);
  const nextMessageId = useRef(0);

  function handleUnauthorized() {
    setAccessToken(null);
    setAuthUser(null);
    setSavedDocuments([]);
    setChatHistory([]);
    setActiveDocument(null);
    setMessages([]);
  }

  async function loadDocumentHistory(document: SavedDocument) {
    const response = await authenticatedFetch(
      `/api/v1/chat/${encodeURIComponent(document.document_id)}`,
      {},
      handleUnauthorized,
    );
    if (!response.ok) {
      throw new Error(await getApiError(response));
    }

    const historyBody: unknown = await response.json();
    if (!Array.isArray(historyBody) || !historyBody.every(isSavedChat)) {
      throw new Error("The API returned an invalid chat history.");
    }

    setActiveDocument({
      id: document.document_id,
      name: document.filename,
      chunks: 0,
    });

    const restoredMessages: Message[] = [];
    for (const exchange of historyBody) {
      restoredMessages.push(
        {
          id: ++nextMessageId.current,
          role: "user",
          content: exchange.question,
        },
        {
          id: ++nextMessageId.current,
          role: "assistant",
          content: exchange.answer,
        },
      );
    }
    setMessages(restoredMessages);
  }

  async function restoreWorkspace() {
    const response = await authenticatedFetch(
      "/api/v1/documents/",
      {},
      handleUnauthorized,
    );
    if (!response.ok) {
      throw new Error(await getApiError(response));
    }

    const body: unknown = await response.json();
    if (!Array.isArray(body) || !body.every(isSavedDocument)) {
      throw new Error("The API returned an invalid document list.");
    }
    setSavedDocuments(body);

    const historyResponse = await authenticatedFetch(
      "/api/v1/chat/history",
      {},
      handleUnauthorized,
    );
    if (!historyResponse.ok) {
      throw new Error(await getApiError(historyResponse));
    }

    const historyBody: unknown = await historyResponse.json();
    if (
      !Array.isArray(historyBody) ||
      !historyBody.every(isChatHistoryEntry)
    ) {
      throw new Error("The API returned an invalid chat history.");
    }
    setChatHistory(historyBody);

    const mostRecentDocument = historyBody.length
      ? body.find(
          (document) => document.document_id === historyBody[0].document_id,
        )
      : undefined;
    const initialDocument = mostRecentDocument ?? body[0];
    if (initialDocument) {
      await loadDocumentHistory(initialDocument);
    } else {
      setActiveDocument(null);
      setMessages([]);
    }
  }

  useEffect(() => {
    let active = true;
    const timeout = window.setTimeout(() => {
      if (active) {
        setAuthError("The server took too long to restore your session.");
        setAuthChecked(true);
      }
    }, 10000);

    void refreshSession()
      .then(async (session) => {
        if (!active || !session) {
          return;
        }

        setAccessToken(session.access_token);
        setAuthUser(session.user);
        setApiStatus("online");
        setAuthError("");
        await restoreWorkspace();
      })
      .catch((error: unknown) => {
        if (active) {
          setAuthError(
            error instanceof Error
              ? error.message
              : "Unable to restore your session.",
          );
        }
      })
      .finally(() => {
        if (active) {
          setAuthChecked(true);
          window.clearTimeout(timeout);
        }
      });

    return () => {
      active = false;
      window.clearTimeout(timeout);
    };
  }, []);

  async function handleAuthSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setAuthBusy(true);
    setAuthError("");

    try {
      const response = await fetch(
        `${API_BASE_URL}/api/v1/auth/${authMode}`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          credentials: "include",
          body: JSON.stringify({
            email: authEmail,
            password: authPassword,
          }),
        },
      );
      if (!response.ok) {
        throw new Error(await getApiError(response));
      }

      const session: unknown = await response.json();
      if (!isAuthSession(session)) {
        throw new Error("The API returned an invalid sign-in response.");
      }

      setAccessToken(session.access_token);
      setAuthUser(session.user);
      setAuthPassword("");
      setApiStatus("online");
      await restoreWorkspace();
    } catch (error) {
      setAuthError(
        error instanceof Error ? error.message : "Authentication failed.",
      );
    } finally {
      setAuthBusy(false);
    }
  }

  async function handleLogout() {
    try {
      const response = await authenticatedFetch(
        "/api/v1/auth/logout",
        { method: "POST" },
        handleUnauthorized,
      );
      if (!response.ok) {
        throw new Error(await getApiError(response));
      }
    } catch (error) {
      setAuthError(
        error instanceof Error ? error.message : "Could not sign out.",
      );
    } finally {
      setAccessToken(null);
      setAuthUser(null);
      setSavedDocuments([]);
      setChatHistory([]);
      setActiveDocument(null);
      setMessages([]);
    }
  }

  async function selectDocument(document: SavedDocument) {
    setMessages([]);
    try {
      await loadDocumentHistory(document);
    } catch (error) {
      setMessages([
        {
          id: ++nextMessageId.current,
          role: "assistant",
          content:
            error instanceof Error
              ? `Unable to load this document's chat history: ${error.message}`
              : "Unable to load this document's chat history.",
          isError: true,
        },
      ]);
    }
  }

  async function deleteDocument(document: SavedDocument) {
    if (
      !window.confirm(
        `Delete "${document.filename}" and all of its chat history? This cannot be undone.`,
      )
    ) {
      return;
    }

    const deletingKey = `document:${document.document_id}`;
    setDeletingItem(deletingKey);
    setAuthError("");
    try {
      const response = await authenticatedFetch(
        `/api/v1/documents/${encodeURIComponent(document.document_id)}`,
        { method: "DELETE" },
        handleUnauthorized,
      );
      if (!response.ok) {
        throw new Error(await getApiError(response));
      }

      setSavedDocuments((current) =>
        current.filter((item) => item.document_id !== document.document_id),
      );
      setChatHistory((current) =>
        current.filter((item) => item.document_id !== document.document_id),
      );
      if (activeDocument?.id === document.document_id) {
        setActiveDocument(null);
        setMessages([]);
        setDraft("");
      }
    } catch (error) {
      setAuthError(
        error instanceof Error ? error.message : "Could not delete the PDF.",
      );
    } finally {
      setDeletingItem(null);
    }
  }

  async function deleteChat(entry: ChatHistoryEntry) {
    if (!window.confirm("Delete this saved chat exchange?")) {
      return;
    }

    setDeletingItem(`chat:${entry.id}`);
    setAuthError("");
    try {
      const response = await authenticatedFetch(
        `/api/v1/chat/history/${entry.id}`,
        { method: "DELETE" },
        handleUnauthorized,
      );
      if (!response.ok) {
        throw new Error(await getApiError(response));
      }

      setChatHistory((current) =>
        current.filter((item) => item.id !== entry.id),
      );
      if (activeDocument?.id === entry.document_id) {
        const document = savedDocuments.find(
          (item) => item.document_id === entry.document_id,
        );
        if (document) {
          try {
            await loadDocumentHistory(document);
          } catch (error) {
            setAuthError(
              error instanceof Error
                ? `Chat deleted, but the remaining history could not be loaded: ${error.message}`
                : "Chat deleted, but the remaining history could not be loaded.",
            );
          }
        }
      }
    } catch (error) {
      setAuthError(
        error instanceof Error ? error.message : "Could not delete the chat.",
      );
    } finally {
      setDeletingItem(null);
    }
  }

  function openChatHistory(entry: ChatHistoryEntry) {
    setActiveDocument({
      id: entry.document_id,
      name: entry.document_name,
      chunks: 0,
    });
    setDraft("");
    setMessages([
      {
        id: ++nextMessageId.current,
        role: "user",
        content: entry.question,
      },
      {
        id: ++nextMessageId.current,
        role: "assistant",
        content: entry.answer,
      },
    ]);
  }

  async function uploadPdf(file: File) {
    if (!file.name.toLowerCase().endsWith(".pdf")) {
      setMessages([
        {
          id: ++nextMessageId.current,
          role: "assistant",
          content: "Please choose a PDF file to get started.",
          isError: true,
        },
      ]);
      return;
    }

    setUploading(true);
    setMessages([]);

    try {
      const formData = new FormData();
      formData.append("file", file);

      const response = await authenticatedFetch(
        "/api/v1/documents/upload",
        {
          method: "POST",
          body: formData,
        },
        handleUnauthorized,
      );

      if (!response.ok) {
        throw new Error(await getApiError(response));
      }

      const result = (await response.json()) as Partial<UploadResponse>;
      if (
        typeof result.document_id !== "string" ||
        typeof result.total_chunks !== "number"
      ) {
        throw new Error("The API returned an unexpected upload response.");
      }

      setActiveDocument({
        id: result.document_id,
        name: file.name,
        chunks: result.total_chunks,
      });
      setSavedDocuments((current) => [
        {
          document_id: result.document_id,
          filename: file.name,
        },
        ...current.filter(
          (document) => document.document_id !== result.document_id,
        ),
      ]);
    } catch (error) {
      setActiveDocument(null);
      setMessages([
        {
          id: ++nextMessageId.current,
          role: "assistant",
          content:
            error instanceof Error
              ? `We couldn't process this PDF: ${error.message}`
              : "We couldn't process this PDF. Please try again.",
          isError: true,
        },
      ]);
    } finally {
      setUploading(false);
      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }
    }
  }

  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    if (file) {
      void uploadPdf(file);
    }
  }

  async function sendMessage() {
    const question = draft.trim();
    if (!question || !activeDocument || sending) {
      return;
    }

    setDraft("");
    setMessages((current) => [
      ...current,
      {
        id: ++nextMessageId.current,
        role: "user",
        content: question,
      },
    ]);
    setSending(true);

    try {
      const response = await authenticatedFetch(
        "/api/v1/chat/",
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            question,
            document_id: activeDocument.id,
          }),
        },
        handleUnauthorized,
      );

      if (!response.ok) {
        throw new Error(await getApiError(response));
      }

      const result: unknown = await response.json();
      if (
        !isSavedChat(result) ||
        result.document_id !== activeDocument.id ||
        !result.answer.trim()
      ) {
        throw new Error("The API returned an empty or invalid answer.");
      }

      setChatHistory((current) => [
        {
          ...result,
          document_name: activeDocument.name,
        },
        ...current.filter((entry) => entry.id !== result.id),
      ]);
      setMessages((current) => [
        ...current,
        {
          id: ++nextMessageId.current,
          role: "assistant",
          content: result.answer,
        },
      ]);
    } catch (error) {
      setMessages((current) => [
        ...current,
        {
          id: ++nextMessageId.current,
          role: "assistant",
          content:
            error instanceof Error
              ? `I couldn't reach the chat service: ${error.message}`
              : "I couldn't reach the chat service. Please try again.",
          isError: true,
        },
      ]);
    } finally {
      setSending(false);
    }
  }

  function startNewChat() {
    setMessages([]);
    setDraft("");
  }

  if (!authChecked) {
    return <AuthLoadingScreen />;
  }

  if (!authUser) {
    return (
      <AuthScreen
        mode={authMode}
        email={authEmail}
        password={authPassword}
        busy={authBusy}
        error={authError}
        onEmailChange={setAuthEmail}
        onPasswordChange={setAuthPassword}
        onSubmit={handleAuthSubmit}
        onToggleMode={() => {
          setAuthMode(authMode === "login" ? "signup" : "login");
          setAuthError("");
        }}
      />
    );
  }

  return (
    <div className="app-shell">
      <WorkspaceSidebar
        user={authUser}
        documents={savedDocuments}
        chatHistory={chatHistory}
        activeDocument={activeDocument}
        uploading={uploading}
        deletingItem={deletingItem}
        onStartNewChat={startNewChat}
        onOpenUpload={() => fileInputRef.current?.click()}
        onSelectDocument={(document) => void selectDocument(document)}
        onSelectHistory={openChatHistory}
        onDeleteDocument={(document) => void deleteDocument(document)}
        onDeleteChat={(entry) => void deleteChat(entry)}
        onSignOut={() => void handleLogout()}
      />
      <ConversationPanel
        apiStatus={apiStatus}
        authError={authError}
        activeDocument={activeDocument}
        messages={messages}
        sending={sending}
        uploading={uploading}
        draft={draft}
        onDraftChange={setDraft}
        onSendMessage={() => void sendMessage()}
        onStartNewChat={startNewChat}
        onOpenUpload={() => fileInputRef.current?.click()}
        onFileDrop={(file) => void uploadPdf(file)}
        onSignOut={() => void handleLogout()}
      />
      <input
        ref={fileInputRef}
        className="visually-hidden"
        type="file"
        accept=".pdf,application/pdf"
        onChange={handleFileChange}
        aria-label="Choose a PDF file"
      />
    </div>
  );
}

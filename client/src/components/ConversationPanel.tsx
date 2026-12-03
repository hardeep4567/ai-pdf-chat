"use client";

import { useEffect, useRef, useState } from "react";
import type {
  DragEvent,
  FormEvent,
  KeyboardEvent,
} from "react";
import { Icon } from "./Icon";
import type { ActiveDocument, ApiStatus, Message } from "../types";

type ConversationPanelProps = {
  apiStatus: ApiStatus;
  authError: string;
  activeDocument: ActiveDocument | null;
  messages: Message[];
  sending: boolean;
  uploading: boolean;
  draft: string;
  onDraftChange: (value: string) => void;
  onSendMessage: () => void;
  onStartNewChat: () => void;
  onOpenUpload: () => void;
  onFileDrop: (file: File) => void;
  onSignOut: () => void;
};

export function ConversationPanel({
  apiStatus,
  authError,
  activeDocument,
  messages,
  sending,
  uploading,
  draft,
  onDraftChange,
  onSendMessage,
  onStartNewChat,
  onOpenUpload,
  onFileDrop,
  onSignOut,
}: ConversationPanelProps) {
  const [dragging, setDragging] = useState(false);
  const messageEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    messageEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, sending]);

  function handleDrop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    setDragging(false);
    const file = event.dataTransfer.files[0];
    if (file) {
      onFileDrop(file);
    }
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    onSendMessage();
  }

  function handleComposerKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      onSendMessage();
    }
  }

  const statusLabel =
    apiStatus === "checking"
      ? "Connecting"
      : apiStatus === "online"
        ? "API connected"
        : "API unavailable";

  return (
    <main className="main-panel">
      <header className="topbar">
        <div className="breadcrumb">
          <span>Workspace</span>
          <span className="breadcrumb-divider">/</span>
          <strong>PDF assistant</strong>
        </div>
        <div className="topbar-actions">
          <div className={`api-status ${apiStatus}`} aria-live="polite">
            <span className="status-dot" />
            {statusLabel}
          </div>
          <button
            className="mobile-signout"
            type="button"
            onClick={onSignOut}
          >
            Sign out
          </button>
        </div>
      </header>
      {authError && (
        <div className="workspace-alert" role="alert">
          {authError}
        </div>
      )}

      <section className="conversation">
        <div className="conversation-heading">
          <div>
            <span className="section-kicker">YOUR READING COMPANION</span>
            <h1>PDF assistant</h1>
          </div>
          <button
            className="new-chat-button"
            type="button"
            onClick={onStartNewChat}
          >
            <Icon name="plus" size={16} />
            <span>New chat</span>
          </button>
        </div>

        <div
          className={`conversation-content${dragging ? " dragging" : ""}`}
          onDragOver={(event) => {
            event.preventDefault();
            setDragging(true);
          }}
          onDragLeave={(event) => {
            const nextTarget = event.relatedTarget;
            if (
              !(nextTarget instanceof Node) ||
              !event.currentTarget.contains(nextTarget)
            ) {
              setDragging(false);
            }
          }}
          onDrop={handleDrop}
        >
          {!activeDocument ? (
            <div className="welcome-panel">
              <div className="welcome-icon">
                <Icon name="sparkle" size={25} />
              </div>
              <span className="section-kicker">LESS SEARCHING, MORE KNOWING</span>
              <h2>
                Your PDF has
                <br />
                <span>the answers.</span>
              </h2>
              <p className="welcome-description">
                Add a document and ask anything. Get clear answers grounded in
                what you&apos;ve uploaded.
              </p>

              <button
                className={`upload-dropzone${uploading ? " is-uploading" : ""}`}
                type="button"
                onClick={onOpenUpload}
                disabled={uploading}
                aria-label="Choose a PDF to upload"
              >
                <span className="upload-icon">
                  {uploading ? (
                    <span className="spinner" />
                  ) : (
                    <Icon name="upload" size={21} />
                  )}
                </span>
                <strong>
                  {uploading ? "Reading your PDF..." : "Drop your PDF here"}
                </strong>
                <span>
                  {uploading
                    ? "This can take a moment"
                    : "or click to browse · PDF files"}
                </span>
              </button>

              <div className="privacy-note">
                <span className="privacy-lock">✓</span>
                PDF content is processed by your configured AI service
              </div>

              {messages.map((message) => (
                <div
                  className={`upload-error${message.isError ? " visible" : ""}`}
                  role="alert"
                  key={message.id}
                >
                  {message.content}
                </div>
              ))}
            </div>
          ) : messages.length === 0 ? (
            <div className="ready-panel">
              <div className="welcome-icon">
                <Icon name="sparkle" size={25} />
              </div>
              <span className="section-kicker">DOCUMENT READY</span>
              <h2>
                Let&apos;s get into
                <br />
                <span>the details.</span>
              </h2>
              <p className="welcome-description">
                Ask a question about <strong>{activeDocument.name}</strong>, or
                try one of these:
              </p>
              <div className="suggestion-list">
                {[
                  "Give me a quick summary",
                  "What are the key takeaways?",
                  "What should I pay attention to?",
                ].map((suggestion) => (
                  <button
                    className="suggestion"
                    key={suggestion}
                    type="button"
                    onClick={() => onDraftChange(suggestion)}
                  >
                    <span>{suggestion}</span>
                    <Icon name="arrow" size={16} />
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <div className="message-list" aria-live="polite">
              {messages.map((message) => (
                <article
                  className={`message-row ${message.role}${message.isError ? " error" : ""}`}
                  key={message.id}
                >
                  {message.role === "assistant" && (
                    <span className="assistant-avatar">
                      <Icon name="sparkle" size={17} />
                    </span>
                  )}
                  <div className="message-body">
                    <span className="message-author">
                      {message.role === "user" ? "You" : "PageTurn"}
                    </span>
                    <p>{message.content}</p>
                  </div>
                </article>
              ))}
              {sending && (
                <article className="message-row assistant">
                  <span className="assistant-avatar">
                    <Icon name="sparkle" size={17} />
                  </span>
                  <div className="message-body">
                    <span className="message-author">PageTurn</span>
                    <div className="typing-indicator" aria-label="Thinking">
                      <span />
                      <span />
                      <span />
                    </div>
                  </div>
                </article>
              )}
              <div ref={messageEndRef} />
            </div>
          )}
        </div>

        {activeDocument && (
          <form className="composer" onSubmit={handleSubmit}>
            <textarea
              aria-label="Ask a question about your PDF"
              placeholder="Ask anything about your document..."
              value={draft}
              onChange={(event) => onDraftChange(event.target.value)}
              onKeyDown={handleComposerKeyDown}
              rows={1}
              disabled={sending}
            />
            <div className="composer-footer">
              <span>Answers are based on your uploaded document</span>
              <button
                className="send-button"
                type="submit"
                disabled={!draft.trim() || sending}
                aria-label="Send message"
              >
                <Icon name="send" size={17} />
              </button>
            </div>
          </form>
        )}
      </section>
    </main>
  );
}

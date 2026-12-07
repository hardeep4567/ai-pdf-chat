"use client";

import { Icon } from "./Icon";
import type { AuthUser } from "../lib/api";
import type {
  ActiveDocument,
  ChatHistoryEntry,
  SavedDocument,
} from "../types";

type WorkspaceSidebarProps = {
  user: AuthUser;
  documents: SavedDocument[];
  chatHistory: ChatHistoryEntry[];
  activeDocument: ActiveDocument | null;
  uploading: boolean;
  deletingItem: string | null;
  onStartNewChat: () => void;
  onOpenUpload: () => void;
  onSelectDocument: (document: SavedDocument) => void;
  onSelectHistory: (entry: ChatHistoryEntry) => void;
  onDeleteDocument: (document: SavedDocument) => void;
  onDeleteChat: (entry: ChatHistoryEntry) => void;
  onSignOut: () => void;
};

export function WorkspaceSidebar({
  user,
  documents,
  chatHistory,
  activeDocument,
  uploading,
  deletingItem,
  onStartNewChat,
  onOpenUpload,
  onSelectDocument,
  onSelectHistory,
  onDeleteDocument,
  onDeleteChat,
  onSignOut,
}: WorkspaceSidebarProps) {
  return (
    <aside className="sidebar">
      <a className="brand" href="/" aria-label="PageTurn home">
        <span className="brand-mark">
          <Icon name="sparkle" size={21} />
        </span>
        <span>pageturn</span>
      </a>

      <div className="sidebar-section-label">WORKSPACE</div>
      <button className="sidebar-link active" onClick={onStartNewChat}>
        <Icon name="sparkle" size={18} />
        <span>PDF assistant</span>
      </button>

      <div className="documents-heading">
        <span className="sidebar-section-label">YOUR DOCUMENTS</span>
        <button
          className="icon-button"
          type="button"
          aria-label="Upload another PDF"
          onClick={onOpenUpload}
          disabled={uploading}
        >
          <Icon name="plus" size={17} />
        </button>
      </div>

      {documents.length > 0 ? (
        <div className="saved-document-list">
          {documents.map((document) => {
            const deleting =
              deletingItem === `document:${document.document_id}`;
            return (
              <div className="document-row" key={document.document_id}>
                <button
                  className={`document-card document-select${activeDocument?.id === document.document_id ? " selected" : ""}`}
                  type="button"
                  onClick={() => onSelectDocument(document)}
                  disabled={deleting}
                >
                  <span className="document-icon">
                    <Icon name="file" size={18} />
                  </span>
                  <span className="document-details">
                    <span className="document-name">{document.filename}</span>
                    <span className="document-meta">Saved PDF</span>
                  </span>
                  {activeDocument?.id === document.document_id && (
                    <span className="document-ready" aria-label="Selected">
                      <Icon name="check" size={15} />
                    </span>
                  )}
                </button>
                <button
                  className="delete-button"
                  type="button"
                  aria-label={`Delete document ${document.filename}`}
                  title="Delete document and its chat history"
                  onClick={() => onDeleteDocument(document)}
                  disabled={deleting}
                >
                  <Icon name="trash" size={15} />
                </button>
              </div>
            );
          })}
        </div>
      ) : (
        <p className="empty-sidebar-copy">Your uploaded PDF will appear here.</p>
      )}

      <div className="chat-history-heading">
        <span className="sidebar-section-label">CHAT HISTORY</span>
        {chatHistory.length > 0 && (
          <span className="chat-history-count">{chatHistory.length}</span>
        )}
      </div>
      {chatHistory.length > 0 ? (
        <div className="chat-history-list">
          {chatHistory.map((entry) => {
            const deleting = deletingItem === `chat:${entry.id}`;
            return (
              <div className="chat-history-row" key={entry.id}>
                <button
                  className="chat-history-entry"
                  type="button"
                  onClick={() => onSelectHistory(entry)}
                  disabled={deleting}
                >
                  <span className="chat-history-question">
                    {entry.question}
                  </span>
                  <span className="chat-history-document">
                    {entry.document_name}
                  </span>
                </button>
                <button
                  className="delete-button"
                  type="button"
                  aria-label="Delete chat"
                  title="Delete this chat exchange"
                  onClick={() => onDeleteChat(entry)}
                  disabled={deleting}
                >
                  <Icon name="trash" size={15} />
                </button>
              </div>
            );
          })}
        </div>
      ) : (
        <p className="empty-sidebar-copy">
          Your saved questions will appear here.
        </p>
      )}

      <div className="sidebar-footer">
        <span className="privacy-icon">
          <Icon name="check" size={15} />
        </span>
        <span>
          <strong>Your PDF powers each answer.</strong>
          <small>Processed by your configured AI service.</small>
        </span>
      </div>
      <div className="account-footer">
        <span className="account-avatar">
          {user.email.slice(0, 1).toUpperCase()}
        </span>
        <span className="account-details">
          <strong>{user.email}</strong>
          <small>Signed in</small>
        </span>
        <button type="button" onClick={onSignOut}>
          Sign out
        </button>
      </div>
    </aside>
  );
}

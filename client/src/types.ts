export type ApiStatus = "checking" | "online" | "offline";
export type AuthMode = "login" | "signup";

export type Message = {
  id: number;
  role: "user" | "assistant";
  content: string;
  isError?: boolean;
};

export type ActiveDocument = {
  id: string;
  name: string;
  chunks: number;
};

export type SavedDocument = {
  document_id: string;
  filename: string;
  uploaded_at?: string;
};

export type ChatHistoryEntry = {
  id: number;
  document_id: string;
  document_name: string;
  question: string;
  answer: string;
  created_at: string;
};

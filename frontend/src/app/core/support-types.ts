export interface Source {
  documentId: string;
  title: string;
}

export interface FaqItem {
  id: string;
  category: string;
  question: string;
  answer: string;
  source: Source;
}

export interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
}

export interface ChatRequest {
  message: string;
  history: ChatMessage[];
}

export type ChatEvent =
  | { type: 'delta'; text: string }
  | { type: 'done'; outcome: 'answered' | 'no_context'; sources: Source[] }
  | { type: 'error'; code: string; message: string };

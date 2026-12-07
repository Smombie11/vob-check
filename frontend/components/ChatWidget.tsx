'use client';

import { apiUrl } from '@/lib/api';
import { useParams } from 'next/navigation';
import { useEffect, useState } from 'react';

type ChatMessage = {
  id: string;
  document_id: string | null;
  role: 'user' | 'assistant';
  content: string;
  created_at: string;
};

type ChatWidgetProps = {
  documentId?: string | null;
};

export function ChatWidget({ documentId: propDocumentId }: ChatWidgetProps) {
  const params = useParams<{ id?: string }>();
  const documentId = propDocumentId ?? params?.id ?? null;

  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [isLoadingHistory, setIsLoadingHistory] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');

  const loadHistory = async (): Promise<void> => {
    setIsLoadingHistory(true);
    setErrorMessage('');

    try {
      const url = new URL(apiUrl('/chat/history'), window.location.origin);
      if (documentId) {
        url.searchParams.set('document_id', documentId);
      }

      const response = await fetch(url.toString(), {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      if (!response.ok) {
        throw new Error('Chat-Verlauf konnte nicht geladen werden.');
      }

      const data: ChatMessage[] = await response.json();
      setMessages(data);
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : 'Fehler beim Laden des Verlaufs.');
    } finally {
      setIsLoadingHistory(false);
    }
  };

  const handleSend = async (): Promise<void> => {
    const trimmed = input.trim();
    if (!trimmed) {
      setErrorMessage('Bitte geben Sie eine Frage ein.');
      return;
    }

    setIsLoading(true);
    setErrorMessage('');

    const optimisticUserMessage: ChatMessage = {
      id: `temp-user-${Date.now()}`,
      document_id: documentId ?? null,
      role: 'user',
      content: trimmed,
      created_at: new Date().toISOString(),
    };

    setMessages((previous) => [...previous, optimisticUserMessage]);
    const currentQuestion = trimmed;
    setInput('');

    try {
      const response = await fetch(apiUrl('/chat/ask'), {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          question: currentQuestion,
          document_id: documentId ?? null,
        }),
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(
          typeof errorData?.detail === 'string'
            ? errorData.detail
            : 'Die Anfrage konnte nicht verarbeitet werden.',
        );
      }

      const assistantMessage: ChatMessage = await response.json();
      setMessages((previous) => [...previous, assistantMessage]);
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : 'Fehler beim Senden der Frage.');
    } finally {
      setIsLoading(false);
    }
  };

  const handleClear = async (): Promise<void> => {
    const confirmed = window.confirm('Chat-Verlauf löschen?');
    if (!confirmed) {
      return;
    }

    try {
      const url = new URL(apiUrl('/chat/history'), window.location.origin);
      if (documentId) {
        url.searchParams.set('document_id', documentId);
      }

      const response = await fetch(url.toString(), {
        method: 'DELETE',
      });

      if (!response.ok) {
        throw new Error('Verlauf konnte nicht gelöscht werden.');
      }

      setMessages([]);
      setErrorMessage('');
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : 'Fehler beim Löschen des Verlaufs.');
    }
  };

  useEffect(() => {
    if (isOpen) {
      loadHistory();
    }
  }, [isOpen, documentId]);

  const examplePrompts = [
    'Welche Positionen haben die größten Abweichungen?',
    'Fasse mir die Rechnung zusammen.',
    'Was bedeutet § 2 Abs. 3 VOB/B?',
  ];

  return (
    <>
      <button
        type="button"
        onClick={() => setIsOpen(!isOpen)}
        className="fixed bottom-6 right-6 z-50 flex h-14 w-14 items-center justify-center rounded-full bg-blue-600 text-2xl text-white shadow-lg transition hover:bg-blue-700"
        title="KI-Assistent"
      >
        {isOpen ? '✕' : '💬'}
      </button>

      {isOpen && (
        <div className="fixed bottom-24 right-6 z-40 flex h-[600px] w-96 flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl">
          <div className="flex items-center justify-between border-b border-slate-200 bg-slate-50 px-4 py-3">
            <div>
              <h3 className="text-base font-semibold text-slate-900">🤖 KI-Assistent</h3>
              <p className="text-xs text-slate-500">Frag zu deinen Dokumenten</p>
            </div>

            <button
              type="button"
              onClick={handleClear}
              className="flex items-center gap-1 rounded-md border border-red-300 bg-red-50 px-2.5 py-1.5 text-xs font-medium text-red-700 transition hover:bg-red-100"
              title="Chat-Verlauf löschen"
            >
              🗑️ Löschen
            </button>
          </div>

          <div className="flex-1 overflow-y-auto bg-slate-50 p-4">
            {errorMessage && (
              <div className="mb-3 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">
                {errorMessage}
              </div>
            )}

            {isLoadingHistory && (
              <div className="text-sm text-slate-500">Lädt Verlauf...</div>
            )}

            {!isLoadingHistory && messages.length === 0 && (
              <div className="space-y-3 text-sm text-slate-600">
                <p className="font-medium text-slate-700">Beispiele:</p>
                <ul className="space-y-2">
                  {examplePrompts.map((prompt) => (
                    <li key={prompt}>
                      <button
                        type="button"
                        onClick={() => setInput(prompt)}
                        className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-left text-slate-700 hover:bg-slate-100"
                      >
                        • {prompt}
                      </button>
                    </li>
                  ))}
                </ul>
              </div>
            )}

            <div className="space-y-3">
              {messages.map((message) => (
                <div
                  key={message.id}
                  className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}
                >
                  <div
                    className={`max-w-[85%] rounded-2xl px-3 py-2 text-sm ${
                      message.role === 'user'
                        ? 'bg-blue-600 text-white'
                        : 'bg-slate-200 text-slate-800'
                    }`}
                  >
                    <p className="whitespace-pre-wrap">{message.content}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="border-t border-slate-200 bg-white p-3">
            <div className="mb-2 flex items-center justify-between text-xs text-slate-500">
              {isLoading ? <span>🤖 Denkt nach...</span> : <span>Bereit</span>}
            </div>

            <div className="flex gap-2">
              <input
                type="text"
                value={input}
                onChange={(event) => setInput(event.target.value)}
                onKeyDown={(event) => {
                  if (event.key === 'Enter') {
                    void handleSend();
                  }
                }}
                placeholder="Stelle eine Frage..."
                className="flex-1 rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-sm text-slate-900 outline-none transition focus:border-blue-500 focus:bg-white"
              />

              <button
                type="button"
                onClick={handleClear}
                title="Chat-Verlauf löschen"
                className="flex h-full items-center justify-center rounded-xl border border-red-300 bg-red-50 px-3 text-red-700 transition hover:bg-red-100"
              >
                🗑️
              </button>

              <button
                type="button"
                onClick={() => void handleSend()}
                disabled={isLoading || !input.trim()}
                className="rounded-xl bg-blue-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-slate-300"
              >
                Senden
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}


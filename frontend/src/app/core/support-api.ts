import { Injectable } from '@angular/core';
import { parseSse, SseMessage } from './sse-parser';
import { ChatEvent, ChatRequest, FaqItem } from './support-types';

export const UNAVAILABLE_MESSAGE =
  'O atendimento está indisponível no momento. Tente de novo em instantes.';
export const INCOMPLETE_MESSAGE = 'Não foi possível concluir a resposta. Tente de novo.';

/**
 * Espera pelo cabeçalho. Antes dele a API pode gastar até 30 s na reescrita e 60 s na busca, e o
 * proxy só repassa o cabeçalho com o primeiro dado, que pode ser o ping de 15 s.
 */
const HEADERS_TIMEOUT_MS = 120_000;
/** Silêncio máximo depois do cabeçalho: a API manda um ping a cada 15 s. */
const IDLE_TIMEOUT_MS = 45_000;

/** Erro cuja mensagem pode ser mostrada ao cliente. */
export class SupportApiError extends Error {
  constructor(
    message: string,
    readonly code: string,
  ) {
    super(message);
  }
}

@Injectable({ providedIn: 'root' })
export class SupportApi {
  async getFaq(): Promise<FaqItem[]> {
    const response = await request('/api/faq');
    try {
      return ((await response.json()) as { items: FaqItem[] }).items;
    } catch {
      throw unavailable();
    }
  }

  /**
   * Termina depois de `done` ou `error`. Stream sem evento final, ou sem nenhum dado por tempo
   * demais, lança `SupportApiError`.
   */
  async *chat(body: ChatRequest, signal: AbortSignal): AsyncGenerator<ChatEvent> {
    const timeout = new AbortController();
    let timer = setTimeout(() => timeout.abort(), HEADERS_TIMEOUT_MS);
    const renewTimeout = () => {
      clearTimeout(timer);
      timer = setTimeout(() => timeout.abort(), IDLE_TIMEOUT_MS);
    };

    try {
      const response = await request('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Accept: 'text/event-stream' },
        body: JSON.stringify(body),
        signal: AbortSignal.any([signal, timeout.signal]),
      });
      const isEventStream = response.headers.get('Content-Type')?.startsWith('text/event-stream');
      if (!response.body || !isEventStream) {
        throw unavailable();
      }

      renewTimeout();
      for await (const message of parseSse(readChunks(response.body, renewTimeout))) {
        const event = toChatEvent(message);
        if (event) {
          yield event;
          if (event.type !== 'delta') {
            return;
          }
        }
      }
      throw incomplete();
    } finally {
      clearTimeout(timer);
    }
  }
}

async function request(url: string, init?: RequestInit): Promise<Response> {
  let response: Response;
  try {
    response = await fetch(url, init);
  } catch {
    throw unavailable();
  }
  if (!response.ok) {
    throw await toApiError(response);
  }
  return response;
}

async function toApiError(response: Response): Promise<SupportApiError> {
  // O 502 do proxy vem em text/plain e sem corpo: só o problem+json tem texto para o cliente.
  if (response.headers.get('Content-Type')?.startsWith('application/problem+json')) {
    try {
      const problem = (await response.json()) as { detail?: unknown; code?: unknown };
      if (typeof problem.detail === 'string' && typeof problem.code === 'string') {
        return new SupportApiError(problem.detail, problem.code);
      }
    } catch {
      // Corpo ilegível: vale a mensagem genérica.
    }
  }
  return unavailable();
}

// O Safari só itera ReadableStream com `for await` em versões recentes.
async function* readChunks(
  body: ReadableStream<Uint8Array>,
  onChunk: () => void,
): AsyncGenerator<Uint8Array> {
  const reader = body.getReader();
  try {
    for (;;) {
      const { done, value } = await reader.read();
      if (done) {
        return;
      }
      onChunk();
      yield value;
    }
  } catch {
    throw incomplete();
  } finally {
    reader.cancel().catch(() => undefined);
  }
}

function toChatEvent({ event, data }: SseMessage): ChatEvent | null {
  if (event !== 'delta' && event !== 'done' && event !== 'error') {
    return null;
  }
  try {
    return { ...JSON.parse(data), type: event } as ChatEvent;
  } catch {
    throw incomplete();
  }
}

function unavailable(): SupportApiError {
  return new SupportApiError(UNAVAILABLE_MESSAGE, 'unavailable');
}

function incomplete(): SupportApiError {
  return new SupportApiError(INCOMPLETE_MESSAGE, 'incomplete');
}

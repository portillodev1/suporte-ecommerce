export interface SseMessage {
  event: string;
  data: string;
}

/**
 * Converte os bytes de um `text/event-stream` em mensagens.
 * Um evento sem a linha em branco final é descartado, como manda o padrão SSE.
 */
export async function* parseSse(chunks: AsyncIterable<Uint8Array>): AsyncGenerator<SseMessage> {
  const decoder = new TextDecoder();
  let buffer = '';
  let event = '';
  let data: string[] = [];

  for await (const chunk of chunks) {
    buffer += decoder.decode(chunk, { stream: true });
    // Um `\r` no fim do bloco pode ser a primeira metade de `\r\n`: espera o próximo bloco.
    const lines = buffer.split(/\r\n|\n|\r(?!$)/);
    buffer = lines.pop() ?? '';

    for (const line of lines) {
      if (line === '') {
        if (data.length > 0) {
          yield { event: event || 'message', data: data.join('\n') };
        }
        event = '';
        data = [];
        continue;
      }
      const colon = line.indexOf(':');
      const field = colon === -1 ? line : line.slice(0, colon);
      const value = colon === -1 ? '' : line.slice(colon + 1).replace(/^ /, '');
      if (field === 'event') {
        event = value;
      } else if (field === 'data') {
        data.push(value);
      }
    }
  }
}

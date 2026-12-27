import { parseSse, SseMessage } from './sse-parser';

async function* chunksOf(...chunks: (string | Uint8Array)[]): AsyncGenerator<Uint8Array> {
  const encoder = new TextEncoder();
  for (const chunk of chunks) {
    yield typeof chunk === 'string' ? encoder.encode(chunk) : chunk;
  }
}

async function parseAll(...chunks: (string | Uint8Array)[]): Promise<SseMessage[]> {
  const messages: SseMessage[] = [];
  for await (const message of parseSse(chunksOf(...chunks))) {
    messages.push(message);
  }
  return messages;
}

describe('parseSse', () => {
  it('should read several events from one chunk', async () => {
    expect(await parseAll('event: delta\ndata: {"a":1}\n\nevent: done\ndata: {"b":2}\n\n')).toEqual(
      [
        { event: 'delta', data: '{"a":1}' },
        { event: 'done', data: '{"b":2}' },
      ],
    );
  });

  it('should join an event split at any byte, with LF or CRLF and multibyte characters', async () => {
    for (const eol of ['\n', '\r\n']) {
      const text = `event: delta${eol}data: {"text":"São até R$ 50 €"}${eol}${eol}`;
      const bytes = new TextEncoder().encode(text);
      for (let cut = 1; cut < bytes.length; cut++) {
        expect(await parseAll(bytes.slice(0, cut), bytes.slice(cut))).toEqual([
          { event: 'delta', data: '{"text":"São até R$ 50 €"}' },
        ]);
      }
    }
  });

  it('should ignore ping comments between and inside events', async () => {
    expect(await parseAll(': ping\n\n', 'event: delta\n: ping\ndata: x\n\n', ': ping\n\n')).toEqual(
      [{ event: 'delta', data: 'x' }],
    );
  });

  it('should join multiple data lines with a line break', async () => {
    expect(await parseAll('event: delta\ndata: a\ndata: b\n\n')).toEqual([
      { event: 'delta', data: 'a\nb' },
    ]);
  });

  it('should discard an event cut before the blank line', async () => {
    expect(await parseAll('event: delta\ndata: a\n\nevent: done\ndata: {"out')).toEqual([
      { event: 'delta', data: 'a' },
    ]);
  });

  it('should deliver an event before the next chunk arrives', async () => {
    let secondChunkRequested = false;
    async function* source(): AsyncGenerator<Uint8Array> {
      yield new TextEncoder().encode('event: delta\ndata: a\n\n');
      secondChunkRequested = true;
    }

    const first = await parseSse(source()).next();

    expect(first.value).toEqual({ event: 'delta', data: 'a' });
    expect(secondChunkRequested).toBe(false);
  });
});

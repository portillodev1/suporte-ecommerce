import { SupportApi, SupportApiError } from './support-api';
import { ChatEvent } from './support-types';

const GENERIC = 'O atendimento está indisponível no momento. Tente de novo em instantes.';
const INCOMPLETE = 'Não foi possível concluir a resposta. Tente de novo.';

const DELTA = 'event: delta\ndata: {"text":"Até 7 dias."}\n\n';
const DONE =
  'event: done\ndata: {"outcome":"answered","sources":[{"documentId":"devolucao","title":"Devolução e arrependimento"}]}\n\n';

function sse(text: string): Response {
  return new Response(text, { headers: { 'Content-Type': 'text/event-stream; charset=utf-8' } });
}

function problem(status: number, code: string, detail: string): Response {
  return new Response(
    JSON.stringify({ type: 'about:blank', title: 'Erro', status, detail, code }),
    {
      status,
      headers: { 'Content-Type': 'application/problem+json' },
    },
  );
}

describe('SupportApi', () => {
  const fetchMock = vi.fn<typeof fetch>();
  const api = new SupportApi();

  beforeEach(() => {
    fetchMock.mockReset();
    vi.stubGlobal('fetch', fetchMock);
  });

  afterEach(() => vi.unstubAllGlobals());

  async function chat(signal = new AbortController().signal) {
    const events: ChatEvent[] = [];
    let error: unknown;
    try {
      for await (const event of api.chat({ message: 'Oi', history: [] }, signal)) {
        events.push(event);
      }
    } catch (caught) {
      error = caught;
    }
    return { events, error: error as SupportApiError | undefined };
  }

  it('should return the FAQ items', async () => {
    const items = [
      {
        id: 'devolucao-1',
        category: 'Trocas e devoluções',
        question: 'Qual é o prazo?',
        answer: '7 dias.',
        source: { documentId: 'devolucao', title: 'Devolução' },
      },
    ];
    fetchMock.mockResolvedValue(Response.json({ items }));

    expect(await api.getFaq()).toEqual(items);
    expect(fetchMock.mock.calls[0][0]).toBe('/api/faq');
  });

  it('should post the message, the history and the abort signal', async () => {
    fetchMock.mockResolvedValue(sse(DELTA + DONE));
    const { signal } = new AbortController();
    const body = { message: 'E se for presente?', history: [{ role: 'user', content: 'Oi' }] };

    await api.chat(body as Parameters<SupportApi['chat']>[0], signal).next();

    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe('/api/chat');
    expect(init?.method).toBe('POST');
    expect(new Headers(init?.headers).get('Content-Type')).toBe('application/json');
    expect(JSON.parse(init?.body as string)).toEqual(body);
    expect(init?.signal).toBe(signal);
  });

  it('should yield delta and done events', async () => {
    fetchMock.mockResolvedValue(sse(`: ping\n\n${DELTA}${DONE}`));

    expect(await chat()).toEqual({
      events: [
        { type: 'delta', text: 'Até 7 dias.' },
        {
          type: 'done',
          outcome: 'answered',
          sources: [{ documentId: 'devolucao', title: 'Devolução e arrependimento' }],
        },
      ],
      error: undefined,
    });
  });

  it('should yield the error event as the last one', async () => {
    fetchMock.mockResolvedValue(
      sse(`${DELTA}event: error\ndata: {"code":"llm_timeout","message":"Demorou."}\n\n`),
    );

    const { events, error } = await chat();

    expect(events.at(-1)).toEqual({ type: 'error', code: 'llm_timeout', message: 'Demorou.' });
    expect(error).toBeUndefined();
  });

  it.each([
    ['no final event', DELTA],
    ['a final event cut in half', `${DELTA}event: done\ndata: {"outcome":"answ`],
  ])('should fail after the partial text when the stream ends with %s', async (_, text) => {
    fetchMock.mockResolvedValue(sse(text));

    const { events, error } = await chat();

    expect(events).toEqual([{ type: 'delta', text: 'Até 7 dias.' }]);
    expect(error?.message).toBe(INCOMPLETE);
  });

  it('should fail after the partial text when the connection drops', async () => {
    let sent = false;
    const body = new ReadableStream<Uint8Array>({
      pull(controller) {
        if (sent) {
          controller.error(new TypeError('network error'));
        } else {
          sent = true;
          controller.enqueue(new TextEncoder().encode(DELTA));
        }
      },
    });
    fetchMock.mockResolvedValue(
      new Response(body, { headers: { 'Content-Type': 'text/event-stream' } }),
    );

    const { events, error } = await chat();

    expect(events).toEqual([{ type: 'delta', text: 'Até 7 dias.' }]);
    expect(error?.message).toBe(INCOMPLETE);
  });

  it('should expose detail and code of a problem+json response', async () => {
    fetchMock.mockResolvedValue(problem(503, 'not_ready', 'O atendimento está iniciando.'));

    const { error } = await chat();

    expect(error).toBeInstanceOf(SupportApiError);
    expect(error?.code).toBe('not_ready');
    expect(error?.message).toBe('O atendimento está iniciando.');
  });

  it.each([
    [
      'a 502 text/plain without body',
      () => new Response(null, { status: 502, headers: { 'Content-Type': 'text/plain' } }),
    ],
    ['an error in plain JSON', () => Response.json({ detail: 'Not Found' }, { status: 404 })],
    [
      'an unreadable problem+json',
      () =>
        new Response('{', {
          status: 500,
          headers: { 'Content-Type': 'application/problem+json' },
        }),
    ],
    ['a 200 that is not an event stream', () => new Response('<html></html>')],
  ])('should use the generic message for %s', async (_, respond) => {
    fetchMock.mockImplementation(async () => respond());

    expect((await chat()).error?.message).toBe(GENERIC);
    await expect(api.getFaq()).rejects.toThrow(GENERIC);
  });

  it('should use the generic message when the network fails', async () => {
    fetchMock.mockRejectedValue(new TypeError('Failed to fetch'));

    expect((await chat()).error?.message).toBe(GENERIC);
    await expect(api.getFaq()).rejects.toThrow(GENERIC);
  });
});

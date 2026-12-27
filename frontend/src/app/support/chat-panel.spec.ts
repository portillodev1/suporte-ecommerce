import { ComponentFixture, TestBed } from '@angular/core/testing';
import { SupportApi, SupportApiError } from '../core/support-api';
import { ChatEvent, ChatRequest, Source } from '../core/support-types';
import { ChatPanel } from './chat-panel';
import { CONTACT_EMAIL, CONTACT_REPLY_TIME } from './contact';

const GENERIC = 'O atendimento está indisponível no momento. Tente de novo em instantes.';
const REFUSAL = 'Não encontrei essa informação nos documentos da loja.';
const DEVOLUCAO: Source = { documentId: 'devolucao', title: 'Devolução e arrependimento' };

/** Uma chamada a `chat()` controlada pelo teste, evento a evento. */
class FakeCall {
  private readonly queue: (ChatEvent | Error | 'end')[] = [];
  private wake: () => void = () => undefined;

  constructor(
    readonly request: ChatRequest,
    readonly signal: AbortSignal,
  ) {
    signal.addEventListener('abort', () => this.push(new DOMException('Aborted', 'AbortError')));
  }

  push(step: ChatEvent | Error | 'end'): void {
    this.queue.push(step);
    this.wake();
  }

  async *events(): AsyncGenerator<ChatEvent> {
    for (;;) {
      const step = this.queue.shift();
      if (step === undefined) {
        await new Promise<void>((resolve) => (this.wake = resolve));
      } else if (step === 'end') {
        return;
      } else if (step instanceof Error) {
        throw step;
      } else {
        yield step;
      }
    }
  }
}

describe('ChatPanel', () => {
  let calls: FakeCall[];
  let fixture: ComponentFixture<ChatPanel>;
  let element: HTMLElement;

  beforeEach(async () => {
    // O jsdom não implementa rolagem.
    Element.prototype.scrollIntoView = vi.fn();
    calls = [];
    const api: Pick<SupportApi, 'chat'> = {
      chat: (request, signal) => {
        const call = new FakeCall(request, signal);
        calls.push(call);
        return call.events();
      },
    };
    TestBed.configureTestingModule({ providers: [{ provide: SupportApi, useValue: api }] });
    fixture = TestBed.createComponent(ChatPanel);
    element = fixture.nativeElement;
    document.body.append(element);
    await fixture.whenStable();
  });

  const textarea = () => element.querySelector('textarea')!;
  const log = () => element.querySelector('.log')!;
  const status = () => element.querySelector('[role=status]')!.textContent;
  const button = (name: string) =>
    [...element.querySelectorAll('button')].find((b) => b.textContent?.trim() === name);

  async function settle(): Promise<void> {
    await new Promise((resolve) => setTimeout(resolve));
    await fixture.whenStable();
  }

  async function type(text: string): Promise<void> {
    textarea().value = text;
    textarea().dispatchEvent(new Event('input'));
    await fixture.whenStable();
  }

  async function press(init: KeyboardEventInit = {}): Promise<void> {
    textarea().dispatchEvent(
      new KeyboardEvent('keydown', { key: 'Enter', cancelable: true, ...init }),
    );
    await settle();
  }

  async function ask(text: string): Promise<FakeCall> {
    await type(text);
    await press();
    return calls.at(-1)!;
  }

  async function emit(call: FakeCall, ...steps: (ChatEvent | Error)[]): Promise<void> {
    steps.forEach((step) => call.push(step));
    if (steps.some((step) => !(step instanceof Error) && step.type !== 'delta')) {
      call.push('end');
    }
    await settle();
  }

  const delta = (text: string): ChatEvent => ({ type: 'delta', text });
  const answered = (...sources: Source[]): ChatEvent => ({
    type: 'done',
    outcome: 'answered',
    sources,
  });
  const noContext: ChatEvent = { type: 'done', outcome: 'no_context', sources: [] };
  const contact = () => element.querySelector('.answer .contact');

  it('should say on opening that it does not look up orders and give the e-mail', () => {
    const welcome = element.querySelector('.welcome')!;

    expect(welcome.textContent).toContain('Não consulto pedidos.');
    expect(welcome.querySelector('a')?.textContent).toBe(CONTACT_EMAIL);
    expect(welcome.querySelector('a')?.getAttribute('href')).toBe(`mailto:${CONTACT_EMAIL}`);
    // O foco vai direto para o campo: sem a descrição, o leitor de tela pularia a abertura.
    // A saudação fica de fora: a descrição pode ser relida a cada volta ao campo.
    const description = textarea()
      .getAttribute('aria-describedby')!
      .split(' ')
      .map((id) => element.querySelector(`#${id}`)!.textContent.trim())
      .join(' ');
    expect(description).toContain(
      `Não consulto pedidos. Para isso, escreva para ${CONTACT_EMAIL}.`,
    );
    expect(description).toContain('assistente virtual');
    expect(description).not.toContain('Olá');
  });

  it('should show and announce the contact with a refusal', async () => {
    const call = await ask('Cadê o pedido 48213?');
    await emit(call, delta(REFUSAL));
    expect(contact()).toBeNull();

    await emit(call, noContext);

    const link = contact()?.querySelector('a');
    expect(link?.textContent).toBe(CONTACT_EMAIL);
    expect(link?.getAttribute('href')).toBe(`mailto:${CONTACT_EMAIL}`);
    expect(link?.tabIndex).toBe(0);
    const text = `Escreva para ${CONTACT_EMAIL}. A resposta chega em ${CONTACT_REPLY_TIME}.`;
    expect(contact()?.textContent?.trim()).toBe(text);
    expect(status()).toBe(`Resposta: ${REFUSAL} ${text}`);
  });

  it('should not show the contact with an answer, an error or a stopped answer', async () => {
    await emit(await ask('Respondida'), delta('7 dias.'), answered(DEVOLUCAO));
    expect(status()).not.toContain(CONTACT_EMAIL);
    await emit(await ask('Com erro'), delta(REFUSAL), new SupportApiError(GENERIC, 'x'));
    expect(status()).toBe(GENERIC);
    await emit(await ask('Vazia'), noContext);
    await emit(await ask('Interrompida'), delta(REFUSAL));
    button('Parar')!.click();
    await settle();

    expect(element.querySelectorAll('.answer')).toHaveLength(4);
    expect(contact()).toBeNull();
  });

  it('should show the contact with each refusal of the same conversation', async () => {
    await emit(await ask('Primeira'), delta(REFUSAL), noContext);
    await emit(await ask('Segunda'), delta(REFUSAL), noContext);

    const answers = [...element.querySelectorAll('.answer')];
    expect(answers.map((answer) => answer.querySelectorAll('.contact').length)).toEqual([1, 1]);
    expect(status()).toContain(CONTACT_EMAIL);
  });

  it('should not show the contact with an answer that has no sources', async () => {
    await emit(await ask('Oi'), delta('7 dias.'), answered());

    expect(contact()).toBeNull();
    expect(status()).toBe('Resposta: 7 dias.');
  });

  it('should not send the contact in the history', async () => {
    await emit(await ask('Cadê o meu pedido?'), delta(REFUSAL), noContext);

    const { history } = (await ask('Última')).request;

    expect(history).toEqual([
      { role: 'user', content: 'Cadê o meu pedido?' },
      { role: 'assistant', content: REFUSAL },
    ]);
  });

  it('should not promise a human chat', async () => {
    await emit(await ask('Oi'), delta(REFUSAL), noContext);

    expect(element.textContent).not.toMatch(/atendentes? humanos?|\d+h\b/i);
  });

  it('should not scroll the conversation on opening', async () => {
    const scrollTop = vi.spyOn(Element.prototype, 'scrollTop', 'set');

    const opened = TestBed.createComponent(ChatPanel);
    await opened.whenStable();

    expect(scrollTop).not.toHaveBeenCalled();
    scrollTop.mockRestore();
    opened.destroy();
  });

  it('should show the waiting state and block a new message until the answer ends', async () => {
    const call = await ask('Qual é o prazo?');

    expect(log().textContent).toContain('Preparando a resposta.');
    expect(status()).toBe('Preparando a resposta.');
    expect(textarea().value).toBe('');

    await ask('Outra pergunta');
    expect(calls).toHaveLength(1);
    expect(button('Enviar')!.disabled).toBe(true);

    await emit(call, delta('7 dias.'));
    await press();
    expect(calls).toHaveLength(1);

    await emit(call, answered());
    expect(textarea().value).toBe('Outra pergunta');
    expect(button('Enviar')!.disabled).toBe(false);
  });

  it('should append each delta as plain text, without interpreting HTML', async () => {
    const call = await ask('Oi');

    await emit(call, delta('Até <b>7'));
    expect(element.querySelector('.text')?.textContent).toBe('Até <b>7');

    await emit(call, delta(' dias</b><img src=x>'));
    expect(element.querySelector('.text')?.textContent).toBe('Até <b>7 dias</b><img src=x>');
    expect(element.querySelector('.log b, .log img')).toBeNull();
    expect(log().textContent).not.toContain('Preparando a resposta.');
  });

  it('should announce the answer once, only when it is complete', async () => {
    const call = await ask('Oi');

    await emit(call, delta('Até 7'), delta(' dias.'));
    expect(status()).toBe('Preparando a resposta.');

    await emit(call, answered(DEVOLUCAO));
    expect(status()).toBe('Resposta: Até 7 dias. Fontes: Devolução e arrependimento.');
  });

  it('should list the source titles of an answered question', async () => {
    const call = await ask('Oi');
    const troca = { documentId: 'troca', title: 'Troca de tamanho ou cor' };

    await emit(call, delta('Resposta'), answered(DEVOLUCAO, troca));

    expect([...element.querySelectorAll('.sources li')].map((li) => li.textContent)).toEqual([
      'Devolução e arrependimento',
      'Troca de tamanho ou cor',
    ]);
    expect(button('Parar')).toBeUndefined();
  });

  it('should keep the refusal text and show no sources', async () => {
    const call = await ask('Qual é a capital da França?');
    const refusal = 'Não encontrei essa informação nos documentos da loja.';

    await emit(call, delta(refusal), { type: 'done', outcome: 'no_context', sources: [] });

    expect(element.querySelector('.text')?.textContent).toBe(refusal);
    expect(element.querySelector('.sources')).toBeNull();
    expect(button('Tentar de novo')).toBeUndefined();
  });

  it.each<[string, ChatEvent | Error, string]>([
    [
      'an error event',
      { type: 'error', code: 'llm_timeout', message: 'A resposta demorou demais. Tente de novo.' },
      'A resposta demorou demais. Tente de novo.',
    ],
    [
      'a stream without final event',
      new SupportApiError('Não foi possível concluir a resposta. Tente de novo.', 'incomplete'),
      'Não foi possível concluir a resposta. Tente de novo.',
    ],
    ['an unexpected failure', new Error('boom'), GENERIC],
  ])('should keep the partial text and offer retry after %s', async (_, failure, message) => {
    const call = await ask('Oi');

    await emit(call, delta('Texto parcial'), failure);

    expect(element.querySelector('.text')?.textContent).toBe('Texto parcial');
    expect(element.querySelector('.error')?.textContent).toBe(message);
    expect(status()).toBe(message);
    expect(button('Tentar de novo')).toBeDefined();
    expect(button('Parar')).toBeUndefined();
  });

  it('should show the message of an HTTP error', async () => {
    const call = await ask('Oi');

    await emit(call, new SupportApiError('O atendimento está iniciando.', 'not_ready'));

    expect(element.querySelector('.error')?.textContent).toBe('O atendimento está iniciando.');
    expect(element.querySelector('.text')).toBeNull();
  });

  it('should treat a final event without any text as an incomplete answer', async () => {
    const call = await ask('Oi');

    await emit(call, answered(DEVOLUCAO));

    expect(element.querySelector('.error')?.textContent).toBe(
      'Não foi possível concluir a resposta. Tente de novo.',
    );
  });

  it('should send the same question again on retry and replace the failed answer', async () => {
    const first = await ask('Qual é o prazo?');
    await emit(first, delta('Parcial'), new SupportApiError(GENERIC, 'unavailable'));

    button('Tentar de novo')!.click();
    await settle();

    expect(calls[1].request).toEqual({ message: 'Qual é o prazo?', history: [] });
    expect(document.activeElement).toBe(textarea());
    expect(element.querySelector('.error')).toBeNull();

    await emit(calls[1], delta('7 dias.'), answered());
    expect([...element.querySelectorAll('.text')].map((p) => p.textContent)).toEqual(['7 dias.']);
    expect(document.activeElement).toBe(textarea());
  });

  it('should not stop the new answer on a second Enter on retry', async () => {
    const first = await ask('Oi');
    await emit(first, new SupportApiError(GENERIC, 'unavailable'));
    await type('rascunho');

    button('Tentar de novo')!.click();
    await settle();
    // No navegador, Enter num botão focado é um clique.
    const focused = document.activeElement as HTMLElement;
    if (focused instanceof HTMLButtonElement) {
      focused.click();
    } else {
      focused.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', cancelable: true }));
    }
    await settle();

    expect(calls).toHaveLength(2);
    expect(calls[1].signal.aborted).toBe(false);
    expect(button('Parar')).toBeDefined();
    expect(textarea().value).toBe('rascunho');
  });

  it.each([
    ['before the first word', false],
    ['during the answer', true],
  ])('should abort and keep what was written when stopped %s', async (_, started) => {
    const call = await ask('Oi');
    if (started) {
      await emit(call, delta('Texto parcial'));
    }
    button('Parar')!.focus();

    button('Parar')!.click();
    await settle();

    expect(call.signal.aborted).toBe(true);
    expect(element.querySelector('.text')?.textContent).toBe(started ? 'Texto parcial' : undefined);
    expect(element.querySelector('.hint')?.textContent).toBe('Resposta interrompida.');
    expect(element.querySelector('.error')).toBeNull();
    expect(button('Tentar de novo')).toBeDefined();
    expect(document.activeElement).toBe(textarea());
  });

  it('should ignore events of a stopped answer after a retry', async () => {
    const first = await ask('Oi');
    button('Parar')!.click();
    await settle();
    button('Tentar de novo')!.click();
    await settle();

    await emit(first, delta('atrasado'));
    await emit(calls[1], delta('novo'));

    expect(element.querySelector('.text')?.textContent).toBe('novo');
  });

  it('should abort the answer when the panel is destroyed', async () => {
    const call = await ask('Oi');

    fixture.destroy();

    expect(call.signal.aborted).toBe(true);
  });

  it('should block empty messages and messages over 1000 characters', async () => {
    expect(button('Enviar')!.disabled).toBe(true);
    await ask('   \n ');
    await ask('a'.repeat(1001));
    expect(calls).toHaveLength(0);
    expect(button('Enviar')!.disabled).toBe(true);
    expect(element.querySelector('#chat-limit')?.textContent).toContain(
      'A mensagem pode ter no máximo 1000 caracteres. Agora tem 1001.',
    );

    // Como no servidor, um emoji conta como 1 caractere, e os espaços das pontas não contam.
    const longest = '😀'.repeat(1000);
    await ask(`  ${longest}  `);
    expect(calls[0].request.message).toBe(longest);
  });

  it('should announce a message that is too long on every attempt to send it', async () => {
    const message = 'A mensagem pode ter no máximo 1000 caracteres. Agora tem 1200.';
    await type('a'.repeat(1200));
    expect(status()).toBe('');

    await press();
    const first = status();
    await press();
    const second = status();
    await press();

    expect(first).toBe(message);
    expect(second?.trim()).toBe(message);
    expect(second).not.toBe(first);
    expect(status()).not.toBe(second);
    expect(calls).toHaveLength(0);
  });

  it('should send only completed exchanges as history', async () => {
    await emit(await ask('Primeira'), delta('Resposta 1'), answered(DEVOLUCAO));
    await emit(await ask('Com erro'), delta('Parcial'), new SupportApiError(GENERIC, 'x'));
    await ask('Interrompida');
    button('Parar')!.click();
    await settle();
    await emit(await ask('Fora'), delta('Não encontrei'), {
      type: 'done',
      outcome: 'no_context',
      sources: [],
    });

    const last = await ask('Última');

    expect(last.request).toEqual({
      message: 'Última',
      history: [
        { role: 'user', content: 'Primeira' },
        { role: 'assistant', content: 'Resposta 1' },
        { role: 'user', content: 'Fora' },
        { role: 'assistant', content: 'Não encontrei' },
      ],
    });
  });

  it('should send only the 3 most recent exchanges of a long conversation', async () => {
    for (let n = 1; n <= 7; n++) {
      await emit(await ask(`Pergunta ${n}`), delta(`Resposta ${n}`), answered());
    }

    const { history } = (await ask('Última')).request;

    expect(history).toHaveLength(6);
    expect(history[0]).toEqual({ role: 'user', content: 'Pergunta 5' });
  });

  it('should keep the focus in the message field on a double click on send', async () => {
    const mousedown = (target: Element) => {
      const event = new MouseEvent('mousedown', { bubbles: true, cancelable: true });
      target.dispatchEvent(event);
      return event;
    };
    await type('Oi');
    const send = button('Enviar')!;

    expect(mousedown(send).defaultPrevented).toBe(false);
    send.click();
    await settle();

    expect(calls).toHaveLength(1);
    expect(document.activeElement).toBe(textarea());
    // O botão desabilitado deixa o clique passar para o formulário, que não solta o foco.
    expect(getComputedStyle(send).pointerEvents).toBe('none');
    expect(mousedown(send.parentElement!).defaultPrevented).toBe(true);
    expect(mousedown(textarea()).defaultPrevented).toBe(false);
    // Com texto selecionado, cancelar o `mousedown` no rótulo impediria o clique de focar o campo.
    expect(mousedown(element.querySelector('label')!).defaultPrevented).toBe(false);
  });

  it('should let the panel grow instead of clipping a long draft on a short screen', () => {
    // O jsdom não calcula tamanhos: garante só as regras que evitam o corte.
    const panel = getComputedStyle(element.querySelector('.chat')!);
    const { flexShrink, flexBasis, overflowY } = getComputedStyle(log());

    expect(panel.height).toBe('auto');
    expect(panel.maxHeight).toBe('none');
    expect({ flexShrink, flexBasis, overflowY }).toEqual({
      flexShrink: '0',
      flexBasis: '96px',
      overflowY: 'auto',
    });
  });

  it('should keep the focus when the second click on send lands outside the form', async () => {
    const mousedown = (target: Element, detail: number) => {
      const event = new MouseEvent('mousedown', { bubbles: true, cancelable: true, detail });
      target.dispatchEvent(event);
      return event.defaultPrevented;
    };
    await type('Oi');

    expect(mousedown(button('Enviar')!, 1)).toBe(false);
    expect(mousedown(document.body, 2)).toBe(true);

    // Fora desse caso, clicar e selecionar texto na página segue normal.
    expect(mousedown(document.body, 1)).toBe(false);
    expect(mousedown(document.body, 2)).toBe(false);
  });

  it('should not send on Shift+Enter or while composing text', async () => {
    await type('Oi');

    await press({ shiftKey: true });
    await press({ isComposing: true });

    expect(calls).toHaveLength(0);
  });

  describe('following the end of the conversation', () => {
    let view: number;
    let height: number;
    let top: number;

    // O jsdom não calcula tamanhos: imita um elemento com rolagem, com a posição limitada ao fim.
    beforeEach(() => {
      view = 200;
      height = 1000;
      top = 0;
      Object.defineProperties(log(), {
        clientHeight: { get: () => view },
        scrollHeight: { get: () => height },
        scrollTop: {
          get: () => Math.min(top, height - view),
          set: (value: number) => (top = Math.max(0, Math.min(value, height - view))),
        },
      });
    });

    const distance = () => height - view - log().scrollTop;
    const scrolled = () => log().dispatchEvent(new Event('scroll'));

    function scrollBy(pixels: number): void {
      log().scrollTop += pixels;
      scrolled();
    }

    async function grow(call: FakeCall, pixels = 100): Promise<void> {
      height += pixels;
      await emit(call, delta('mais texto '));
    }

    it('should stay at the top until the first question', async () => {
      await type('um\ndois\ntrês');
      expect(log().scrollTop).toBe(0);

      await ask('Oi');
      expect(distance()).toBe(0);
    });

    it('should keep the end in view while the answer grows', async () => {
      const call = await ask('Oi');
      await grow(call);
      expect(distance()).toBe(0);

      // O evento da rolagem feita pelo código só chega depois que o texto já cresceu de novo.
      height += 100;
      scrolled();
      await emit(call, delta('fim'));
      expect(distance()).toBe(0);
    });

    it.each([10, 30, 40, 250])('should stay put after moving up %i px', async (pixels) => {
      const call = await ask('Oi');
      await grow(call);

      scrollBy(-pixels);
      await grow(call);
      await grow(call);

      expect(distance()).toBe(pixels + 200);
    });

    it('should stay put when the text arrives before the scroll event', async () => {
      const call = await ask('Oi');
      await grow(call);

      log().scrollTop -= 40;
      await grow(call);
      scrolled();
      await grow(call);

      expect(distance()).toBe(240);
    });

    it('should follow again only after moving back down to the end', async () => {
      const call = await ask('Oi');
      await grow(call);
      scrollBy(-120);

      scrollBy(40);
      await grow(call);
      expect(distance()).toBe(180);

      scrollBy(180);
      await grow(call);
      expect(distance()).toBe(0);
    });

    it('should keep following when the content shrinks', async () => {
      const call = await ask('Oi');
      await grow(call, 500);

      height -= 300;
      scrolled();
      await grow(call);

      expect(distance()).toBe(0);
    });

    it('should keep the end in view when the draft grows and shrinks the conversation', async () => {
      const call = await ask('Oi');
      await grow(call);

      view = 120;
      await type('um\ndois\ntrês');

      expect(distance()).toBe(0);
    });

    it('should go to the end on a new question sent before the scroll event', async () => {
      const call = await ask('Oi');
      await grow(call);
      await emit(call, answered());
      await type('Outra');

      log().scrollTop -= 300;
      await press();

      expect(calls).toHaveLength(2);
      expect(distance()).toBe(0);
    });

    it('should go to the end when a new question is sent', async () => {
      const call = await ask('Oi');
      await grow(call);
      scrollBy(-300);
      await emit(call, answered());

      height += 100;
      await ask('Outra');

      expect(distance()).toBe(0);
    });
  });
});

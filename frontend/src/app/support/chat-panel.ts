import {
  ChangeDetectionStrategy,
  Component,
  DestroyRef,
  ElementRef,
  afterNextRender,
  afterRenderEffect,
  computed,
  inject,
  signal,
  viewChild,
} from '@angular/core';
import {
  INCOMPLETE_MESSAGE,
  SupportApi,
  SupportApiError,
  UNAVAILABLE_MESSAGE,
} from '../core/support-api';
import { ChatMessage, Source } from '../core/support-types';
import { CONTACT_EMAIL, CONTACT_REPLY_TIME } from './contact';

const MAX_MESSAGE_LENGTH = 1000;
/**
 * São 6 mensagens, o padrão que o servidor usa. O corte evita passar do limite de tamanho da
 * requisição.
 */
const MAX_HISTORY_EXCHANGES = 3;
const COUNTER_FROM = 800;
/** Cerca de uma linha: o fim avança enquanto a pessoa desce até ele. */
const END_TOLERANCE = 32;

interface Exchange {
  id: number;
  question: string;
  answer: string;
  status: 'waiting' | 'streaming' | 'done' | 'stopped' | 'error';
  sources: Source[];
  /** O resultado foi `no_context`: a tela mostra o contato junto da recusa. */
  refused: boolean;
  errorMessage: string;
}

@Component({
  selector: 'app-chat-panel',
  templateUrl: './chat-panel.html',
  styleUrl: './chat-panel.css',
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { '(document:mousedown)': 'keepFocus($event)' },
})
export class ChatPanel {
  private readonly api = inject(SupportApi);
  private readonly panel = viewChild.required<ElementRef<HTMLElement>>('panel');
  private readonly input = viewChild.required<ElementRef<HTMLTextAreaElement>>('input');
  private readonly log = viewChild.required<ElementRef<HTMLElement>>('log');
  private readonly stopButton = viewChild<ElementRef<HTMLButtonElement>>('stopButton');

  private controller: AbortController | null = null;
  private followsEnd = true;
  private lastScrollTop = 0;
  private pressedSend = false;

  protected readonly contactEmail = CONTACT_EMAIL;
  protected readonly contactReplyTime = CONTACT_REPLY_TIME;
  protected readonly maxLength = MAX_MESSAGE_LENGTH;
  protected readonly exchanges = signal<Exchange[]>([]);
  protected readonly draft = signal('');
  /** Texto para leitor de tela: muda no início e no fim da resposta, nunca a cada pedaço. */
  protected readonly announcement = signal('');

  protected readonly busy = computed(() => {
    const status = this.exchanges().at(-1)?.status;
    return status === 'waiting' || status === 'streaming';
  });
  // Conta caracteres como o servidor: um emoji vale 1, não 2.
  protected readonly length = computed(() => [...this.draft().trim()].length);
  protected readonly tooLong = computed(() => this.length() > MAX_MESSAGE_LENGTH);
  protected readonly tooLongMessage = computed(
    () =>
      `A mensagem pode ter no máximo ${MAX_MESSAGE_LENGTH} caracteres. Agora tem ${this.length()}.`,
  );
  protected readonly showCounter = computed(() => this.length() >= COUNTER_FROM);
  protected readonly canSend = computed(() => !this.busy() && this.length() > 0 && !this.tooLong());

  constructor() {
    inject(DestroyRef).onDestroy(() => this.controller?.abort());
    afterNextRender(() => {
      // O foco sozinho rolaria só até o campo e cortaria o aviso de assistente virtual no topo.
      this.input().nativeElement.focus({ preventScroll: true });
      this.panel().nativeElement.scrollIntoView({ block: 'nearest' });
    });
    afterRenderEffect(() => {
      // O campo cresce com o rascunho e encolhe a conversa: também precisa acompanhar o fim.
      const started = this.exchanges().length > 0;
      this.draft();
      // A pessoa pode ter subido e o evento de rolagem ainda não ter chegado.
      this.trackScroll();
      // Antes da primeira pergunta fica no topo: em tela baixa, o fim cortaria a saudação.
      if (started && this.followsEnd) {
        const log = this.log().nativeElement;
        log.scrollTop = log.scrollHeight;
        this.lastScrollTop = log.scrollTop;
      }
    });
  }

  /**
   * Subir qualquer distância para de acompanhar; descer até o fim retoma.
   * O texto que cresce não muda a posição, e o que encolhe a deixa no fim: nenhum dos dois conta.
   */
  protected trackScroll(): void {
    const { scrollTop, scrollHeight, clientHeight } = this.log().nativeElement;
    const distance = scrollHeight - scrollTop - clientHeight;
    if (scrollTop < this.lastScrollTop && distance > 1) {
      this.followsEnd = false;
    } else if (scrollTop > this.lastScrollTop && distance <= END_TOLERANCE) {
      this.followsEnd = true;
    }
    this.lastScrollTop = scrollTop;
  }

  protected onEnter(event: Event): void {
    // Enter também confirma acentos e sugestões do teclado: nesse caso não envia.
    if ((event as KeyboardEvent).isComposing) {
      return;
    }
    event.preventDefault();
    this.send();
  }

  /**
   * O segundo clique de um clique duplo em "Enviar" cai no botão já desabilitado ou no espaço ao
   * redor, e o navegador tiraria o foco do campo. O rótulo fica de fora: com texto selecionado na
   * página, o clique nele só foca o campo se o `mousedown` seguir normal.
   */
  protected keepFocus(event: MouseEvent): void {
    const target = event.target as Element;
    const aroundControls =
      this.input().nativeElement.form!.contains(target) &&
      !target.closest('textarea, label, button:enabled');
    // Em tela baixa o painel encolhe ao enviar, e o segundo clique pode cair fora do formulário.
    const secondClickOnSend = event.detail > 1 && this.pressedSend;
    if (aroundControls || secondClickOnSend) {
      event.preventDefault();
    }
    if (event.detail <= 1) {
      this.pressedSend = target.closest('button[type=submit]') !== null;
    }
  }

  protected send(): void {
    if (this.tooLong()) {
      // O leitor de tela só fala quando o texto muda: o espaço extra repete o aviso a cada tentativa.
      const message = this.tooLongMessage();
      this.announcement.update((current) => (current === message ? `${message}\u00a0` : message));
      return;
    }
    if (!this.canSend()) {
      return;
    }
    const question = this.draft().trim();
    this.draft.set('');
    this.input().nativeElement.focus();
    const id = this.exchanges().length;
    this.exchanges.update((list) => [...list, newExchange(id, question)]);
    void this.run(id);
  }

  protected retry(): void {
    const last = this.exchanges().at(-1);
    if (!last || this.busy()) {
      return;
    }
    this.exchanges.update((list) => [...list.slice(0, -1), newExchange(last.id, last.question)]);
    // O botão clicado some. O foco não vai para "Parar": um segundo Enter interromperia a resposta.
    this.input().nativeElement.focus();
    void this.run(last.id);
  }

  protected stop(): void {
    const last = this.exchanges().at(-1);
    if (last && this.busy()) {
      this.controller?.abort();
      this.finish(last.id, { status: 'stopped' }, 'Resposta interrompida.');
    }
  }

  private async run(id: number): Promise<void> {
    const controller = new AbortController();
    this.controller = controller;
    this.followsEnd = true;
    this.lastScrollTop = 0;
    this.announcement.set('Preparando a resposta.');
    const { question } = this.exchanges()[id];

    try {
      const request = { message: question, history: this.history() };
      for await (const event of this.api.chat(request, controller.signal)) {
        if (controller.signal.aborted) {
          return;
        }
        const { answer } = this.exchanges()[id];
        if (event.type === 'delta') {
          this.patch(id, { status: 'streaming', answer: answer + event.text });
        } else if (event.type === 'error') {
          this.fail(id, event.message);
        } else if (!answer.trim()) {
          this.fail(id, INCOMPLETE_MESSAGE);
        } else {
          const { sources } = event;
          const refused = event.outcome === 'no_context';
          const titles = sources.map((source) => source.title).join(', ');
          const contact = `Escreva para ${CONTACT_EMAIL}. A resposta chega em ${CONTACT_REPLY_TIME}.`;
          this.finish(
            id,
            { status: 'done', sources, refused },
            `Resposta: ${answer}${titles ? ` Fontes: ${titles}.` : ''}${refused ? ` ${contact}` : ''}`,
          );
        }
      }
    } catch (error) {
      if (!controller.signal.aborted) {
        this.fail(id, error instanceof SupportApiError ? error.message : UNAVAILABLE_MESSAGE);
      }
    }
  }

  private history(): ChatMessage[] {
    return this.exchanges()
      .filter((exchange) => exchange.status === 'done')
      .slice(-MAX_HISTORY_EXCHANGES)
      .flatMap(({ question, answer }): ChatMessage[] => [
        { role: 'user', content: question },
        { role: 'assistant', content: answer },
      ]);
  }

  private fail(id: number, errorMessage: string): void {
    this.finish(id, { status: 'error', errorMessage }, errorMessage);
  }

  private finish(id: number, change: Partial<Exchange>, announcement: string): void {
    // "Parar" vai sumir: se o foco está nele, volta para o campo de mensagem.
    if (document.activeElement === this.stopButton()?.nativeElement) {
      this.input().nativeElement.focus();
    }
    this.patch(id, change);
    this.announcement.set(announcement);
  }

  private patch(id: number, change: Partial<Exchange>): void {
    this.exchanges.update((list) =>
      list.map((exchange) => (exchange.id === id ? { ...exchange, ...change } : exchange)),
    );
  }
}

function newExchange(id: number, question: string): Exchange {
  return {
    id,
    question,
    answer: '',
    status: 'waiting',
    sources: [],
    refused: false,
    errorMessage: '',
  };
}

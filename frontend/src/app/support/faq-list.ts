import {
  ChangeDetectionStrategy,
  Component,
  ElementRef,
  computed,
  inject,
  signal,
  viewChild,
} from '@angular/core';
import { SupportApi, SupportApiError, UNAVAILABLE_MESSAGE } from '../core/support-api';
import { FaqItem } from '../core/support-types';

type FaqState =
  | { status: 'loading' }
  | { status: 'ready'; items: FaqItem[] }
  | { status: 'error'; message: string };

@Component({
  selector: 'app-faq-list',
  templateUrl: './faq-list.html',
  styleUrl: './faq-list.css',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class FaqList {
  private readonly api = inject(SupportApi);
  private readonly container = viewChild.required<ElementRef<HTMLElement>>('container');

  protected readonly state = signal<FaqState>({ status: 'loading' });

  protected readonly groups = computed(() => {
    const state = this.state();
    const groups = new Map<string, FaqItem[]>();
    for (const item of state.status === 'ready' ? state.items : []) {
      groups.set(item.category, [...(groups.get(item.category) ?? []), item]);
    }
    return [...groups].map(([category, items]) => ({ category, items }));
  });

  protected readonly errorMessage = computed(() => {
    const state = this.state();
    return state.status === 'error' ? state.message : '';
  });

  constructor() {
    void this.load();
  }

  protected retry(): void {
    // O botão vai sumir: o foco do teclado precisa continuar nesta seção.
    this.container().nativeElement.focus();
    void this.load();
  }

  private async load(): Promise<void> {
    this.state.set({ status: 'loading' });
    try {
      this.state.set({ status: 'ready', items: await this.api.getFaq() });
    } catch (error) {
      const message = error instanceof SupportApiError ? error.message : UNAVAILABLE_MESSAGE;
      this.state.set({ status: 'error', message });
    }
  }
}

import { TestBed } from '@angular/core/testing';
import { SupportApi } from '../core/support-api';
import { SupportPage } from './support-page';

describe('SupportPage', () => {
  // O jsdom não implementa rolagem.
  const scrollIntoView = vi.fn<Element['scrollIntoView']>();

  beforeEach(() => {
    scrollIntoView.mockReset();
    Element.prototype.scrollIntoView = scrollIntoView;
  });

  it('should open the chat, say it is a virtual assistant and focus the message field', async () => {
    TestBed.configureTestingModule({
      providers: [{ provide: SupportApi, useValue: { getFaq: async () => [] } }],
    });
    const fixture = TestBed.createComponent(SupportPage);
    const element = fixture.nativeElement as HTMLElement;
    document.body.append(element);
    await fixture.whenStable();
    expect(element.querySelector('app-chat-panel')).toBeNull();

    const open = [...element.querySelectorAll('button')].find(
      (button) => button.textContent?.trim() === 'Falar com o atendente',
    )!;
    open.click();
    await fixture.whenStable();

    expect(element.querySelector('app-chat-panel')?.textContent).toContain('assistente virtual');
    expect(document.activeElement).toBe(element.querySelector('textarea'));
    expect(scrollIntoView.mock.contexts).toEqual([element.querySelector('.chat')]);
  });
});

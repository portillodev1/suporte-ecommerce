import { TestBed } from '@angular/core/testing';
import { SupportApi, SupportApiError } from '../core/support-api';
import { FaqItem } from '../core/support-types';
import { FaqList } from './faq-list';

const GENERIC = 'O atendimento está indisponível no momento. Tente de novo em instantes.';

function item(id: string, category: string, question: string): FaqItem {
  return {
    id,
    category,
    question,
    answer: `Resposta de ${id}`,
    source: { documentId: 'doc', title: 'Documento' },
  };
}

describe('FaqList', () => {
  const getFaq = vi.fn<SupportApi['getFaq']>();

  beforeEach(() => {
    getFaq.mockReset();
    TestBed.configureTestingModule({
      providers: [{ provide: SupportApi, useValue: { getFaq } }],
    });
  });

  async function render() {
    const fixture = TestBed.createComponent(FaqList);
    document.body.append(fixture.nativeElement);
    await fixture.whenStable();
    return { fixture, element: fixture.nativeElement as HTMLElement };
  }

  it('should show the loading state until the questions arrive', async () => {
    let resolve!: (items: FaqItem[]) => void;
    getFaq.mockReturnValue(new Promise((done) => (resolve = done)));
    const { fixture, element } = await render();

    expect(element.querySelector('[role=status]')?.textContent).toContain(
      'Carregando as perguntas frequentes…',
    );

    resolve([item('a-1', 'Entrega', 'Qual é o prazo?')]);
    await new Promise((done) => setTimeout(done));
    await fixture.whenStable();

    expect(element.querySelector('[role=status]')).toBeNull();
    expect(element.querySelector('summary')?.textContent).toContain('Qual é o prazo?');
  });

  it('should group questions by category in order of first appearance', async () => {
    getFaq.mockResolvedValue([
      item('a-1', 'Trocas e devoluções', 'Pergunta 1?'),
      item('b-1', 'Entrega', 'Pergunta 2?'),
      item('c-1', 'Trocas e devoluções', 'Pergunta 3?'),
    ]);
    const { element } = await render();

    const groups = [...element.querySelectorAll('.group')].map((group) => ({
      category: group.querySelector('h2')?.textContent,
      questions: [...group.querySelectorAll('summary')].map((s) => s.textContent?.trim()),
    }));

    expect(groups).toEqual([
      { category: 'Trocas e devoluções', questions: ['Pergunta 1?', 'Pergunta 3?'] },
      { category: 'Entrega', questions: ['Pergunta 2?'] },
    ]);
  });

  it('should reveal the answer when the question is clicked', async () => {
    getFaq.mockResolvedValue([item('a-1', 'Entrega', 'Qual é o prazo?')]);
    const { element } = await render();
    const details = element.querySelector('details')!;
    expect(details.open).toBe(false);

    element.querySelector('summary')!.click();

    expect(details.open).toBe(true);
    expect(details.querySelector('p')?.textContent).toBe('Resposta de a-1');
  });

  it('should show the empty state when there are no questions', async () => {
    getFaq.mockResolvedValue([]);
    const { element } = await render();

    expect(element.textContent).toContain('Ainda não há perguntas publicadas');
  });

  it('should show the error and load again on retry, keeping the focus in the section', async () => {
    getFaq.mockRejectedValueOnce(new SupportApiError(GENERIC, 'unavailable'));
    getFaq.mockResolvedValueOnce([item('a-1', 'Entrega', 'Qual é o prazo?')]);
    const { fixture, element } = await render();

    expect(element.querySelector('[role=alert]')?.textContent).toContain(GENERIC);
    const retry = element.querySelector('button')!;
    expect(retry.textContent).toBe('Tentar de novo');

    retry.click();
    await fixture.whenStable();

    expect(element.querySelector('[role=alert]')).toBeNull();
    expect(element.querySelector('summary')?.textContent).toContain('Qual é o prazo?');
    expect(document.activeElement).toBe(element.querySelector('section'));
  });
});

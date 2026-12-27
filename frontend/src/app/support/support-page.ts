import { ChangeDetectionStrategy, Component, signal } from '@angular/core';
import { ChatPanel } from './chat-panel';
import { FaqList } from './faq-list';

@Component({
  selector: 'app-support-page',
  imports: [ChatPanel, FaqList],
  templateUrl: './support-page.html',
  styleUrl: './support-page.css',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class SupportPage {
  protected readonly chatOpen = signal(false);
}

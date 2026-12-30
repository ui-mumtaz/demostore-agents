import { HttpClient, httpResource } from '@angular/common/http';
import { DestroyRef, Injectable, inject, linkedSignal, signal } from '@angular/core';

export interface Mail { id: number; from: string; subject: string; text: string }
export interface Step { name: string; agent: number; state: 'open' | 'running' | 'waiting' | 'done' | 'skipped'; text: string; calls: number; cost: number; seconds: number }
export interface Case { id: number; mail: Mail; state: 'running' | 'waiting' | 'done' | 'person' | 'failed'; reply: string; steps: Step[] }
export interface Payment { do: string; order: string; cents: number }
export interface RoomState { live: boolean; spent: number; inbox: Mail[]; cases: Case[]; payments: Payment[] }
export interface Verdict {
  number: number; name: string; simple: string; agent: string; simple_cost: number; agent_cost: number;
  verdict: string; fair: string; bad_day: string;
}

/** The truth lives on the server. The screen only asks again and again, and keeps the last answer. */
@Injectable({ providedIn: 'root' })
export class RoomService {
  private readonly http = inject(HttpClient);
  private readonly answer = httpResource<RoomState>(() => '/api/state');
  readonly verdicts = httpResource<Verdict[]>(() => '/api/scoreboard', { defaultValue: [] });
  readonly note = signal('');

  readonly state = linkedSignal<RoomState | undefined, RoomState | undefined>({
    source: () => (this.answer.hasValue() ? this.answer.value() : undefined),
    computation: (now, before) => now ?? before?.value,
  });
  readonly offline = linkedSignal<string, boolean>({
    source: () => this.answer.status(),
    computation: (status, before) => (status === 'error' ? true : status === 'resolved' ? false : (before?.value ?? false)),
  });

  constructor() {
    const timer = setInterval(() => this.answer.reload(), 600);
    inject(DestroyRef).onDestroy(() => clearInterval(timer));
  }

  send(mail: number, then: (id: number) => void) {
    this.http.post<{ id: number }>('/api/cases', { mail }).subscribe({
      next: ({ id }) => { this.note.set(''); this.answer.reload(); then(id); },
      error: () => this.note.set('The server did not answer. Nothing was started.'),
    });
  }

  decide(id: number, yes: boolean) {
    this.http.post<{ changed: boolean }>(`/api/cases/${id}/decision`, { yes }).subscribe({
      next: ({ changed }) => { this.note.set(changed ? '' : 'Nothing was waiting, so nothing happened.'); this.answer.reload(); },
      error: () => this.note.set('The server did not answer. Your decision is not saved.'),
    });
  }
}

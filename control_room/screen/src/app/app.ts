import { CurrencyPipe, DecimalPipe } from '@angular/common';
import { Component, computed, inject, signal } from '@angular/core';
import { Case, RoomService } from './room';
import { Verdicts } from './verdicts';

@Component({
  selector: 'app-root',
  imports: [CurrencyPipe, DecimalPipe, Verdicts],
  templateUrl: './app.html',
})
export class App {
  protected readonly room = inject(RoomService);
  protected readonly page = signal<'room' | 'verdicts'>('room');
  private readonly chosen = signal<number | undefined>(undefined);
  protected readonly labels = {
    running: 'Working', waiting: 'Waiting for the manager', done: 'Finished', person: 'A person must answer', failed: 'Stopped',
  };

  /** The case that was clicked, or else the newest one. */
  protected readonly case = computed<Case | undefined>(() => {
    const cases = this.room.state()?.cases ?? [];
    return cases.find((one) => one.id === this.chosen()) ?? cases.at(-1);
  });
  protected readonly waiting = computed(() => (this.room.state()?.cases ?? []).filter((one) => one.state === 'waiting'));
  protected readonly total = computed(() => {
    const steps = this.case()?.steps ?? [];
    const sum = (key: 'calls' | 'cost' | 'seconds') => steps.reduce((all, step) => all + step[key], 0);
    return { calls: sum('calls'), cost: sum('cost'), seconds: sum('seconds') };
  });

  protected send(mail: number) {
    this.room.send(mail, (id) => this.chosen.set(id));
  }

  protected show(id: number) {
    this.chosen.set(id);
  }
}

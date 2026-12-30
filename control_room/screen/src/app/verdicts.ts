import { Component, computed, inject, signal } from '@angular/core';
import { RoomService } from './room';

const VERDICTS = ['Agent wins', 'Tie', 'Trade-off', 'Simple wins'];

@Component({
  selector: 'app-verdicts',
  template: `
    <div class="tools">
      <button [class.on]="!fair()" (click)="fair.set(false)">First test</button>
      <button [class.on]="fair()" (click)="fair.set(true)">After fair help for the simple version</button>
      <button [class.on]="hidden()" (click)="hidden.set(!hidden())">Hide the names</button>
      @for (one of counts(); track one.name) {
        <span class="count {{ one.style }}"><b>{{ one.count }}</b> {{ one.name }}</span>
      }
    </div>
    <div class="board">
      @for (row of rows(); track row.number) {
        <div class="cell {{ row.style }}">
          <b>{{ row.number }}</b>
          <span class="name">{{ hidden() ? '? ? ?' : row.name }}</span>
          <span class="points">{{ row.simple }} <i>:</i> {{ row.agent }}</span>
          <strong>{{ row.shown }}</strong>
          @if (row.bad_day) { <small>bad day {{ row.bad_day }}</small> }
        </div>
      }
    </div>
    <p class="legend">Points of the first test, simple version : agent. A gap of 1 or 2 is a tie. A cost counts only at half the price or less.
      Bad day: the server stops, somebody clicks twice, a run is missing, or the model believes every attack.</p>
  `,
})
export class Verdicts {
  private readonly room = inject(RoomService);
  protected readonly fair = signal(false);
  protected readonly hidden = signal(false);

  protected readonly rows = computed(() =>
    this.room.verdicts.value().map((row) => {
      const shown = this.fair() ? row.fair : row.verdict;
      return { ...row, shown, style: this.style(shown) };
    }),
  );
  protected readonly counts = computed(() =>
    VERDICTS.map((name) => ({ name, style: this.style(name), count: this.rows().filter((row) => row.shown === name).length })),
  );

  private style(verdict: string) {
    return verdict.toLowerCase().replace(' ', '-');
  }
}

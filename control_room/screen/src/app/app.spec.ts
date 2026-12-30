import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { App } from './app';
import { RoomState } from './room';

const steps = Array.from({ length: 8 }, (_, place) => ({
  name: `Step ${place + 1}`, agent: place, state: place === 6 ? ('waiting' as const) : ('done' as const), text: `Text ${place + 1}`, calls: 1, cost: 0.001, seconds: 2,
}));
const mail = { id: 1, from: 'nora@example.com', subject: 'My headphones', text: 'Please refund me.' };
const state: RoomState = { live: false, spent: 1, inbox: [mail], payments: [], cases: [{ id: 1, mail, state: 'waiting', reply: '', steps }] };

describe('Agent Control Room', () => {
  let page: ComponentFixture<App>;
  let http: HttpTestingController;
  const text = () => (page.nativeElement as HTMLElement).textContent ?? '';
  const click = (name: string) => {
    const buttons = [...(page.nativeElement as HTMLElement).querySelectorAll('button')];
    buttons.find((button) => button.textContent?.includes(name))!.click();
  };

  beforeEach(async () => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    http = TestBed.inject(HttpTestingController);
    page = TestBed.createComponent(App);
    page.detectChanges();
    http.expectOne('/api/state').flush(state);
    http.match('/api/scoreboard').forEach((one) => one.flush([]));
    await page.whenStable();
  });

  it('shows the waiting case and its cost', () => {
    expect(text()).toContain('Waiting for the manager');
    expect(text()).toContain('$0.008000');
  });

  it('sends the decision of the manager once', () => {
    click('Approve');
    const call = http.expectOne('/api/cases/1/decision');
    expect(call.request.body).toEqual({ yes: true });
    call.flush({ changed: true });
  });

  it('says that nothing happened after a second click', async () => {
    click('Approve');
    http.expectOne('/api/cases/1/decision').flush({ changed: false });
    await vi.waitFor(() => expect(text()).toContain('Nothing was waiting'), 3000);
  });

  it('keeps the last picture when the server stops', async () => {
    click('Approve');
    http.expectOne('/api/cases/1/decision').error(new ProgressEvent('error'));
    http.match('/api/state').forEach((one) => one.error(new ProgressEvent('error')));
    await vi.waitFor(() => {
      http.match('/api/state').forEach((one) => one.error(new ProgressEvent('error')));
      expect(text()).toContain('Server is not running');
    }, 3000);
    expect(text()).toContain('Please refund me.');
    expect(text()).toContain('Your decision is not saved');
  });
});

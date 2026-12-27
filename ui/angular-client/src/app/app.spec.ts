import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { provideRouter } from '@angular/router';
import { App } from './app';

const tokenFor = (role: string) =>
  `header.${btoa(JSON.stringify({ sub: '1', email: `${role}@example.com`, role, exp: Date.now() / 1000 + 3600 }))}.signature`;

describe('App', () => {
  const render = async () => {
    await TestBed.configureTestingModule({
      imports: [App],
      providers: [provideRouter([]), provideHttpClient()],
    }).compileComponents();
    const fixture = TestBed.createComponent(App);
    await fixture.whenStable();
    return fixture.nativeElement as HTMLElement;
  };

  beforeEach(() => localStorage.clear());

  it('should hide the navigation when logged out', async () => {
    const page = await render();

    expect(page.querySelector('.sidebar')).toBeNull();
  });

  it('should show the audit log link as admin', async () => {
    localStorage.setItem('auth_token', tokenFor('admin'));

    const page = await render();

    expect(page.querySelector('.sidebar-nav')?.textContent).toContain('Audit log');
  });

  it('should hide the audit log link as viewer', async () => {
    localStorage.setItem('auth_token', tokenFor('viewer'));

    const page = await render();

    expect(page.querySelector('.sidebar-nav')?.textContent).not.toContain('Audit log');
  });

  it('should switch to dark theme from the theme button', async () => {
    localStorage.setItem('auth_token', tokenFor('viewer'));
    const page = await render();

    (page.querySelector('.theme-toggle') as HTMLButtonElement).click();

    expect(document.documentElement.dataset['theme']).toBe('dark');
  });

  it('should move focus to the main content from the skip link', async () => {
    localStorage.setItem('auth_token', tokenFor('viewer'));
    const page = await render();
    document.body.append(page);

    (page.querySelector('.skip-link') as HTMLAnchorElement).click();

    expect(document.activeElement?.tagName).toBe('MAIN');
    page.remove();
  });
});

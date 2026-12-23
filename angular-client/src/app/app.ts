import { Component, ElementRef, viewChild } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { filter, map, pairwise } from 'rxjs';
import { NavigationEnd, Router, RouterOutlet, RouterLink, RouterLinkActive } from '@angular/router';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { AuthService } from './auth/auth.service';
import { SessionExpiryService } from './auth/session-expiry/session-expiry.service';
import { ThemeService } from './theme/theme.service';

@Component({
  selector: 'app-root',
  imports: [RouterOutlet, RouterLink, RouterLinkActive, MatButtonModule, MatIconModule],
  templateUrl: './app.html',
  styleUrl: './app.scss'
})
export class App {
  private readonly main = viewChild<ElementRef<HTMLElement>>('main');

  constructor(
    protected authService: AuthService,
    protected themeService: ThemeService,
    sessionExpiryService: SessionExpiryService,
    private router: Router,
  ) {
    router.events
      .pipe(
        filter((event) => event instanceof NavigationEnd),
        map((event) => event.urlAfterRedirects.split('?')[0]),
        pairwise(),
        filter(([previousPath, currentPath]) => previousPath !== currentPath),
        takeUntilDestroyed(),
      )
      .subscribe(() => setTimeout(() => this.focusMain()));
  }

  protected onSkipToMain(event: Event): void {
    event.preventDefault();
    this.focusMain();
  }

  private focusMain(): void {
    this.main()?.nativeElement.focus();
  }

  protected onLogout(): void {
    this.authService.logout();
    this.router.navigate(['/login']);
  }
}

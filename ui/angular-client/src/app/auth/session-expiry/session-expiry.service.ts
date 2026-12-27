import { Injectable, effect, inject } from '@angular/core';
import { MatDialog } from '@angular/material/dialog';
import { Router } from '@angular/router';
import { AuthService } from '../auth.service';
import { SessionExpiryDialog, SessionExpiryChoice } from './session-expiry-dialog';

const WARNING_TIME_MS = 2 * 60_000;
const LONGEST_TIMER_MS = 2 ** 31 - 1;

@Injectable({ providedIn: 'root' })
export class SessionExpiryService {
    private readonly authService = inject(AuthService);
    private readonly dialog = inject(MatDialog);
    private readonly router = inject(Router);

    constructor() {
        effect((onCleanup) => {
            const expiresAt = this.authService.sessionExpiresAt();
            if (expiresAt === null) return;
            const delay = Math.max(0, expiresAt - WARNING_TIME_MS - Date.now());
            const timer = setTimeout(() => this.warn(), Math.min(delay, LONGEST_TIMER_MS));
            onCleanup(() => clearTimeout(timer));
        });
    }

    private warn(): void {
        this.dialog
            .open<SessionExpiryDialog, void, SessionExpiryChoice>(SessionExpiryDialog, {
                disableClose: true,
                role: 'alertdialog',
                width: '30rem',
                ariaDescribedBy: 'session-expiry-text',
            })
            .afterClosed()
            .subscribe((choice) => {
                if (choice !== 'signOut') return;
                this.authService.logout();
                this.router.navigate(['/login']);
            });
    }
}

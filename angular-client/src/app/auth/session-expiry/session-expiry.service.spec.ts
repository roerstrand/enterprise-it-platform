import { provideHttpClient } from '@angular/common/http';
import { TestBed } from '@angular/core/testing';
import { MatDialog } from '@angular/material/dialog';
import { Router } from '@angular/router';
import { of } from 'rxjs';
import { SessionExpiryService } from './session-expiry.service';

const MINUTE = 60_000;

describe('SessionExpiryService', () => {
    const open = vi.fn();
    const navigate = vi.fn();

    const storeTokenExpiringIn = (milliseconds: number) => {
        const payload = { sub: '1', email: 'a@example.com', role: 'viewer', exp: (Date.now() + milliseconds) / 1000 };
        localStorage.setItem('auth_token', `h.${btoa(JSON.stringify(payload))}.s`);
    };

    const start = () => {
        TestBed.configureTestingModule({
            providers: [
                provideHttpClient(),
                { provide: MatDialog, useValue: { open } },
                { provide: Router, useValue: { url: '/incidents', navigate } },
            ],
        });
        TestBed.inject(SessionExpiryService);
        TestBed.tick();
    };

    beforeEach(() => {
        vi.useFakeTimers();
        localStorage.clear();
        open.mockReset().mockReturnValue({ afterClosed: () => of('extended') });
        navigate.mockClear();
    });

    afterEach(() => vi.useRealTimers());

    it('should warn two minutes before the session ends', () => {
        storeTokenExpiringIn(30 * MINUTE);
        start();

        vi.advanceTimersByTime(27 * MINUTE);
        expect(open).not.toHaveBeenCalled();

        vi.advanceTimersByTime(MINUTE + 1000);
        expect(open).toHaveBeenCalledOnce();
    });

    it('should not warn when signed out', () => {
        start();

        vi.advanceTimersByTime(60 * MINUTE);

        expect(open).not.toHaveBeenCalled();
    });

    it('should sign out when the user chooses to', () => {
        open.mockReturnValue({ afterClosed: () => of('signOut') });
        storeTokenExpiringIn(30 * MINUTE);
        start();

        vi.advanceTimersByTime(29 * MINUTE);

        expect(localStorage.getItem('auth_token')).toBeNull();
        expect(navigate).toHaveBeenCalledWith(['/login']);
    });
});

import { HttpClient, provideHttpClient, withInterceptors } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { Router } from '@angular/router';
import { authInterceptor } from './auth.interceptor';

describe('authInterceptor', () => {
    const navigate = vi.fn();
    let http: HttpClient;
    let backend: HttpTestingController;

    beforeEach(() => {
        navigate.mockClear();
        TestBed.configureTestingModule({
            providers: [
                provideHttpClient(withInterceptors([authInterceptor])),
                provideHttpClientTesting(),
                { provide: Router, useValue: { url: '/incidents', navigate } },
            ],
        });
        http = TestBed.inject(HttpClient);
        backend = TestBed.inject(HttpTestingController);
    });

    const respondUnauthorized = (url: string) => {
        http.post(url, {}).subscribe({ error: () => undefined });
        backend.expectOne(url).flush(null, { status: 401, statusText: 'Unauthorized' });
    };

    it('should stay on the page when a sign-in attempt has the wrong password', () => {
        respondUnauthorized('/demo/api/login');

        expect(navigate).not.toHaveBeenCalled();
    });

    it('should go to the login page when another request is unauthorized', () => {
        respondUnauthorized('/demo/api/incidents');

        expect(navigate).toHaveBeenCalledWith(['/login'], { queryParams: { returnUrl: '/incidents' } });
    });
});

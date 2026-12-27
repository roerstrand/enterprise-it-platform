import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { signal } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { environment } from '../../environments/environment';
import { AuthService } from '../auth/auth.service';
import { UsersList } from './users-list';

const USERS_URL = `${environment.apiUrl}/demo/api/users`;

const USERS = [
    { id: 1, name: 'Admin User', email: 'admin@test.com', role: 'admin' },
    { id: 2, name: 'Operator User', email: 'operator@test.com', role: 'operator' },
    { id: 3, name: 'Viewer User', email: 'viewer@test.com', role: 'viewer' },
];

describe('UsersList', () => {
    let fixture: ComponentFixture<UsersList>;
    let backend: HttpTestingController;

    beforeEach(() => {
        TestBed.configureTestingModule({
            imports: [UsersList],
            providers: [
                provideHttpClient(),
                provideHttpClientTesting(),
                { provide: AuthService, useValue: { isAdmin: signal(true) } },
            ],
        });
        fixture = TestBed.createComponent(UsersList);
        backend = TestBed.inject(HttpTestingController);
        fixture.detectChanges();
    });

    const pageText = () => {
        fixture.detectChanges();
        return fixture.nativeElement.textContent as string;
    };

    const failRequest = () => backend.expectOne(USERS_URL).error(new ProgressEvent('error'));

    it('should show every user with name and email as admin', () => {
        backend.expectOne(USERS_URL).flush(USERS);

        const text = pageText();

        for (const user of USERS) {
            expect(text).toContain(user.name);
            expect(text).toContain(user.email);
        }
    });

    it('should show an error instead of an empty list when the users cannot be loaded', () => {
        failRequest();

        const text = pageText();

        expect(text).toContain('Could not load the users.');
        expect(text).not.toContain('No users yet.');
    });

    it('should load the users again when the user tries again', () => {
        failRequest();
        pageText();

        fixture.nativeElement.querySelector('.load-error button').click();
        backend.expectOne(USERS_URL).flush(USERS);

        const text = pageText();

        expect(text).toContain('Viewer User');
        expect(text).not.toContain('Could not load the users.');
    });
});

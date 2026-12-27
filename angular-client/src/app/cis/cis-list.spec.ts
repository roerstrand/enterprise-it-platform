import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { AuthService } from '../auth/auth.service';
import { CisList } from './cis-list';

describe('CisList', () => {
    it('should show the owner in the table but not let the user choose it', () => {
        TestBed.configureTestingModule({
            imports: [CisList],
            providers: [
                provideHttpClient(),
                provideHttpClientTesting(),
                provideRouter([]),
                { provide: AuthService, useValue: { canManage: () => true } }
            ]
        });
        const fixture = TestBed.createComponent(CisList);
        fixture.detectChanges();
        TestBed.inject(HttpTestingController)
            .expectOne((request) => request.url.endsWith('/demo/api/cis'))
            .flush([{ id: 1, name: 'web-01', ci_type: 'server', environment: 'production', owner_team_id: null, owner_user_id: 7 }]);
        fixture.detectChanges();
        const element: HTMLElement = fixture.nativeElement;
        const editButton = Array.from(element.querySelectorAll('button')).find((button) => button.textContent?.trim() === 'Edit');
        editButton!.click();
        fixture.detectChanges();

        expect(element.querySelector('td.col-owner')?.textContent).toContain('7');
        expect(element.querySelectorAll('[formControlName="name"]').length).toBe(2);
        expect(element.querySelectorAll('[formControlName="ownerUserId"]').length).toBe(0);
    });
});

import { Component, inject, signal } from '@angular/core';
import { NonNullableFormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatDialogModule, MatDialogRef } from '@angular/material/dialog';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { FocusInvalidFieldDirective } from '../../shared/forms/focus-invalid-field.directive';
import { AuthService } from '../auth.service';

export type SessionExpiryChoice = 'extended' | 'signOut';

@Component({
    selector: 'app-session-expiry-dialog',
    imports: [
        ReactiveFormsModule,
        MatButtonModule,
        MatDialogModule,
        MatFormFieldModule,
        MatInputModule,
        FocusInvalidFieldDirective,
    ],
    templateUrl: './session-expiry-dialog.html',
    styleUrl: './session-expiry-dialog.scss',
})
export class SessionExpiryDialog {
    private readonly authService = inject(AuthService);
    private readonly dialogRef = inject<MatDialogRef<SessionExpiryDialog, SessionExpiryChoice>>(MatDialogRef);

    protected readonly email = this.authService.currentUser()?.email ?? '';
    protected readonly error = signal<string | null>(null);
    protected readonly form = inject(NonNullableFormBuilder).group({ password: ['', Validators.required] });

    protected onStaySignedIn(): void {
        if (this.form.invalid) return;
        this.error.set(null);
        this.authService.login(this.email, this.form.getRawValue().password).subscribe({
            next: () => this.dialogRef.close('extended'),
            error: () => this.error.set('The password is not correct. Try again.'),
        });
    }

    protected onSignOut(): void {
        this.dialogRef.close('signOut');
    }
}

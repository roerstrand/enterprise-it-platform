import { Directive, ElementRef, inject } from '@angular/core';
import { FormGroupDirective } from '@angular/forms';

@Directive({
    selector: 'form[formGroup]',
    host: { '(submit)': 'revealErrors()' },
})
export class FocusInvalidFieldDirective {
    private readonly formGroupDirective = inject(FormGroupDirective);
    private readonly formElement = inject<ElementRef<HTMLFormElement>>(ElementRef).nativeElement;

    protected revealErrors(): void {
        if (this.formGroupDirective.valid) return;
        this.formGroupDirective.control.markAllAsTouched();
        this.formElement.querySelector<HTMLElement>('.ng-invalid[formControlName]')?.focus();
    }
}

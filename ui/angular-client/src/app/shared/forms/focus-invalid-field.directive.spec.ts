import { Component } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { FormControl, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';
import { FocusInvalidFieldDirective } from './focus-invalid-field.directive';

@Component({
    imports: [ReactiveFormsModule, FocusInvalidFieldDirective],
    template: `
        <form [formGroup]="form">
            <input id="name" formControlName="name" />
            <input id="title" formControlName="title" />
            <button type="submit">Save</button>
        </form>
    `,
})
class FormHost {
    readonly form = new FormGroup({
        name: new FormControl('db-01', Validators.required),
        title: new FormControl('', Validators.required),
    });
}

describe('FocusInvalidFieldDirective', () => {
    it('should reveal errors and focus the first invalid field on submit', async () => {
        const fixture = TestBed.createComponent(FormHost);
        document.body.append(fixture.nativeElement);
        await fixture.whenStable();

        fixture.nativeElement.querySelector('button').click();

        expect(fixture.componentInstance.form.controls.title.touched).toBe(true);
        expect(document.activeElement?.id).toBe('title');
        fixture.nativeElement.remove();
    });
});

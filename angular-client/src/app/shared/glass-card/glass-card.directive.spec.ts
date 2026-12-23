import { Component } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { GlassCardDirective } from './glass-card.directive';

@Component({
    imports: [GlassCardDirective],
    template: `
        <section id="with-photo" appGlassCard="glass-pavilion"><p>Text</p></section>
        <section id="without-photo" appGlassCard><p>Text</p></section>
    `,
})
class GlassCardHost {}

describe('GlassCardDirective', () => {
    let fixture: ComponentFixture<GlassCardHost>;

    const card = (id: string) => fixture.nativeElement.querySelector(`#${id}`) as HTMLElement;

    beforeEach(async () => {
        fixture = TestBed.createComponent(GlassCardHost);
        await fixture.whenStable();
    });

    it('should place a decorative photo layer first in a card with a photo', () => {
        const layer = card('with-photo').firstElementChild as HTMLElement;

        expect(card('with-photo').classList).toContain('has-card-photo');
        expect(layer.classList).toContain('card-photo');
        expect(layer.getAttribute('aria-hidden')).toBe('true');
    });

    it('should point the photo layer at the chosen photo', () => {
        expect(card('with-photo').style.getPropertyValue('--photo')).toContain('images/photos/glass-pavilion-');
    });

    it('should give a card without a photo the glass surface only', () => {
        expect(card('without-photo').classList).toContain('glass-card');
        expect(card('without-photo').classList).not.toContain('has-card-photo');
        expect(card('without-photo').querySelector('.card-photo')).toBeNull();
    });
});

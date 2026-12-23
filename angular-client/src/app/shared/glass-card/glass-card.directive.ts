import { DOCUMENT, DestroyRef, Directive, ElementRef, OnInit, afterNextRender, inject, input } from '@angular/core';
import { GlassPhoto, glassPhotoUrl } from './glass-photo';

@Directive({
    selector: '[appGlassCard]',
    host: { class: 'glass-card' },
})
export class GlassCardDirective implements OnInit {
    readonly photo = input<GlassPhoto | ''>('', { alias: 'appGlassCard' });

    private readonly card = inject<ElementRef<HTMLElement>>(ElementRef).nativeElement;
    private readonly document = inject(DOCUMENT);
    private readonly destroyRef = inject(DestroyRef);

    constructor() {
        afterNextRender(() => {
            this.loadPhotoWhenNear();
            this.sweepWhenVisible();
            this.followPointer();
        });
    }

    ngOnInit(): void {
        if (!this.photo()) return;
        const photoLayer = this.document.createElement('span');
        photoLayer.className = 'card-photo';
        photoLayer.setAttribute('aria-hidden', 'true');
        this.card.prepend(photoLayer);
        this.card.classList.add('has-card-photo');
    }

    private loadPhotoWhenNear(): void {
        const photo = this.photo();
        if (!photo) return;
        this.onceVisible({ rootMargin: '800px 0px' }, () => {
            const renderedWidth = this.card.clientWidth * (this.document.defaultView?.devicePixelRatio ?? 1);
            const url = glassPhotoUrl(photo, renderedWidth, this.document.baseURI);
            this.card.style.setProperty('--photo', `url("${url}")`);
        });
    }

    private sweepWhenVisible(): void {
        this.onceVisible({ rootMargin: '0px 0px -10% 0px' }, () => this.card.classList.add('glass-sweep'));
    }

    private onceVisible(options: IntersectionObserverInit, action: () => void): void {
        if (typeof IntersectionObserver === 'undefined') {
            action();
            return;
        }
        const observer = new IntersectionObserver((entries) => {
            if (!entries.some((entry) => entry.isIntersecting)) return;
            observer.disconnect();
            action();
        }, options);
        observer.observe(this.card);
        this.destroyRef.onDestroy(() => observer.disconnect());
    }

    private followPointer(): void {
        const window = this.document.defaultView;
        if (!window?.matchMedia?.('(hover: hover) and (pointer: fine)').matches) return;

        let frame = 0;
        const onMove = (event: PointerEvent) => {
            if (event.pointerType !== 'mouse' || frame) return;
            const { clientX, clientY } = event;
            frame = window.requestAnimationFrame(() => {
                frame = 0;
                const box = this.card.getBoundingClientRect();
                this.card.style.setProperty('--mx', `${Math.round(clientX - box.left)}px`);
                this.card.style.setProperty('--my', `${Math.round(clientY - box.top)}px`);
            });
        };
        const onLeave = () => {
            window.cancelAnimationFrame(frame);
            frame = 0;
            this.card.style.removeProperty('--mx');
            this.card.style.removeProperty('--my');
        };

        this.card.addEventListener('pointermove', onMove, { passive: true });
        this.card.addEventListener('pointerleave', onLeave);
        this.destroyRef.onDestroy(() => {
            window.cancelAnimationFrame(frame);
            this.card.removeEventListener('pointermove', onMove);
            this.card.removeEventListener('pointerleave', onLeave);
        });
    }
}

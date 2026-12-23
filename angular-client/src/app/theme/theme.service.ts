import { DOCUMENT, Injectable, computed, inject, signal } from '@angular/core';

export type Theme = 'light' | 'dark';

const THEME_KEY = 'theme';

@Injectable({ providedIn: 'root' })
export class ThemeService {
    private readonly document = inject(DOCUMENT);
    private readonly _theme = signal<Theme>(this.readInitialTheme());

    readonly theme = this._theme.asReadonly();
    readonly isDark = computed(() => this._theme() === 'dark');

    constructor() {
        this.applyToDocument();
    }

    toggle(): void {
        this._theme.set(this.isDark() ? 'light' : 'dark');
        localStorage.setItem(THEME_KEY, this._theme());
        this.applyToDocument();
    }

    private readInitialTheme(): Theme {
        const storedTheme = localStorage.getItem(THEME_KEY);
        if (storedTheme === 'light' || storedTheme === 'dark') return storedTheme;
        const prefersDark = this.document.defaultView?.matchMedia?.('(prefers-color-scheme: dark)').matches;
        return prefersDark ? 'dark' : 'light';
    }

    private applyToDocument(): void {
        this.document.documentElement.dataset['theme'] = this._theme();
    }
}

import { TestBed } from '@angular/core/testing';
import { vi } from 'vitest';
import { ThemeService } from './theme.service';

describe('ThemeService', () => {
    beforeEach(() => {
        localStorage.clear();
        delete document.documentElement.dataset['theme'];
    });

    it('should start in light theme when nothing is stored', () => {
        const themeService = TestBed.inject(ThemeService);

        expect(themeService.isDark()).toBe(false);
        expect(document.documentElement.dataset['theme']).toBe('light');
    });

    it('should start in light theme when nothing is stored and the system prefers dark', () => {
        vi.stubGlobal('matchMedia', () => ({ matches: true }));

        expect(TestBed.inject(ThemeService).theme()).toBe('light');

        vi.unstubAllGlobals();
    });

    it('should restore the stored theme', () => {
        localStorage.setItem('theme', 'dark');

        const themeService = TestBed.inject(ThemeService);

        expect(themeService.isDark()).toBe(true);
        expect(document.documentElement.dataset['theme']).toBe('dark');
    });

    it('should ignore an unknown stored value', () => {
        localStorage.setItem('theme', 'purple');

        expect(TestBed.inject(ThemeService).theme()).toBe('light');
    });

    it('should switch theme on the document and store the choice when toggled', () => {
        const themeService = TestBed.inject(ThemeService);

        themeService.toggle();

        expect(themeService.theme()).toBe('dark');
        expect(document.documentElement.dataset['theme']).toBe('dark');
        expect(localStorage.getItem('theme')).toBe('dark');
    });
});

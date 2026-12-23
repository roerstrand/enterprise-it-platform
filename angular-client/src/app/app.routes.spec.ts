import { routes } from './app.routes';

describe('routes', () => {
    it('should give every page its own title', () => {
        const titles = routes.filter((route) => !route.redirectTo).map((route) => route.title);

        expect(titles.every((title) => typeof title === 'string' && title.length > 0)).toBe(true);
        expect(new Set(titles).size).toBe(titles.length);
    });
});

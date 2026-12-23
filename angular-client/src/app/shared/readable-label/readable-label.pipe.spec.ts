import { ReadableLabelPipe } from './readable-label.pipe';

describe('ReadableLabelPipe', () => {
    const pipe = new ReadableLabelPipe();

    it('should turn a stored value into readable text', () => {
        expect(pipe.transform('in_progress')).toBe('In progress');
        expect(pipe.transform('critical')).toBe('Critical');
    });

    it('should return an empty string when the value is missing', () => {
        expect(pipe.transform('')).toBe('');
        expect(pipe.transform(null)).toBe('');
    });
});

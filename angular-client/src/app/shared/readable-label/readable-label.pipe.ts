import { Pipe, PipeTransform } from '@angular/core';

@Pipe({ name: 'readableLabel' })
export class ReadableLabelPipe implements PipeTransform {
    transform(value: string | null | undefined): string {
        if (!value) return '';
        const words = value.replaceAll('_', ' ').toLowerCase();
        return words.charAt(0).toUpperCase() + words.slice(1);
    }
}

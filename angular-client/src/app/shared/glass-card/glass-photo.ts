export type GlassPhoto =
    | 'circuit-board'
    | 'earth-clouds'
    | 'glass-pavilion'
    | 'meeting-room'
    | 'office-corridor'
    | 'office-towers'
    | 'server-racks'
    | 'solar-panels'
    | 'white-facade'
    | 'window-desk';

const SMALL_WIDTH = 800;
const LARGE_WIDTH = 1600;

export function glassPhotoUrl(photo: GlassPhoto, renderedWidth: number, baseUri: string): string {
    const width = renderedWidth > SMALL_WIDTH ? LARGE_WIDTH : SMALL_WIDTH;
    return new URL(`images/photos/${photo}-${width}.webp`, baseUri).href;
}

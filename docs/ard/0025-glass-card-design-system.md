# ARD-0025: Glass card design system for the Angular client

## Status
Accepted

## Date
2026-12-23

## Context
The Angular client had a light theme only, card styling duplicated in four views, and a fixed 240 px sidebar that left little room for content on a phone. A shared visual language is needed that works in light and dark theme, stays readable in dense tables, and can be applied to new views without copying styles.

## Decision
Every content card is a translucent glass surface with a photo that fades out downwards. The look is provided by three parts:

- `src/styles/_tokens.scss` holds all colours, radii and shadows, each with a light and a dark value.
- `src/styles/_glass.scss` holds the glass surface, the photo layer and the light sweep.
- `GlassCardDirective` (`appGlassCard="photo-name"`) adds the photo layer, loads the photo when the card is near the viewport, and moves a soft light with the mouse. Photo names are a TypeScript union, so a misspelled name fails the build.

The light beige theme is the default, whatever the system setting is, and `ThemeService` stores the choice when the user switches. Photos are only used behind content cards. Buttons and other clickable tiles have a solid surface. Tables use a denser glass than other cards. Animation is disabled with `prefers-reduced-motion`.

## Alternatives considered
- **Attribute directive with global tokens** — chosen; works on Material cards and plain links, keeps templates unchanged, and a view opts in with one attribute.
- **Wrapper component (`<app-glass-card>`)** — rejected; stronger encapsulation, but every existing card would need to be rewritten and Material's card slots passed through.
- **CSS classes only** — rejected; no script, but the photo layer would have to be repeated in each template, and lazy loading and the mouse light would not be possible.
- **`backdrop-filter` blur on all cards** — rejected; costly to render on large surfaces. It is used on the login card only.

## Consequences
- A new view gets the design by adding `appGlassCard` to its cards.
- A new colour must be added as a token with both a light and a dark value.
- Twelve photos in two widths add about 4 MB to the repository. The browser loads only the size and the photos it needs.
- Text contrast depends on the photo behind it, so a new photo has to be checked in both themes.
- The photos come from Unsplash under the Unsplash License. Sources are listed in `docs/photo-sources.md`.

# Outfit Maker Design Brief

Give this file to every AI UI session, along with the developer reference and the API contract.

## Goal

A clean, flowy, user-friendly interface in the style of apple.com. Match the style, not Apple's assets. Do not copy Apple's images, logos or wording.

## Rules

1. Font: `-apple-system, BlinkMacSystemFont, "SF Pro Display", Inter, sans-serif`.
2. Large headlines, light body text, generous spacing.
3. Cards have 20px rounded corners and soft shadows, with no hard borders.
4. Navigation is sticky and uses `backdrop-filter: blur`.
5. Motion: transitions of 200 to 400ms with ease. Content fades and rises into view on scroll. Respect `prefers-reduced-motion`.
6. Light and dark mode through `prefers-color-scheme`.
7. Design mobile first, then desktop.
8. No heavy libraries. Use plain CSS and vanilla JavaScript.
9. Text contrast must stay readable in both light and dark mode.

## Scope for AI sessions

- Edit only the `templates/` and `static/` folders.
- Do not change `closet.py`, `outfits.py`, `database.py`, `web.py` or any test file.
- Use only the routes listed in the API contract.
- Run `pytest` afterward. All tests must still pass.

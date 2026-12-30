# Outfit Maker Design Brief

Give this file to every AI session, along with the developer reference and the API contract.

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
10. Show data with `textContent`, never `innerHTML`.

## Friendliness

- A first-time user should know what to do without instructions.
- Empty states say what to do next.
- Errors use plain words and say how to fix the problem.
- Loading, success and failure are always visible.
- Forms are short, labeled and usable with a keyboard.
- Buttons are easy to tap on a phone.
- Ask before deleting.

## Features to design for

- Closet, outfit builder and Today's Outfit.
- Photo uploads, photo scanning with a review screen, and favorites.
- Installable app.
- A password sign-in page in the same style.

Planned:

- Weather for the user's location, with city search if location is denied. Albany is the default.
- A scroll intro with shirts revolving on a carousel hanger stand. Scrolling and dragging turn it.
- Outfits shown on a simple original mannequin, or stacked jacket, top, bottom, shoes.
- A heart button on each outfit. Filled means saved to Favorites.
- A color wheel for garment color, with an editable color name.
- A compact closet: category tabs, filters tucked away, smaller cards.

## Scope for AI sessions

- For design-only work, edit only `app/templates/` and `app/static/`.
- For features that need backend changes, show a plan first and wait for approval.
- Update the API contract before changing a route. Use only routes listed there.
- Keep keys and passwords out of code, Git, logs and the browser.
- Run `pytest` afterward. All tests must still pass.

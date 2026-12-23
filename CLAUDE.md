# Outfit Maker: rules for AI sessions

Flask and SQLite wardrobe app. The backend is tested and owned by the developer. AI work is UI only.

1. Edit only files in `app/templates/` and `app/static/`.
2. Never edit `.py` files, tests, or the database.
3. Use only the routes and fields in `docs/api-contract.md`. Do not invent any. If something is missing, stop and list what is needed.
4. Follow `docs/design-brief.md`.
5. Plain HTML, CSS and vanilla JavaScript. No npm, no frameworks, no scripts from a CDN.
6. Insert API text into the page with `textContent`, never `innerHTML`.
7. Handle loading, empty and error states for every API call.
8. When finished, run `pytest` from `app/` and report the result.
9. Reply briefly: list the files changed and what to check by hand. Do not paste code back.
10. Do not commit. Do not re-read files that have not changed.

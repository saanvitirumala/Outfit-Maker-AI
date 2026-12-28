# Outfit Maker API Contract

The UI may use only the routes below. All bodies are JSON. Errors have the shape `{"error": "message"}`.

## Garment object

```json
{"id": 1, "name": "White tee", "category": "top", "color": "white", "season": "summer", "modes": ["casual"]}
```

- `category` is one of: top, bottom, shoes, jacket, accessory.
- `season` is free text, lowercase. `all` and `any` both mean all seasons.
- `modes` is a list of lowercase text values.
- All text fields are plain text. Insert them into the page with `textContent`, never `innerHTML`.

## Page routes

| Route | Purpose |
|---|---|
| `GET /` | The app page. Served from `templates/index.html`. It loads data from the API below |
| `GET /closet` | Old server-rendered closet list. Leave it as is |
| `GET /static/...` | Files in `app/static/` (CSS, JavaScript, images) |

## API routes

### GET /api/garments

Optional query filters: `name` (substring), `category`, `color`, `season`, `mode`. Empty values are ignored.

Response 200: `{"garments": [Garment, ...]}`

### POST /api/garments

Body: `{"name", "category", "color", "season", "modes"}`. `modes` is optional.

- 201: `{"id": 9, "garment": Garment}`
- 400: `{"error": "category must be one of: ..."}`

### PUT /api/garments/{id}

Replaces all fields of one garment. The body is the same as POST. Send every field, including the existing modes.

- 200: `{"garment": Garment}`
- 400: invalid data
- 404: `{"error": "garment not found."}`

### DELETE /api/garments/{id}

- 200: `{"deleted": 9}`
- 404: `{"error": "garment not found."}`

### GET /api/modes

Response 200: `{"modes": ["casual", "school", ...]}`. This lists the built-in modes plus any custom mode used by a garment.

### GET /api/outfit?mode=casual

`mode` is required. Matching ignores case and extra spaces.

- 200 with an outfit: `{"outfit": {"top": Garment, "bottom": Garment, "shoes": Garment}, "reason": null}`
- 200 with no outfit: `{"outfit": null, "reason": "No casual garments for: shoes."}`
- 400: `{"error": "mode is required."}`

Each call may return a different outfit. Call it again to shuffle.

## Available after Project 4

### GET /api/today?mode=casual

Same as `/api/outfit`, but chosen for the current weather. The outfit may also include a `jacket` when it is cool.

Optional query parameters:

- `lat`: latitude from `-90` to `90` (must be paired with `lon`)
- `lon`: longitude from `-180` to `180` (must be paired with `lat`)
- `location`: display name for the chosen place (used with `lat`/`lon`; defaults to formatted coordinates if omitted)

When `lat` and `lon` are omitted, weather defaults to **Albany, NY**.

```json
{
  "weather": {"temp_f": 58.2, "raining": false, "location": "Albany, NY"},
  "seasons": ["fall", "spring"],
  "outfit": {"top": Garment, "bottom": Garment, "shoes": Garment, "jacket": Garment},
  "reason": null,
  "weather_error": null
}
```

- If the weather service is unavailable, `weather` and `seasons` are `null`, `weather_error` holds a message, and the outfit is chosen without weather.
- When `outfit` is `null`, `reason` explains why.
- `jacket` appears in `outfit` only when one was chosen.
- 400 if `mode` is missing, or if `lat`/`lon` are incomplete or out of range.

### GET /api/geocode?q=boston

Searches for matching cities using Open-Meteo's free Geocoding API (no API key).

- 200: `{"results": [{"name": "Boston", "region": "Massachusetts", "country": "United States", "label": "Boston, Massachusetts, United States", "lat": 42.3584, "lon": -71.0598}]}`
- 400: `{"error": "city query is required."}`
- 502: `{"error": "..."}` when the geocoding service cannot be reached or returns invalid data.

## Available in Project 5

Garment objects may include an optional `"photo_url": "/uploads/<filename>"` field when a photo has been uploaded. When a garment has no photo, `photo_url` is omitted.

### POST /api/garments/{id}/photo

Accepts `multipart/form-data` with a `photo` file field. Only real JPEG, PNG, GIF, or WebP images up to 5 MB are accepted (checked by file signature, not just filename). Saved under a generated UUID filename.

- 200: `{"photo_url": "/uploads/<uuid>.<ext>", "garment": Garment}`
- 400: missing file or unsupported/invalid image
- 404: `{"error": "garment not found."}`
- 413: file larger than 5 MB

### DELETE /api/garments/{id}/photo

Removes the uploaded photo from the garment and deletes the file from disk.

- 200: `{"garment": Garment}`
- 404: `{"error": "garment not found."}`

### GET /uploads/{filename}

Serves a validated uploaded photo from `app/uploads/`. Returns 404 if the filename is invalid or does not exist.

### GET /api/favorites

Returns all saved favorite outfits, newest first. If a garment used by a favorite was later deleted, that slot has `"garment": null` and `"missing": true`.

Response 200:

```json
{
  "favorites": [
    {
      "id": 1,
      "mode": "casual",
      "created_at": "2026-12-28T12:00:00Z",
      "items": [
        {"slot": "top", "garment_id": 1, "garment": Garment, "missing": false},
        {"slot": "bottom", "garment_id": 2, "garment": null, "missing": true}
      ]
    }
  ]
}
```

### POST /api/favorites

Saves an outfit as a favorite.

Body: `{"mode": "casual", "outfit": {"top": 1, "bottom": 2, "shoes": 3}}` (or with optional `"jacket"`). Values are garment IDs (integer).

- 201: `{"id": 1, "favorite": Favorite}`
- 400: invalid body, missing mode, or empty/invalid outfit slots

### DELETE /api/favorites/{id}

- 200: `{"deleted": 1}`
- 404: `{"error": "favorite not found."}`

### POST /api/scan

Accepts `multipart/form-data` with a `photo` file field (same JPEG/PNG/GIF/WebP and 5 MB rules as photo upload). Calls the server-side Gemini vision tagger using `GEMINI_API_KEY` from the environment. Nothing is saved to the database.

- 200: `{"suggestion": {"name": "White crew tee", "category": "top", "color": "white", "season": "summer", "modes": ["casual"]}}`
- 400: missing or invalid image
- 413: file larger than 5 MB
- 429: rate limit exceeded (`{"error": "..."}`)
- 502: invalid or failed model response (`{"error": "..."}`)
- 503: `GEMINI_API_KEY` is not configured (`{"error": "..."}`)

### App shell routes (PWA)

| Route | Purpose |
|---|---|
| `GET /manifest.webmanifest` | Web app manifest for installability |
| `GET /sw.js` | Root-scoped service worker (never caches `/api/*`, `/uploads/*`, `/login`, or `/closet`) |

## Authentication and security

All pages (`/` and `/closet`), API routes (`/api/*`), and uploaded photos (`/uploads/*`) require a signed-in session. Only `/health`, `/login`, `/static/*`, `/manifest.webmanifest`, and `/sw.js` are public.

- Unauthenticated page requests (`GET /`, `GET /closet`) redirect (`302`) to `/login`.
- Unauthenticated API or photo requests (`/api/*`, `/uploads/*`) return `401 {"error": "Sign in required."}`.
- `POST`, `PUT`, `PATCH`, and `DELETE` requests require a valid CSRF token via the `X-CSRF-Token` header (API calls) or `csrf_token` form field (HTML forms), returning `403` when missing or invalid.
- Password (`APP_PASSWORD`) and session key (`FLASK_SECRET_KEY`) come from server environment variables. Never put them in code, Git, logs, or the browser.
- Debug mode is off in production (`DEBUG = False`).

### GET /login

Shows the password sign-in page and sets a session CSRF token.

### POST /login

Accepts `application/x-www-form-urlencoded` with `password` and `csrf_token`.

- 302: redirects to `/` on success.
- 401: renders `/login` with a plain error message when the password is wrong.
- 403: invalid or missing CSRF token.
- 429: too many failed attempts (5 failures per 15 minutes per IP).
- 503: `APP_PASSWORD` (or `FLASK_SECRET_KEY` in production) is not configured on the server.

### POST /logout

Clears the signed-in session (requires a valid `csrf_token` form field or `X-CSRF-Token` header) and redirects (`302`) to `/login`.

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
- 400 if `mode` is missing.

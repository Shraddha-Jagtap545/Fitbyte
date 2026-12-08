# FitByte Recommender (Python)

The Python service behind FitByte's **"Recommended for you"** list. Given an athlete's profile and a list of
opportunities (trials, tournaments, coaching), it ranks the opportunities and explains each match in plain English.

## How the ranking works
**Step 1 – Hard rules** (an opportunity that fails any of these is never shown):
- the sport must match
- the opportunity must not be in the past
- the athlete's age must be inside the opportunity's age range (if the age is known)
- the athlete must not have applied already

**Step 2 – Score out of 100** for the opportunities that pass:

| Part | Weight | How it is scored |
|---|---|---|
| Skill level | 40 | Same level = full marks, one level apart = 60%, two apart = 20%, further = 0 |
| Location | 30 | Same city = full marks, online / any location = 70%, other city = 30% |
| Timing | 20 | Within 14 days = full marks, then 80%, 50% and 30% as the date gets further away |
| Age fit | 10 | Full marks if the opportunity has an age range the athlete fits, otherwise half |

Ties are broken by the earlier date, then by id, so results are always in a stable order.
Each result comes with a list of reasons, for example *"Right level (intermediate)"* and *"In your city (Pune)"*.

## API
`GET /health` returns `{"status": "ok"}`.

`POST /recommend`
```json
{
  "athlete": {"sport": "Cricket", "level": "intermediate", "city": "Pune", "age": 19},
  "applied_ids": ["o3"],
  "limit": 5,
  "opportunities": [
    {"id": "o1", "title": "Pune Premier Trials", "sport": "Cricket", "level": "intermediate",
     "city": "Pune", "date": "2027-03-10", "age_min": 16, "age_max": 23}
  ]
}
```
Response:
```json
{"count": 1, "recommendations": [
  {"id": "o1", "title": "Pune Premier Trials", "score": 86.0, "date": "2027-03-10",
   "reasons": ["Matches your sport (Cricket)", "Right level (intermediate)", "In your city (Pune)",
               "In about 3 months", "Fits your age group"]}
]}
```
Levels are `beginner`, `intermediate`, `advanced` or `professional`. Dates use the format `YYYY-MM-DD`.
Invalid data returns HTTP 400 with a clear message, for example `athlete: level must be one of [...]`.

## Design notes
- The service is **stateless**: the Flutter app reads opportunities from Firestore and sends them with the
  request, so the service needs no database credentials.
- The scoring code (`scoring.py`) is separate from the web layer (`app.py`), which keeps it easy to test.
- `test_recommender.py` has 20 unit tests covering the rules, the scoring order, tie-breaking, wording and the API errors.

## Files
`scoring.py` (ranking logic) · `app.py` (Flask API) · `test_recommender.py` (tests) ·
`sample_request.json` (example input) · `requirements.txt`

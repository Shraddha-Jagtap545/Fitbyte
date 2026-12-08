# FitByte – Sports Networking Platform

FitByte is a sports networking platform that connects **athletes** with **sports organizations**.
Organizations post trials, tournaments and coaching opportunities, and athletes discover the ones that suit them.
Selected for **Smart India Hackathon 2025**.

> **Status:** the Python recommendation service is complete and tested. The Flutter mobile app and the
> Firebase backend are under development.

## The problem
Talented athletes, especially outside big cities, often miss opportunities because trials and tournaments are
shared through scattered WhatsApp groups and word of mouth. Organizations, in turn, struggle to reach athletes
who fit their requirements. FitByte puts both sides in one place.

## What is built so far: the recommendation service
A Python service that ranks opportunities for each athlete and explains every match.

1. **Hard rules:** the sport must match, the opportunity must not be in the past, the athlete's age must fit
   the age range, and the athlete must not have applied already.
2. **Score out of 100:** skill level (40), location (30), timing (20) and age fit (10).
3. Each result comes with reasons such as *"Right level (intermediate)"* and *"In your city (Pune)"*.

Example: for a 19-year-old intermediate cricketer in Pune, a trial in Pune at the same level scores 86,
an online beginner camp scores 56, and a professional-level camp in Mumbai scores 28.

Details and the API format are in [`recommender/README.md`](recommender/README.md).

## Planned features
**Athletes:** sign up, create a profile, browse and filter opportunities, apply, and get recommendations.
**Organizations:** sign up, post opportunities, and see who applied.

## Tech stack
| Part | Technology | Status |
|---|---|---|
| Recommendation service | Python, Flask, `unittest` (20 tests) | Done |
| Mobile app | Flutter (Dart) | Planned |
| Accounts and database | Firebase Authentication, Cloud Firestore | Planned |

## Project structure
```
fitbyte/
├── recommender/    # Python recommendation service and tests
└── README.md
```

## Roadmap
- [x] Python recommendation service with tests
- [ ] Flutter app: authentication and profiles
- [ ] Opportunities and applications
- [ ] Connect the app to the recommendation service

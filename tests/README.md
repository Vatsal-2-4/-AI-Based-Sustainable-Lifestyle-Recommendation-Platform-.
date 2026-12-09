# Tests

The account journey test uses Streamlit AppTest and a temporary SQLite database. It covers account creation, profile and estimate saves, draft resume, goal progress, sign-out and sign-in, account isolation, legacy estimates, and JSON/SQLite restore. On Windows, AppTest needs local socket access for its event loop.

Run the application smoke and unit tests from the project root:

```bash
python -m unittest discover -s tests -v
```

The suite uses temporary SQLite databases and covers:

- Password hashing, authentication, validation, CRUD persistence, and schema migration.
- Footprint annualization, input rejection, and separate water/waste indicators.
- Recommendation ranking, matched-habit explanations, and eligibility filters.
- Account-only SQLite backups, password-hash omission, and demo-only reset behavior.

The tests do not use the application's local database file or delete user records.

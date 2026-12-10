# Public HTTP contract

The synthetic service listens only on 127.0.0.1, with isolated in-memory state per instance. `GET /items` returns `200 {"items": [string], "date": "YYYY-MM-DD"}`; its clock is injected by the caller. `POST /items` accepts `{"name": string}` and returns 201 with `{"message":"Item added"}`, 400 for invalid/empty names, or 409 for a duplicate. Unknown paths return 404. The API acceptance suite uses only Python's standard library and does not import or launch a browser.

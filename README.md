# Root Finding Algorithms Visualizer

A Django + DRF backend that parses user-supplied math expressions with SymPy
and runs four classical root-finding algorithms (Bisection, Newton-Raphson,
Secant, Regula Falsi) step by step. A React frontend (built separately) calls
the REST endpoints to animate the iterations.

The full specification this codebase implements lives in
[`system.md`](./system.md).

## Project layout

```
config/        Django settings, URL routing, WSGI/ASGI entrypoints
algorithms/    Domain layer
  parser.py      SymPy-based expression parsing + numerical evaluation
  base.py        RootFindingMethod abstract base, AlgorithmState, registry
  methods/       Bisection, Newton-Raphson, Secant, Regula Falsi
api/           DRF serializers + views
manage.py
Dockerfile     Used by Railway for production
env.example    Template for the local .env file
```

## REST API

| Method | Path             | Purpose                                                      |
|--------|------------------|--------------------------------------------------------------|
| GET    | `/health`        | Liveness probe for Railway                                   |
| GET    | `/api/methods/`  | List every registered algorithm and its required inputs      |
| POST   | `/api/parse/`    | Validate an expression, return SymPy form + symbolic derivative |
| POST   | `/api/sample/`   | Sample `f(x)` over `[x_min, x_max]` for plotting              |
| POST   | `/api/solve/`    | Run a method to completion (tolerance or max iterations)     |
| POST   | `/api/step/`     | Advance a method by one iteration (for Play / Pause / Step)  |

### Example request — run Bisection

```bash
curl -X POST http://localhost:8000/api/solve/ \
  -H 'Content-Type: application/json' \
  -d '{
        "expression": "x^3 - x - 2",
        "method": "bisection",
        "inputs": {"a": 1, "b": 2},
        "tolerance": 1e-6,
        "max_iterations": 50
      }'
```

## Running locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp env.example .env   # then fill in values (SECRET_KEY at minimum)

python manage.py migrate
python manage.py runserver
```

The server uses SQLite by default. Set `DATABASE_URL` in `.env` to point at
Postgres (e.g. the Railway-managed add-on).

## Adding a new algorithm

1. Create a module under `algorithms/methods/`.
2. Subclass `RootFindingMethod` and decorate it with `@MethodRegistry.register`.
3. Implement `initial_state`, `step`, and `is_converged`.
4. Add the import to `algorithms/methods/__init__.py`.

No other file needs to change — the new method shows up automatically in
`/api/methods/` and the `/api/solve/` / `/api/step/` endpoints.

## Deploying to Railway

The repo ships a `Dockerfile` that builds the project, runs
`collectstatic`, and serves through Gunicorn on `$PORT`. Set the variables
listed in `env.example` (`SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`,
`DATABASE_URL`, `CORS_ALLOWED_ORIGINS`, `PORT`) in the Railway dashboard.
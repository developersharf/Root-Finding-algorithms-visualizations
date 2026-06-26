# Root Finding Algorithms Visualizer — System Specification

## 1. Project Overview

This tool helps students, engineers, and anyone working with numerical methods see how root-finding algorithms actually behave. Instead of reading formulas on a page, users type in a function, pick a method, and watch the algorithm close in on a root step by step.

## 2. Core Goals

- Help users build real intuition for how each algorithm converges
- Make it easy to compare two or more methods side by side on the same function
- Keep the codebase open enough that new algorithms can be dropped in later without a rewrite

## 3. User Interface Requirements

- Function input field accepting standard math notation, e.g. `x^3 - x - 2`
- A safe expression parser used instead of raw `eval`, to avoid security issues
- Input fields for an initial guess, or two bounds/guesses depending on the method chosen
- Algorithm picker with single-select and multi-select (comparison) modes
- Run, Step, Pause, and Reset controls
- A graph area plotting the function curve with markers for every iteration

## 4. Supported Algorithms

### Bisection Method
- Inputs needed — two bounds `a` and `b` where `f(a)` and `f(b)` have opposite signs
- Iteration formula — `c = (a + b) / 2`, then the interval narrows based on the sign of `f(c)`
- Stop condition — interval width below tolerance, or the max iteration count is hit

### Newton-Raphson Method
- Inputs needed — one initial guess `x0`, plus `f'(x)` (symbolic or numerical)
- Iteration formula — `x_(n+1) = x_n − f(x_n) / f'(x_n)`
- Stop condition — `|x_(n+1) − x_n|` below tolerance, or max iterations hit
- Edge case handling — flag near-zero derivative values so the method doesn't blow up

### Secant Method
- Inputs needed — two initial guesses `x0` and `x1`
- Iteration formula — `x_(n+1) = x_n − f(x_n) * (x_n − x_(n−1)) / (f(x_n) − f(x_(n−1)))`
- Stop condition — same as Newton-Raphson

### Regula Falsi (False Position) Method
- Inputs needed — two bounds `a` and `b` where `f(a)` and `f(b)` have opposite signs
- Iteration formula — `c = (a·f(b) − b·f(a)) / (f(b) − f(a))`
- Stop condition — interval width or function value below tolerance

### Future algorithm slots
- Fixed-Point Iteration
- Brent's Method
- Muller's Method
- Each new method follows the same plug-in interface described in Section 11

## 5. Mathematical Function Handling

- The frontend sends the raw function string to a Django REST Framework endpoint for parsing and validation
- The backend parses the expression with SymPy, which also handles symbolic differentiation
- Numerical evaluation at each iteration step uses NumPy
- Support `+ − * / ^`, parentheses, and common functions (`sin`, `cos`, `tan`, `exp`, `log`, `sqrt`, `abs`)
- Invalid expressions return a clear error message with an HTTP 400 status, shown to the user in plain language

## 6. Visualization Requirements

- Plot the function curve across a user-adjustable x-range
- Mark the initial guess(es) on the graph
- Animate each iteration — point + tangent line for Newton-Raphson, secant line for the Secant Method, shrinking interval for Bisection and Regula Falsi
- Color-code converged points differently from in-progress points
- Support overlaying multiple algorithms on one graph for side-by-side comparison
- Include zoom and pan so users can inspect convergence near the root up close

## 7. Convergence Criteria

- Tolerance setting — default `1e-6`, user-adjustable
- Maximum iteration cap — default `100`, user-adjustable
- Stop the loop once either condition is met, and report which one triggered the stop
- Detect and report divergence, oscillation, or failure to converge within the cap

## 8. Error Estimation

- Track absolute error `|x_(n+1) − x_n|` at every step
- Track relative error where it applies
- Plot error against iteration number on a log scale, so convergence-rate differences between methods are easy to spot
- Estimate and display the order of convergence where possible

## 9. User Controls

- Play and pause the animation
- Step forward and step backward through iterations
- Adjustable playback speed (slider or presets)
- Reset to the initial state without reloading the page
- Switch the active algorithm mid-session without losing the current function input

## 10. Result Presentation

- Final root value, shown to the precision the tolerance allows
- Total iteration count
- Final error value
- A full iteration table — guess, function value, error, per step
- Export option for the iteration table (CSV or copyable text)

## 11. Extensibility Architecture

Each algorithm lives as its own module in the Django backend, behind one shared base class:

```python
class RootFindingMethod(ABC):
    name: str
    required_inputs: list[str]  # e.g. ["x0"] or ["a", "b"]

    @abstractmethod
    def step(self, state: AlgorithmState) -> AlgorithmState:
        ...

    @abstractmethod
    def is_converged(self, state: AlgorithmState, tolerance: float) -> bool:
        ...
```

- New methods register into a central algorithm registry — no changes needed anywhere else in the app
- The frontend stays fully decoupled from algorithm logic — it just renders whatever iteration data the API returns
- The API exposes endpoints for listing available methods, running a full solve, and stepping through one iteration at a time

## 12. Documentation and Tutorials

- A short explainer per algorithm — the theory, the formula, where it shines, where it fails
- One worked example per method, using a simple function like `x^2 − 4`
- A glossary covering tolerance, convergence order, and divergence
- Inline tooltips on the UI controls

## 13. Suggested Tech Stack

- Frontend — React, with a charting library such as Plotly, Recharts, or D3
- Backend — Django with Django REST Framework, exposing the algorithm endpoints
- Math engine — SymPy for parsing and symbolic differentiation, NumPy for numerical steps
- State management on the frontend — React hooks, or a lightweight store like Zustand
- Database — PostgreSQL, using Railway's managed Postgres add-on, useful once saved sessions or function history get added
- Deployment target — Railway, using the Dockerfile and environment setup in Section 15

## 14. Acceptance Criteria

- A user types a function, picks a method, and watches the iterations animate on the graph
- Switching methods on the same function produces correct, independent results for each
- Error and convergence data update live as iterations run
- A new algorithm module can be added without touching the UI or visualization code
- Invalid input — bad syntax, no sign change for bracketing methods, a zero derivative for Newton-Raphson — produces a clear, non-crashing error message

## 15. Deployment (Railway)

- The app ships with one Dockerfile that builds the Django backend, collects static files, and serves everything through Gunicorn
- Railway reads the Dockerfile directly, so no extra build configuration is needed on Railway's side
- Environment variables stay out of the codebase and get supplied through Railway's environment settings, mirrored locally in a `.env` file (use `.env.example` as the template)
- Required variables include `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `DATABASE_URL`, `CORS_ALLOWED_ORIGINS`, and `PORT`
- A `/health` endpoint is exposed so Railway can confirm the app is live after each deploy
- Static files are served with whitenoise, so a separate static file host isn't needed at this stage

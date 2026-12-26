# Frontend — AI Builder Studio

React + Vite (JavaScript + CSS) frontend for AI Builder Studio.

## Commands

Run from `frontend/`:

```bash
npm install        # install dependencies from package-lock.json
npm run dev        # start the dev server at http://localhost:5173
npm run build      # produce a production build in dist/
npm run preview    # preview the production build locally
npm run lint       # lint with oxlint
npm test           # run tests once with Vitest
npm run test:watch # run tests in watch mode
```

Or use the root `Makefile` (`make setup`, `make frontend`, `make test-frontend`) from the repository root.

## Layout

```text
frontend/
├── index.html          # Vite entry HTML
├── vite.config.js      # Vite + Vitest configuration
├── package.json        # scripts and dependencies
├── .oxlintrc.json      # lint configuration
├── .env.example        # documented VITE_* variables (safe defaults)
├── public/             # static files served as-is
└── src/
    ├── main.jsx        # React entry point
    ├── App.jsx         # root component
    ├── App.css
    ├── index.css
    ├── App.test.jsx
    └── test/
        └── setup.js    # Vitest setup (jest-dom matchers)
```

## Environment

Copy `.env.example` to `.env` to override local values. Only variables prefixed
with `VITE_` are exposed to browser code.

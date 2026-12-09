# ReviewRadar frontend

React and Vite interface for preference-aware restaurant search, review evidence and AI comparison. See the [main README](../README.md) for dataset and backend setup.

Use Node.js 22 (tested with 22.23.3). From this directory:

```bash
npm ci
npm run lint
npm run dev
```

Open the URL printed by Vite (normally http://localhost:5173). Start the FastAPI backend separately; inspect `vite.config.js` for the development API proxy target. API calls use `/api`.

```bash
npm run build
```

The Docker deployment builds the frontend and serves it through Nginx, which proxies API requests to FastAPI. See `Dockerfile` and `nginx.conf`.

# Deployment Notes

Target layout on the server:

- `/var/www/thesis-selection/index.html`
- `/var/www/thesis-selection/assets/...`
- backend runs on `127.0.0.1:8002`

## Files to keep

- `backend/`
- `frontend-vue2/`
- `static-vue2/`
- `data/`
- `sql/`

Legacy files already removed:

- `app.py`
- `frontend/`
- `static/`

## Build

```powershell
cd frontend-vue2
npm.cmd run build
```

## Copy static files

Copy the contents of `static-vue2/` to `/var/www/thesis-selection/`.

## Run backend

Use an environment file on the server, for example:

```text
DATABASE_URL=sqlite:////var/www/thesis-selection/data/thesis_selection_v2.db
APP_ENV=production
AUTH_SECRET=replace-with-a-fixed-random-secret
```

Start the API with `uvicorn backend.app.main:app --host 127.0.0.1 --port 8002`.

## Nginx

Use `nginx-thesis-selection.conf` as the site config and reload Nginx.

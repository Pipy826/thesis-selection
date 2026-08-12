# Deployment Notes

Target layout on the server:

- `/var/www/thesis-selection-mobile/index.html`
- `/var/www/thesis-selection-mobile/assets/...`
- `/var/www/thesis-selection-desktop/index.html`
- `/var/www/thesis-selection-desktop/assets/...`
- backend runs on `127.0.0.1:8002`

## Files to keep

- `backend/`
- `frontend-vue2/`
- `frontend-vue3/`
- `static-vue2/`
- `static-vue3/`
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
cd ../frontend-vue3
npm.cmd run build
```

## Copy static files

Copy the contents of `static-vue2/` to `/var/www/thesis-selection-mobile/`.
Copy the contents of `static-vue3/` to `/var/www/thesis-selection-desktop/`.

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

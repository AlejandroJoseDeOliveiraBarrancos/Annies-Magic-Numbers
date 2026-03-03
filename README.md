# Annies-Magic-Numbers

This repository showcases mapping business requirements to solid and reliable solutions. It provides a **profitability analytics** API and dashboard: top products, top brands, loss-makers, and dataset overviews, with **JWT sign-in** for access control.

See presentation video [here](https://www.loom.com/share/25b378a5287544ba80fbf012461e58db) 
---

## How to start the app

### Option A: Docker Compose (API + Redis)

1. **Put your datasets** in the `data/` folder (see [Where to put datasets](#where-to-put-datasets)).
2. From the project root:
   ```bash
   docker compose up --build
   ```
3. API: **http://localhost:8000**  
   Docs: **http://localhost:8000/docs**

### Option B: Local development

1. **Python API**
   - Create a virtualenv, install deps, set `DATA_DIR` and optionally `REDIS_URL`:
     ```bash
     cd server
     pip install -r requirements.txt
     set DATA_DIR=..\data          # Windows
     # export DATA_DIR=../data     # Linux/macOS
     uvicorn server.main:app --reload --host 0.0.0.0 --port 8000
     ```
   - If you use Redis for caching, set `REDIS_URL` (e.g. `redis://localhost:6379/0`). Otherwise the app still runs; cache is skipped when Redis is unavailable.

2. **Web dashboard**
   - From the project root:
     ```bash
     cd web
     npm install
     npm run dev
     ```
   - Open **http://localhost:5173**. Sign in with the [admin credentials](#admin-credentials); the app will call the API at **http://localhost:8000** (override with `VITE_API_BASE_URL` if needed).

---

## Where to put datasets

Place the CSV files in a folder that the API uses as **data directory**:

- **Docker:** the compose file mounts `./data` into the container at `/app/data`. So put the files in the **`data/`** directory at the project root.
- **Local run:** set the `DATA_DIR` environment variable to that folder (e.g. `data` or an absolute path).

**Required files** (exact names):

| File name | Purpose |
|-----------|---------|
| `SalesFINAL12312016.csv` | Sales data |
| `PurchasesFINAL12312016.csv` | Purchases |
| `InvoicePurchases12312016.csv` | Vendor invoices (freight) |
| `2017PurchasePricesDec.csv` | Purchase prices (fallback) |
| `BegInvFINAL12312016.csv` | Beginning inventory |
| `EndInvFINAL12312016.csv` | Ending inventory |

Example layout:

```
Annies-Magic-Numbers/
  data/
    SalesFINAL12312016.csv
    PurchasesFINAL12312016.csv
    InvoicePurchases12312016.csv
    2017PurchasePricesDec.csv
    BegInvFINAL12312016.csv
    EndInvFINAL12312016.csv
```

---

## Admin credentials

Sign-in is **username + password** only (no registration). The server accepts a single built-in admin user:

| Field | Value |
|-------|--------|
| **Username** | `Admin123` |
| **Password** | `123456` |

Use these on the web app sign-in page. On success you receive a **JWT**; the dashboard sends it in the `Authorization: Bearer <token>` header for all protected API calls.

**Security note:** Change these credentials (and/or add a proper user store) for any non-demo use. See [Considerations](#considerations).

---

## Considerations

- **Authentication:** The app uses **JWT authentication**. Sign-in is the only auth flow; there is no sign-up or password reset. Admin credentials are fixed in code (`server/repositories/auth_repository.py`). For production, use a secret store or database and set `JWT_SECRET` (and optionally `JWT_EXPIRE_MINUTES`) via environment variables.
- **CORS:** The API allows origins `http://localhost:5173` and `http://127.0.0.1:5173` for the local Vite dev server. Adjust in `server/main.py` if you host the frontend elsewhere.
- **Data directory:** The API reads CSVs from `DATA_DIR`. With Docker, `./data` is mounted read-only. Ensure the CSV columns and filenames match what the repository expects (see `server/repositories/repository.py`).
- **Redis:** Optional. Used for caching profitability and dataset overview responses. If `REDIS_URL` is not set or Redis is down, the API still runs; it just won’t cache.
- **Performance:** Large sales files are read in chunks. You can tune `SALES_CHUNKSIZE` (default 500,000) via the environment if needed.


See presentation video [here](https://www.loom.com/share/25b378a5287544ba80fbf012461e58db)
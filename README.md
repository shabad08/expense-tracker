# Expense tracker, multi-user

## Run on your computer (Windows)
Terminal 1:

    py -m venv venv
    venv\Scripts\activate
    cd backend
    pip install -r requirements.txt
    python app.py

Terminal 2:

    cd frontend
    npm install
    npm run dev

Open http://localhost:5173 and create an account.
Optional sample data (in backend, venv active): python seed.py yourusername

## Deploy (one web service plus PostgreSQL)
The host needs both Python and Node during the build.

Build command:

    cd frontend && npm install && npm run build && cd ../backend && pip install -r requirements.txt

Start command:

    cd backend && python app.py

Environment variables:
- PRODUCTION=1
- SECRET_KEY: output of  python -c "import secrets; print(secrets.token_hex(32))"
- DATABASE_URL: the PostgreSQL connection string from your host

Use the host's HTTPS address. Login cookies do not work over plain HTTP in production.

## Limits
- No password reset or email verification.
- Login rate limits are kept in memory: use one server instance.
- Tables are created automatically; there are no migrations for later schema changes.

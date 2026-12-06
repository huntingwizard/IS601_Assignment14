Docker Hub: https://hub.docker.com/r/huntingwizard/IS601_Assignment14 

GitHub repository: https://hub.docker.com/r/huntingwizard/601_module14/tags

# Calculations App: BREAD Operations with FastAPI

A FastAPI application where users register, log in, and manage their own calculations through full BREAD operations (Browse, Read, Edit, Add, Delete). It has a JWT-authenticated REST API, a Jinja2 front end with client-side validation, unit, integration, and Playwright end-to-end tests, and a GitHub Actions pipeline that tests the app, scans the image, and pushes it to Docker Hub.

## ✨ Features

- User registration and login (username or email) with bcrypt password hashing and JWT access and refresh tokens
- BREAD endpoints for calculations, scoped to the logged-in user
- Calculation types: addition, subtraction, multiplication, and division, applied across two or more numbers in order (for example `100, 2, 5` divides as 100 / 2 / 5)
- Front-end pages: home, register, login, dashboard (browse, add, delete), view (read), and edit
- Client-side validation (numeric checks, at least two numbers, valid operation, division by zero) that the server **also** enforces
- Unit, integration, and Playwright E2E tests
- CI/CD: Postgres service, test suites, Trivy vulnerability scan, Docker Hub deployment

## 🗂️ Project Structure

```
app/
  auth/          JWT, dependencies, Redis token blacklist
  core/          Settings (config.py)
  models/        SQLAlchemy models (User, Calculation)
  operations/    Basic arithmetic functions
  schemas/       Pydantic request and response schemas
  database.py    Engine, session, and Base
  main.py        FastAPI app, page routes, and API routes
templates/       Jinja2 pages (layout, index, login, register, dashboard, view, edit)
static/          CSS and JavaScript (static/js/script.js holds shared validation helpers)
tests/
  unit/          Unit tests
  integration/   API and database tests
  e2e/           Playwright browser tests
.github/workflows/   CI/CD pipeline
Dockerfile, docker-compose.yml, init-db.sh, pytest.ini, requirements.txt
```

---

# 📦 Project Setup

---

# 🧩 1. Install Homebrew (Mac Only)

> Skip this step if you're on Windows.

Homebrew is a package manager for macOS.  
You’ll use it to easily install Git, Python, Docker, etc.

**Install Homebrew:**

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

**Verify Homebrew:**

```bash
brew --version
```

If you see a version number, you're good to go.

---

# 🧩 2. Install and Configure Git

## Install Git

- **MacOS (using Homebrew)**

```bash
brew install git
```

- **Windows**

Download and install [Git for Windows](https://git-scm.com/download/win).  
Accept the default options during installation.

**Verify Git:**

```bash
git --version
```

---

## Configure Git Globals

Set your name and email so Git tracks your commits properly:

```bash
git config --global user.name "Your Name"
git config --global user.email "your_email@example.com"
```

Confirm the settings:

```bash
git config --list
```

---

## Generate SSH Keys and Connect to GitHub

> Only do this once per machine.

1. Generate a new SSH key:

```bash
ssh-keygen -t ed25519 -C "your_email@example.com"
```

(Press Enter at all prompts.)

2. Start the SSH agent:

```bash
eval "$(ssh-agent -s)"
```

3. Add the SSH private key to the agent:

```bash
ssh-add ~/.ssh/id_ed25519
```

4. Copy your SSH public key:

- **Mac/Linux:**

```bash
cat ~/.ssh/id_ed25519.pub | pbcopy
```

- **Windows (Git Bash):**

```bash
cat ~/.ssh/id_ed25519.pub | clip
```

5. Add the key to your GitHub account:
   - Go to [GitHub SSH Settings](https://github.com/settings/keys)
   - Click **New SSH Key**, paste the key, save.

6. Test the connection:

```bash
ssh -T git@github.com
```

You should see a success message.

---

# 🧩 3. Clone the Repository

Now you can safely clone the course project:

```bash
git clone <repository-url>
cd <repository-directory>
```

---

# 🛠️ 4. Install Python 3.10+

## Install Python

- **MacOS (Homebrew)**

```bash
brew install python
```

- **Windows**

Download and install [Python for Windows](https://www.python.org/downloads/).  
✅ Make sure you **check the box** `Add Python to PATH` during setup.

**Verify Python:**

```bash
python3 --version
```
or
```bash
python --version
```

> Python 3.12 is recommended. It matches the Docker image and the CI pipeline.

---

## Create and Activate a Virtual Environment

(Optional but recommended)

```bash
python3 -m venv venv
source venv/bin/activate   # Mac/Linux
venv\Scripts\activate.bat  # Windows
```

### Install Required Packages

```bash
pip install -r requirements.txt
playwright install --with-deps chromium   # browser used by the E2E tests
```

---

# 🐳 5. Docker Setup

Docker runs the app, the Postgres database, and pgAdmin together.

## Install Docker

- [Install Docker Desktop for Mac](https://www.docker.com/products/docker-desktop/)
- [Install Docker Desktop for Windows](https://www.docker.com/products/docker-desktop/)

## Build Docker Image

```bash
docker build -t <image-name> .
```

---

# 🚀 6. Running the Project

## With Docker Compose (recommended)

```bash
docker compose up --build
```

This starts the app, Postgres, and pgAdmin. The project folder is mounted into the container and uvicorn runs with `--reload`, so code changes restart the server automatically. Stop everything with `docker compose down`.

| Page | URL |
|---|---|
| Home | http://localhost:8000/ |
| Register | http://localhost:8000/register |
| Login | http://localhost:8000/login |
| Dashboard (browse, add, delete) | http://localhost:8000/dashboard |
| View a calculation (read) | http://localhost:8000/dashboard/view/{id} |
| Edit a calculation | http://localhost:8000/dashboard/edit/{id} |
| API docs (Swagger) | http://localhost:8000/docs |
| API docs (ReDoc) | http://localhost:8000/redoc |
| pgAdmin | http://localhost:5050 (login: `admin@example.com` / `admin`) |

## Without Docker for the app

Run Postgres in Docker and the app on your machine:

```bash
docker compose up -d db
export DATABASE_URL=postgresql://postgres:postgres@localhost:5432/fastapi_db   # Windows: set DATABASE_URL=...
uvicorn app.main:app --reload
```

---

# 🧮 7. Using the App and the API

## Using the front end

1. Open `/register` and create an account. All fields are required, and the password needs at least 8 characters with an uppercase letter, a lowercase letter, a number, and a special character.
2. Log in at `/login`. On success the JWT is stored in `localStorage` and you are redirected to the dashboard.
3. On the dashboard:
   - **Add**: choose an operation, enter numbers separated by commas (for example `5, 10, 15`), and click Calculate.
   - **Browse**: the history table lists only your calculations.
   - **Read**: click **View** on a row to see its details.
   - **Edit**: click **Edit** to change the numbers. The result is recomputed, and the operation type can't be changed once created.
   - **Delete**: click **Delete** (from the table or the view page) and confirm.

**Client-side checks:** at least two numbers, every entry must be a valid number, and division by zero is blocked. The server enforces these rules too, so a request that bypasses the browser is still rejected.

## API endpoints

| Method | Path | Description | Auth |
|---|---|---|---|
| POST | `/auth/register` | Register a new user (201) | No |
| POST | `/auth/login` | Log in with JSON, returns access and refresh tokens | No |
| POST | `/auth/token` | Log in with form data (used by Swagger's Authorize button) | No |
| GET | `/calculations` | **Browse**: list your calculations | Yes |
| GET | `/calculations/{id}` | **Read**: get one calculation | Yes |
| PUT | `/calculations/{id}` | **Edit**: update the inputs and recompute the result | Yes |
| POST | `/calculations` | **Add**: create a calculation (201) | Yes |
| DELETE | `/calculations/{id}` | **Delete**: remove a calculation (204) | Yes |
| GET | `/health` | Health check | No |

Example request body for `POST /calculations`:

```json
{ "type": "division", "inputs": [100, 2, 5] }
```

**Status codes:** `201` created, `204` deleted, `400` invalid id format, duplicate user, or a calculation that can't be computed, `401` missing or invalid token or wrong credentials, `404` not found (including another user's calculation), and `422` request body fails schema validation (unknown type, fewer than two inputs, non-numeric input, or division by zero).

## Manual checks with OpenAPI

1. Open http://localhost:8000/docs.
2. Run `POST /auth/register`, then `POST /auth/login` and copy the `access_token`.
3. Click **Authorize** (top right) and log in with your username and password.
4. Try each endpoint in turn: `POST /calculations`, `GET /calculations`, `GET /calculations/{id}`, `PUT /calculations/{id}`, and `DELETE /calculations/{id}`.
5. Try bad input (`{"type": "power", "inputs": [2, 3]}` or a division by zero) and confirm a `422`.
6. Call `GET /calculations` without authorizing and confirm a `401`.

---

# 🧪 8. Running the Tests

> ⚠️ The test setup **drops and recreates all tables**. Use the dedicated test database below and never a database that holds data you need.

```bash
# 1. Start Postgres (init-db.sh also creates the fastapi_test_db database)
docker compose up -d db

# 2. Install dependencies and the Playwright browser
pip install -r requirements.txt
playwright install --with-deps chromium

# 3. Point the tests at the test database
export DATABASE_URL=postgresql://postgres:postgres@localhost:5432/fastapi_test_db   # Windows: set DATABASE_URL=...

# 4. Run each group
python -m pytest tests/unit -v
python -m pytest tests/integration --run-slow -v
python -m pytest tests/e2e -v

# Or everything at once
python -m pytest --run-slow -v
```

Useful options: `-s` shows the server's output during E2E runs, `--preserve-db` keeps the tables after the run, and the coverage report is printed in the terminal and written to `htmlcov/`.

| Suite | Location | What it covers |
|---|---|---|
| Unit | `tests/unit/` | Arithmetic functions |
| Integration | `tests/integration/` | Models, schemas, auth, and the BREAD API (`test_calculation_api.py`) |
| E2E (Playwright) | `tests/e2e/` | Login and registration UI, and BREAD in the browser (`test_calculations_ui.py`) |

**Positive scenarios:** create each operation type, browse only your own calculations, read details, edit and recompute, and delete without affecting other calculations.

**Negative scenarios:** invalid numbers and operations (blocked by the browser), the same bad input sent directly to the API (rejected by the server with a `422`), division by zero on create and on edit (the saved data stays unchanged), unauthorized requests (`401`), and one user trying to read, edit, or delete another user's calculation (`404`).

---

# 🔄 9. CI/CD Pipeline

The workflow in `.github/workflows/test.yml` runs on every push and pull request to `main` or `master`:

1. **test**: starts a Postgres service, installs dependencies and Chromium, then runs the unit, integration, and Playwright E2E tests.
2. **security**: builds the Docker image and scans it with Trivy for critical and high vulnerabilities.
3. **deploy**: on a push to `main` or `master`, after the tests and scan pass, builds the image and pushes it to Docker Hub tagged `latest` and with the commit SHA.

Required repository secrets: `DOCKERHUB_USERNAME` and `DOCKERHUB_TOKEN`.

---

# 📥 10. Running the Docker Hub Image

The container needs a Postgres database, so run both on the same network:

```bash
docker network create calc-net

docker run -d --name calc-db --network calc-net \
  -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=fastapi_db postgres:17

# wait a few seconds for Postgres to start, then:
docker run --rm -p 8000:8000 --network calc-net \
  -e DATABASE_URL=postgresql://postgres:postgres@calc-db:5432/fastapi_db \
  huntingwizard/601_module14:latest
```

Open http://localhost:8000. Clean up with:

```bash
docker stop calc-db && docker rm calc-db && docker network rm calc-net
```

---

# 🛟 11. Troubleshooting

| Problem | Fix |
|---|---|
| `duplicate base class TimeoutError` or a 500 on register | The old `aioredis` package doesn't work on Python 3.11+. This project uses `redis` (`app/auth/redis.py`). |
| `playwright install` fails on a new Ubuntu runner | Use `playwright>=1.61` and run `playwright install --with-deps chromium`. |
| `unhashable type: 'dict'` on page load | Use `templates.TemplateResponse(request, "page.html")`, with `request` as the first argument. |
| `ModuleNotFoundError: fastapi` | Activate the virtual environment and reinstall from `requirements.txt`. Use `python -m pytest`. |
| Tests fail with a database error | Confirm Postgres is running (`docker compose up -d db`) and `DATABASE_URL` points at the test database. |

---

# 📸 12. Screenshots

### BREAD operations in the browser
![Dashboard](screenshots/dashboard.png)
![View calculation](screenshots/view.png)
![Edit calculation](screenshots/edit.png)

### GitHub Actions workflow (successful run)
![GitHub Actions](screenshots/github-actions.png)

### Docker Hub deployment
![Docker Hub](screenshots/docker-hub.png)

---

# 📝 13. Reflection

See [REFLECTION.md](REFLECTION.md) for the reflection on this project.

---

# 📤 14. Submission Instructions

After finishing your work:

```bash
git add .
git commit -m "Complete Module X"
git push origin main
```

Then submit the GitHub repository link as instructed.

---

# 🔥 Useful Commands Cheat Sheet

| Action                         | Command                                          |
| ------------------------------- | ------------------------------------------------ |
| Install Homebrew (Mac)          | `/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"` |
| Install Git                     | `brew install git` or Git for Windows installer |
| Configure Git Global Username  | `git config --global user.name "Your Name"`      |
| Configure Git Global Email     | `git config --global user.email "you@example.com"` |
| Clone Repository                | `git clone <repo-url>`                          |
| Create Virtual Environment     | `python3 -m venv venv`                           |
| Activate Virtual Environment   | `source venv/bin/activate` / `venv\Scripts\activate.bat` |
| Install Python Packages        | `pip install -r requirements.txt`               |
| Start the app with Docker      | `docker compose up --build`                     |
| Run all tests                  | `python -m pytest --run-slow -v`                |
| Build Docker Image              | `docker build -t <image-name> .`                |
| Push Code to GitHub             | `git add . && git commit -m "message" && git push` |

---

# 📋 Notes

- Install **Homebrew** first on Mac.
- Install and configure **Git** and **SSH** before cloning.
- Use **Python 3.10+** (3.12 recommended) and **virtual environments** for Python projects.
- **Docker** is needed to run the database, and the tests use it.
- The test database is wiped on every test run, so don't point the tests at real data.

---

# 📎 Quick Links

- [Homebrew](https://brew.sh/)
- [Git Downloads](https://git-scm.com/downloads)
- [Python Downloads](https://www.python.org/downloads/)
- [Docker Desktop](https://www.docker.com/products/docker-desktop/)
- [GitHub SSH Setup Guide](https://docs.github.com/en/authentication/connecting-to-github-with-ssh)
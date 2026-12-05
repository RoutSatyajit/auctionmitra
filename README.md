# AuctionMitra

All-India platform that collects bank and NBFC auction listings (seized/mortgaged properties and repossessed vehicles) from public sources and shows them in one simple, searchable web app and Android app.

## Product Overview

**Users:** Home buyers, investors, used-car dealers, small businesses looking for cheap assets.

**Core Value:** One search across all bank auctions in India, alerts for new matches and price drops, and clear guidance on how to bid on the official bank portal.

**We Never:** Run auctions, take bids, or handle payments. Every listing links to the official notice and the bank's official contact.

## Scope

- **Coverage:** All of India, rolled out state by state (start with Maharashtra, Uttar Pradesh, Tamil Nadu, Gujarat, Karnataka)
- **Asset Types:** Residential, commercial, land/plots, industrial, cars, two-wheelers, commercial vehicles, machinery
- **Platforms:** Responsive web app (installable PWA, SEO-friendly listing pages) and Android app
- **Languages:** English and Hindi at launch; design for more Indian languages

## Hard Constraints

- **Zero Budget:** Use only free tiers and open-source tools
- **Performance:** Must run on low-end Android phones and slow 3G/4G networks
- **Privacy:** Never store, show, or index a borrower's name or personal details
- **Polite Scraping:** Respect robots.txt and site terms, rate-limit, cache, identify our bot
- **Portability:** Docker, standard PostgreSQL, no vendor lock-in

## Tech Stack

| Layer | Choice | Free Option |
|-------|--------|-------------|
| Repo | Monorepo: `/scrapers`, `/backend`, `/web`, `/mobile`, `/shared`, `/docs` | GitHub |
| Scrapers | Python 3.12, Playwright, httpx, BeautifulSoup, pdfplumber, Tesseract OCR | Open source |
| Job Scheduling | APScheduler on the server, or GitHub Actions cron | Free |
| Database | PostgreSQL 16 with PostGIS (location) and pg_trgm (fuzzy search) | Supabase free plan (500 MB) |
| Backend API | FastAPI, SQLAlchemy 2, Alembic migrations, Pydantic | Oracle Cloud Always Free VM (Docker) |
| Job Queue | Postgres table queue (`SELECT ... FOR UPDATE SKIP LOCKED`), no Redis | Free |
| Web App | Next.js (App Router) + Tailwind, PWA, server-rendered listing pages for SEO | Cloudflare Pages or Vercel hobby |
| Android App | React Native with Expo, sharing types and API client with web via `/shared` | Expo free build tier |
| Auth | Supabase Auth: Google sign-in and email magic link (no paid SMS OTP) | Free |
| Maps | Leaflet + OpenStreetMap tiles; PIN code to lat/long from public India PIN code dataset | Free |
| Push | Firebase Cloud Messaging (Android + web push) | Free |
| Alerts | Telegram bot (free), email digest via Brevo free plan; WhatsApp only later as paid feature | Free |
| Monitoring | Sentry free plan, UptimeRobot free, structured JSON logs | Free |

## Architecture

```
Sources → Scrapers → Raw Store → Parser → Clean & Dedupe → Listings Table → API → Web & Android Apps → Alerts Engine → Users
```

## Project Structure

```
auctionmitra/
├── scrapers/          # Python scrapers for each source
├── backend/           # FastAPI backend
│   ├── app/
│   │   ├── api/v1/    # API endpoints
│   │   ├── core/      # Configuration
│   │   ├── db/        # Database session
│   │   ├── models/    # SQLAlchemy models
│   │   ├── schemas/   # Pydantic schemas
│   │   ├── services/  # Business logic
│   │   └── scrapers/  # Scraper framework
│   ├── migrations/    # Alembic migrations
│   ├── tests/         # Backend tests
│   ├── Dockerfile
│   ├── requirements.txt
│   └── requirements-dev.txt
├── web/               # Next.js web app (to be created)
├── mobile/            # Expo React Native app (to be created)
├── shared/            # Shared TypeScript types (to be created)
├── docs/              # Documentation
├── docker-compose.yml
├── Makefile
├── .env.example
└── README.md
```

## Quick Start

### Prerequisites

- Docker Desktop
- Python 3.12+ (for local development)
- Node.js 20+ (for web/mobile apps)

### 1. Clone and Configure

```bash
# Clone the repository
git clone <repository-url>
cd auctionmitra

# Copy environment file and edit with your values
cp .env.example .env
```

### 2. Start Development Environment

```bash
# Start all services (PostgreSQL + Backend)
make dev

# Or start in background
make dev-detached
```

### 3. Verify Health Endpoints

```bash
# Basic health check
curl http://localhost:8000/api/v1/health

# Database connectivity
curl http://localhost:8000/api/v1/health/db

# Readiness check
curl http://localhost:8000/api/v1/health/ready
```

### 4. Run Tests

```bash
# Run all tests
make test

# Run backend tests only
make test-backend

# Run linter
make lint

# Run type checks
make typecheck
```

### 5. Database Migrations

```bash
# Run migrations
make migrate

# Create new migration
make migrate-create name=add_new_field

# Seed database (when implemented)
make seed
```

## Available Make Commands

```bash
make help              # Show all available commands
make dev               # Start all services (foreground)
make dev-detached      # Start all services (background)
make stop              # Stop all services
make logs              # View logs from all services
make test              # Run all tests
make lint              # Run linters (ruff, eslint)
make typecheck         # Run type checks (mypy, tsc)
make migrate           # Run database migrations
make migrate-create    # Create new migration
make seed              # Seed database with initial data
make clean             # Remove containers, volumes, and build artifacts
make ci                # Run full CI pipeline
```

## Environment Variables

See `.env.example` for all required environment variables:

- **Database:** `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `DATABASE_URL`
- **Supabase Auth:** `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`
- **JWT:** `SECRET_KEY`, `ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES`
- **Scrapers:** `SCRAPER_USER_AGENT`, `SCRAPER_RATE_LIMIT_SECONDS`, `SCRAPER_TIMEOUT_SECONDS`
- **Maps:** `LEAFLET_TILE_URL`
- **Push (Firebase):** `FIREBASE_PROJECT_ID`, `FIREBASE_PRIVATE_KEY`, `FIREBASE_CLIENT_EMAIL`
- **Telegram:** `TELEGRAM_BOT_TOKEN`
- **Email (Brevo):** `BREVO_API_KEY`, `BREVO_SENDER_EMAIL`
- **Sentry:** `SENTRY_DSN`
- **CORS:** `FRONTEND_URL`, `MOBILE_APP_URL`
- **Admin:** `ADMIN_EMAILS`

## Development

### Backend Development

```bash
# Enter backend container
make backend-shell

# View backend logs
make backend-logs

# Run backend tests
make test-backend

# Run linter
make lint-backend

# Run type checker
make typecheck-backend
```

### Database Access

```bash
# Connect to PostgreSQL
docker-compose exec postgres psql -U auctionmitra -d auctionmitra
```

## API Documentation

Once the backend is running, visit:
- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc

## Deployment

### Free Tier Deployment (as per spec)

- **Backend + Scrapers + Workers:** Docker Compose on Oracle Cloud Always Free VM
- **Database:** Supabase free plan (500 MB); nightly `pg_dump` backup to free object storage
- **Web:** Cloudflare Pages; domain optional (free subdomain at first)
- **Mobile:** Expo EAS build for internal testing; Play Store once $25 developer account is affordable

### CI/CD Pipeline

GitHub Actions workflow (`.github/workflows/ci.yml`):
- On every PR: lint (ruff, eslint), type checks (mypy, tsc), all tests
- On merge to main: build Docker images, run migrations, deploy backend, deploy web
- Android: Expo EAS build for internal testing

## Phase 1 Status: ✅ Complete

- [x] Monorepo structure created
- [x] Docker Compose with PostgreSQL 16 + PostGIS
- [x] Backend FastAPI with `/health`, `/health/db`, `/health/ready` endpoints
- [x] Database models (sources, banks, branches, listings, users, alerts)
- [x] Alembic migrations working
- [x] Environment configuration with `.env.example`
- [x] Makefile with dev, test, lint, migrate commands
- [x] GitHub Actions CI workflow
- [x] Health checks passing

## Next Steps (Phase 2+)

- Phase 2: Database seed data (states/districts, banks, fake listings)
- Phase 3: Scraper framework + BAANKNET for one state
- Phase 4: More sources + PDF/OCR pipeline
- Phase 5: Backend API endpoints
- Phase 6: Web app (Next.js + Tailwind + PWA)
- Phase 7: Android app (Expo + React Native)
- Phase 8: Alerts engine
- Phase 9: Admin panel, legal, production deploy

## License

MIT License - Feel free to use for learning and development.
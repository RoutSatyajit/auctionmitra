# AuctionMitra – Product and Technical Spec

All-India platform that collects bank and NBFC auction listings (seized/mortgaged properties and repossessed vehicles) from public sources and shows them in one simple, searchable web app and Android app.

## Product overview

**Users:** home buyers, investors, used-car dealers, small businesses looking for cheap assets.

**Core value:** one search across all bank auctions in India, alerts for new matches and price drops, and clear guidance on how to bid on the official bank portal.

**We never** run auctions, take bids or handle payments. Every listing links to the official notice and the bank's official contact.

**Scope**

- Coverage: all of India, rolled out state by state (start with Maharashtra, Uttar Pradesh, Tamil Nadu, Gujarat, Karnataka).
- Asset types: residential, commercial, land/plots, industrial, cars, two-wheelers, commercial vehicles, machinery.
- Platforms: responsive web app (installable PWA, SEO-friendly listing pages) and Android app.
- Languages: English and Hindi at launch; design for more Indian languages.

**Hard constraints**

- Zero budget: use only free tiers and open-source tools listed in this spec.
- Must run on low-end Android phones and slow 3G/4G networks.
- Never store, show or index a borrower's name or personal details.
- Scrape politely: respect robots.txt and site terms, rate-limit, cache, identify our bot.
- Keep everything portable: Docker, standard PostgreSQL, no vendor lock-in.

## Architecture and tech stack

One monorepo, Python for data and backend, TypeScript for both apps, all on free tiers.

| Layer | Choice | Free option |
| --- | --- | --- |
| Repo | Monorepo: `/scrapers`, `/backend`, `/web`, `/mobile`, `/shared`, `/docs` | GitHub |
| Scrapers | Python 3.12, Playwright, httpx, BeautifulSoup, pdfplumber, Tesseract OCR | Open source |
| Job scheduling | APScheduler on the server, or GitHub Actions cron | Free |
| Database | PostgreSQL 16 with PostGIS (location) and pg_trgm (fuzzy search) | Supabase free plan (500 MB) |
| Backend API | FastAPI, SQLAlchemy 2, Alembic migrations, Pydantic | Oracle Cloud Always Free VM (Docker) |
| Job queue | Postgres table queue (`SELECT ... FOR UPDATE SKIP LOCKED`), no Redis | Free |
| Web app | Next.js (App Router) + Tailwind, PWA, server-rendered listing pages for SEO | Cloudflare Pages or Vercel hobby |
| Android app | React Native with Expo, sharing types and API client with web via `/shared` | Expo free build tier |
| Auth | Supabase Auth: Google sign-in and email magic link (no paid SMS OTP) | Free |
| Maps | Leaflet + OpenStreetMap tiles; PIN code to lat/long from the public India PIN code dataset | Free |
| Push | Firebase Cloud Messaging (Android + web push) | Free |
| Alerts | Telegram bot (free), email digest via Brevo free plan; WhatsApp only later as paid feature | Free |
| Monitoring | Sentry free plan, UptimeRobot free, structured JSON logs | Free |

Data flow: sources → scrapers → raw store → parser → clean and dedupe → `listings` table → API → web and Android apps → alerts engine → users.

Rules:

- Every service runs in Docker with one `docker-compose.yml` for local development.
- All config comes from environment variables; commit a `.env.example`, never real secrets.
- Shared TypeScript types are generated from the FastAPI OpenAPI schema, so web and Android never drift from the backend.

## Data ingestion

Each source gets its own scraper module behind one common interface, so a broken source never stops the others.

**Sources (priority order)**

1. BAANKNET (public sector bank auctions: properties, vehicles, machinery)
2. Private bank and NBFC auction pages (one module per bank)
3. Vehicle auction portals that publish bank and NBFC repossessed vehicles
4. Auction notices published as PDFs (bank websites, newspaper e-paper notices)

**Scraper contract** (every module implements it)

- `discover()` returns new or changed listing URLs since the last run.
- `fetch(url)` downloads the page or PDF and saves the raw copy with a hash and timestamp.
- `parse(raw)` returns a `ListingDraft` with: source, source_listing_id, bank, branch, asset_type, title, description, address, city, district, state, pincode, reserve_price, emd_amount, bid_increment, inspection_date, emd_last_date, auction_start, auction_end, authorised_officer_name, officer_phone, officer_email, notice_url, image_urls, raw_text.
- `health()` reports listings found, parse failures and run time.

**Politeness and reliability**

- Check robots.txt and site terms before adding any source; keep a `sources` table with allowed status and notes.
- At most 1 request per 2 seconds per host, random jitter, retries with exponential backoff, custom User-Agent with a contact email.
- Cache raw pages; re-fetch only when the listing page changed.
- Do not solve or bypass CAPTCHAs or logins. If a source needs them, mark it blocked and skip it.

**PDF and OCR parsing**

- Use pdfplumber for text PDFs; fall back to Tesseract (English + Hindi) for scanned PDFs.
- Extract fields with regex rules first (amounts in ₹ and lakh/crore, dates in Indian formats, phone numbers, PIN codes).
- Mark low-confidence fields for admin review instead of guessing.

**Cleaning and dedupe**

- Normalise amounts to rupees (integer), dates to ISO in Asia/Kolkata, state and district names to a master list.
- Remove borrower names and personal details from `raw_text` and every field before saving.
- Dedupe the same asset across sources using bank + branch + reserve price + auction date + fuzzy address match (pg_trgm similarity > 0.8); keep one canonical listing and link the duplicates.
- Geo-tag from PIN code first, then district centre as fallback.
- Track every change (price, date, status) in `listing_events`. These drive alerts.

**Status lifecycle:** upcoming → live → closed, plus cancelled and relisted (a relisted asset links to its earlier listing so users see the price history).

## Database schema

PostgreSQL tables; every table has `id` (UUID), `created_at` and `updated_at`.

| Table | Key fields | Purpose |
| --- | --- | --- |
| `sources` | name, base_url, type, allowed_status, robots_notes, last_run_at, health | Registry of scraped sources |
| `raw_documents` | source_id, url, content_hash, storage_path, fetched_at | Raw page or PDF snapshots for re-parsing |
| `banks` | name, short_name, type (PSB, private, NBFC, co-op), website | Bank master list |
| `branches` | bank_id, name, ifsc, address, city, district, state, pincode | Branch directory (from public IFSC data) |
| `listings` | bank_id, branch_id, asset_type, title, description, address, city, district, state, pincode, geo (PostGIS point), reserve_price, emd_amount, bid_increment, inspection_date, emd_last_date, auction_start, auction_end, status, notice_url, platform_url, canonical_id, quality_score | One auction listing (canonical) |
| `listing_sources` | listing_id, source_id, source_listing_id, url | Links one listing to every source it appears on |
| `listing_contacts` | listing_id, officer_name, phone, email, role | Official contacts printed on the notice only |
| `vehicle_details` | listing_id, make, model, variant, year, fuel, km_driven, registration_state, yard_address | Extra fields for vehicles |
| `property_details` | listing_id, property_type, area_sqft, possession_type (physical/symbolic), floor, title_notes | Extra fields for property |
| `listing_images` | listing_id, url, order | Images from the official source |
| `listing_events` | listing_id, event_type (new, price_changed, date_changed, cancelled, relisted, closed), old_value, new_value, at | Change history; drives alerts |
| `users` | auth_id, name, email, language, city, plan (free/premium) | App users (minimum data) |
| `saved_searches` | user_id, name, filters (JSON), radius_km, frequency (instant/daily), channels, active | User alerts |
| `watchlist` | user_id, listing_id | Saved auctions for deadline reminders |
| `notification_queue` | user_id, listing_id, type, channel, payload, status, scheduled_for, sent_at, dedupe_key | Outgoing alerts |
| `device_tokens` | user_id, platform, fcm_token | Push targets |
| `reports` | listing_id, user_id, reason (wrong number, sold, wrong details), note, status | User-flagged problems |
| `admin_review` | listing_id, field, reason, status | Low-confidence data for manual review |

Indexes: GiST on `listings.geo`; B-tree on (state, district, asset_type, status, auction_start); trigram on title and address; unique on `notification_queue.dedupe_key`.

Never add columns for borrower name, borrower address or loan account number.

## Backend API

REST API under `/api/v1`, JSON, documented automatically by FastAPI's OpenAPI page.

| Method and path | What it does | Auth |
| --- | --- | --- |
| `GET /listings` | Search with filters: q, state, district, city, pincode, lat/lng + radius_km, asset_type, make, model, min/max price, status, auction date range, bank; sort by date, price, distance; cursor pagination | Public |
| `GET /listings/{id}` | Full detail: fields, images, contacts, price history, related listings, official links | Public |
| `GET /listings/{id}/cost-estimate` | Reserve + EMD + stamp duty and registration estimate (by state) + transfer fees | Public |
| `GET /filters/meta` | States, districts, asset types, banks, vehicle makes with counts | Public |
| `GET /stats` | Totals by state and type for the home page | Public |
| `POST /auth/session` | Exchange Supabase token for app session | Public |
| `GET/PUT /me` | Profile, language, home city | User |
| `GET/POST/PUT/DELETE /me/alerts` | Manage saved searches | User |
| `GET/POST/DELETE /me/watchlist` | Save or remove auctions | User |
| `POST /me/devices` | Register FCM token | User |
| `POST /me/telegram/link` | Link Telegram chat for alerts | User |
| `POST /listings/{id}/report` | Report wrong number, sold, wrong details | User |
| `GET/PUT /admin/...` | Sources health, review queue, reports, listing edits | Admin |

Rules:

- Rate limit public endpoints (e.g. 60 requests per minute per IP) and cache search results for 5 minutes.
- Response times: search under 500 ms at p95 on free hardware.
- Return amounts as integers in rupees plus a formatted string in Indian style (₹12,50,000).
- Errors follow one format: `{"error": {"code", "message"}}`.

## Web and Android apps

Both apps share the same screens, API client and wording; the web app is also the public, search-engine-friendly face of the product.

**Screens**

1. **Onboarding**: pick language, allow location (optional), pick interests (property, cars, bikes, commercial).
2. **Home**: search bar, quick filters (near me, flats, cars, under ₹10 lakh), "auctions this week", new listings near you, counts by state.
3. **Search results**: list and map toggle, filters (location + radius, asset type, price, bank, auction date, status, vehicle make/model/year), sort, "Save as alert" button.
4. **Listing detail**: photos, reserve price, EMD, key dates with countdown, address and map, bank and branch, authorised officer contact (tap to call, email), official notice and bidding portal links, price history if relisted, cost estimate, risk checklist, "Report a problem", share to WhatsApp.
5. **How to bid guide**: step-by-step (register on the portal, KYC, pay EMD, inspect, bid, pay balance, get sale certificate), in simple language.
6. **Alerts**: list of saved searches, create/edit, frequency and channels, link Telegram.
7. **Watchlist**: saved auctions with upcoming deadlines.
8. **Profile and settings**: language, notifications, plan, delete account, privacy policy, terms.

**Web app (Next.js)**

- Server-render listing and city pages (e.g. `/auctions/maharashtra/pune/flats`) with proper titles, meta descriptions, sitemap and structured data, so people find them on Google.
- Installable PWA with offline shell and cached last search.

**Android app (Expo)**

- Target Android 8+; APK small; test on a 2 GB RAM phone.
- Push notifications via FCM, deep links from alerts straight to the listing.
- Ship first as an internal test build; publish to Play Store once the $25 developer account is affordable.

**UX rules**

- Every listing shows "Source: <bank/portal>, last updated <date>" and a clear disclaimer that the bank runs the auction.
- Indian number format, ₹ symbol, dates as 12 Jan 2027, times in IST.
- Large tap targets, readable on small screens, works in Hindi without layout breaks.
- Accessible: labels on icons, good contrast, screen-reader friendly.

## Alerts and notifications

Alerts are saved searches plus deadline reminders, sent after every data refresh without spamming users.

**Alert types**

- New match for a saved search.
- Price drop or relisting at a lower reserve.
- Watchlist reminders: inspection date, EMD last date (2 days before and on the day), auction day (morning and 1 hour before).
- Changes: cancelled, postponed, date changed.

**Engine**

1. After each scrape, read new rows in `listing_events`.
2. Match events against active `saved_searches` (use state/district and PostGIS radius filters first, then the rest).
3. Insert matches into `notification_queue` with `dedupe_key = user + listing + type` so the same listing is never sent twice, even from two sources.
4. A sender worker groups pending items per user ("5 new cars match your search") and sends through the chosen channel.
5. Log delivered, opened and clicked status for each message.

**Channels:** push (default), Telegram bot, daily email digest; WhatsApp only later for premium users.

**Rules:** quiet hours 9 PM to 8 AM IST (except same-day auction reminders), daily cap per user, one-tap pause or delete, message in the user's language.

**Plans:** free = 2 saved alerts, daily digest; premium = unlimited alerts, instant delivery, price-drop alerts, WhatsApp.

## Admin, legal and privacy

A small admin panel keeps data quality high, and a few fixed rules keep the platform legally safe.

**Admin panel** (inside the web app, admin role only)

- Source health dashboard: last run, listings found, failures, alerts when a source returns zero results.
- Review queue for low-confidence parsed fields and user reports.
- Edit or hide a listing; every edit is logged with who and when.

**Legal and privacy rules**

- Show only what the official notice publishes; always link to the original notice.
- Never store or show borrower names, borrower addresses or loan account numbers.
- Clear disclaimer on every listing and in the terms: the bank conducts the auction; we only aggregate public information; users must verify everything with the bank.
- Follow each source's terms of use and robots.txt; stop scraping any source that asks.
- Comply with India's Digital Personal Data Protection Act, 2023: collect minimum user data, get clear consent, publish a privacy policy, let users download and delete their data.
- Take-down process: a contact email and a form for banks or anyone to request corrections or removal, handled within 72 hours.
- Have a lawyer review the terms, privacy policy and scraping approach before the public launch.

## Testing, CI/CD and deployment

Testing gets first-class treatment because scrapers break silently and wrong auction data costs users real money.

**Testing**

- Scrapers: unit tests on saved HTML/PDF fixtures for every source (golden files); a nightly "canary" run that fails when a source's page structure changes.
- Parser: table-driven tests for amounts (lakh, crore, commas), Indian date formats, phone numbers, PIN codes.
- Dedupe and alerts: tests for cross-source duplicates, quiet hours, IST timezone, EMD-deadline reminders, daily caps.
- Backend: pytest + httpx for every endpoint, including auth, rate limits and error format.
- Web: Playwright end-to-end tests for search, filters, listing detail, save alert.
- Android: Maestro or Detox flows for the same journeys; test on a low-end device.
- Data quality checks after every run: missing reserve price, auction date in the past, PIN code not matching state.

**CI/CD (GitHub Actions)**

- On every pull request: lint (ruff, eslint), type checks (mypy, tsc), all tests.
- On merge to main: build Docker images, run migrations, deploy backend to the server, deploy web to Cloudflare Pages.
- Android: Expo EAS build for internal testing.

**Deployment (free tiers)**

- Backend + scrapers + workers: Docker Compose on an Oracle Cloud Always Free VM (stay within its current free limits).
- Database: Supabase free plan; nightly `pg_dump` backup to free object storage.
- Web: Cloudflare Pages; domain optional (free subdomain at first).
- Keep everything portable so moving hosts takes under a day.

## Build phases

Work one phase at a time; move on only when its done criteria pass.

| Phase | Scope | Done when |
| --- | --- | --- |
| 1. Project setup | Monorepo, docker-compose (Postgres 16 + PostGIS, backend), .env.example, Makefile (dev, test, lint, migrate), CI, README | `make dev` starts Postgres and a FastAPI /health endpoint; CI passes |
| 2. Database | All tables and indexes above, Alembic migrations, seed data (states/districts, banks, 20 fake listings) | Migrations run from zero, seed loads, tests pass |
| 3. Scraper framework + first source | Scraper contract, rate limiting, robots.txt check, raw storage, parsers, PII removal, cleaning, geo-tagging, dedupe, listing_events; BAANKNET for one state | One command scrapes one state with clean listings and no borrower names; fixture tests pass |
| 4. More sources + PDF/OCR | pdfplumber + Tesseract pipeline, one private bank and one vehicle portal, health report, nightly canary, admin_review | Three sources run on schedule, duplicates merged, health report works |
| 5. Backend API | All endpoints, Supabase Auth, rate limiting, caching, cost estimate, error format, generated TS client in /shared | Endpoint tests pass; search under 500 ms on seed data |
| 6. Web app | All screens, English + Hindi, PWA, SEO city pages, sitemap, Leaflet maps, Playwright tests | Lighthouse 90+ (performance, accessibility) on mobile; tests pass |
| 7. Android app | Expo app with same screens, FCM push, deep links, offline cache, Maestro flows | APK runs on a 2 GB RAM phone; push opens the right listing |
| 8. Alerts | Matching, queue with dedupe, grouping, quiet hours, caps, watchlist reminders, push + Telegram + email, free vs premium | Tests cover matching, dedupe, quiet hours, EMD reminders; grouped alerts delivered |
| 9. Admin, legal, launch | Admin panel, reports, take-down form, privacy/terms drafts, data download/delete, Sentry, uptime, backups, production deploy | Live on the free stack for the first 5 states with monitoring and backups |

After launch: add states one by one, then new sources, then premium payments (UPI through a payment gateway) once there are active users.

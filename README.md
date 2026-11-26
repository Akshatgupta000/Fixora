# Fixora

### From Problems to Progress.

Fixora is an AI-powered civic intelligence and problem-solving platform that helps citizens report public issues, enables authorities to analyze and resolve them, and connects verified problems with community solutions.

## Features

- Citizen complaint and feedback submission
- Complaint status tracking and government updates
- Community voting and comments
- Map-based complaint visualization
- Department assignment and priority classification
- AI-assisted sentiment, categorization, and urgency analysis
- Spam and toxicity detection where supported by configured AI services
- Duplicate complaint detection
- Analytics dashboards and recent activity
- AI chat for authorized users
- Authentication, role-based access, and Sanctum API tokens

## Technology Stack

- Laravel 12
- PHP 8.2+
- React 19
- Inertia.js 2
- TypeScript
- Tailwind CSS 4
- Vite 6
- SQLite for local development
- PestPHP
- OpenAI PHP integration

## Architecture

Fixora uses a Laravel monolith with Inertia.js for server-driven routing and React for the SPA interface. Laravel controllers and actions handle application workflows, Eloquent models manage the database, and API routes provide JSON endpoints for application services.

## Local Installation

### Prerequisites

- PHP 8.2 or newer
- Composer
- Node.js and npm
- SQLite PHP extension

### Setup

```bash
composer install
npm ci
cp .env.example .env
touch database/database.sqlite
php artisan key:generate
php artisan migrate --seed
composer run dev
```

The application is available at `http://127.0.0.1:8000`, with Vite on `http://127.0.0.1:5173`.

## Environment Configuration

```dotenv
APP_NAME="Fixora"
DB_CONNECTION=sqlite
SESSION_DRIVER=database
QUEUE_CONNECTION=database
CACHE_STORE=database
```

Set `OPENAI_API_KEY` and the relevant AI environment variables to enable external AI capabilities.

## Authentication

Fixora uses Laravel authentication, role-based application guards, and Sanctum API tokens.

Seeded test account:

- Email: `test@example.com`
- Password: `password`

## API Routes

The JSON API is mounted under `/api`. Key groups include:

- `POST /api/auth/token`
- `POST /api/auth/logout`
- `/api/feedback`
- `/api/feedback/{feedback}/comments`
- `/api/feedback/{feedback}/votes`
- `/api/dashboard/feedback-stats`
- `/api/dashboard/recent-activity`

Route names and behavior are defined in [routes/api.php](./routes/api.php).

## Database

Core domains include users, feedback, categories, statuses, comments, votes, conversations, messages, AI analyses and metrics, and Laravel Pulse telemetry tables.

```bash
php artisan migrate
php artisan migrate --seed
```

Use `php artisan migrate:fresh --seed` only in disposable environments because it removes existing database data.

## Testing

```bash
composer test
npm run types
npm run build
```

The project uses PestPHP for backend tests.

## Deployment

Deploy Fixora as a standard Laravel application by configuring a production environment and database, running migrations, building assets, and configuring queues and the scheduler when needed. No hosting credentials or deployment configuration are included in this repository.

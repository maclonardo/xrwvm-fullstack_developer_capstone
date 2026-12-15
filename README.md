# fullstack_developer_capstone

**Project name:** fullstack_developer_capstone

Dealerships (Cars Dealership) is a national car retailer's web application.

A full-stack web app where visitors browse dealership branches across the U.S., read customer reviews, and, once registered and logged in, post their own review. Each review is classified as positive, neutral or negative by a sentiment analysis microservice.

## Architecture

| Service | Technology | Role |
|---|---|---|
| Web app and API gateway | Django (SQLite) | Users, sessions, admin site, car makes and models, serves the React build |
| Frontend | React | Home, About, Contact, Login, Register, Dealers, Dealer details, Post Review |
| Dealers and reviews API | Node.js, Express, MongoDB | Dealership and review data (`server/database`) |
| Sentiment analyzer | Flask, NLTK VADER | `GET /analyze/<text>` returns the sentiment (`server/djangoapp/microservices`) |

## Run locally

```bash
# 1. Dealers and reviews API (Express + MongoDB) on :3030
cd server/database && docker build -t nodeapp . && docker compose up -d

# 2. Sentiment analyzer on :5050
cd server/djangoapp/microservices && pip install -r requirements.txt
flask --app app run --port 5050

# 3. React build, then Django on :8000
cd server/frontend && npm install && npm run build
cd .. && pip install -r requirements.txt
python manage.py makemigrations && python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Set `backend_url` and `sentiment_analyzer_url` in `server/djangoapp/.env`.

## Main endpoints (Django)

| Endpoint | Purpose |
|---|---|
| `POST /djangoapp/login`, `GET /djangoapp/logout`, `POST /djangoapp/register` | Authentication |
| `GET /djangoapp/get_dealers`, `GET /djangoapp/get_dealers/<state>` | All dealers, or by state |
| `GET /djangoapp/dealer/<id>` | One dealer |
| `GET /djangoapp/reviews/dealer/<id>` | Reviews for a dealer, with sentiment |
| `POST /djangoapp/add_review` | Post a review (logged-in users only) |
| `GET /djangoapp/get_cars` | All car makes and models |

## CI

A GitHub Actions workflow (`.github/workflows/main.yml`) lints the Python and JavaScript code on every push and pull request.

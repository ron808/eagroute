# EagRoute - Route Optimization Delivery Bot System

A full-stack application for managing autonomous food delivery bots.

## 🚀 Quick Start

### Prerequisites

- Docker & Docker Compose installed
- Git

### Run the Application

```bash
# Clone or navigate to the project
cd eagroute

# Start all services (database + backend)
docker-compose up --build

# The API will be available at:
# - API: http://localhost:8000
# - API Docs: http://localhost:8000/docs
```

### Stop the Application

```bash
# Stop all services
docker-compose down

# Stop and remove all data (reset database)
docker-compose down -v
```

## 📁 Project Structure

```
eagroute/
├── docker-compose.yml      # Container orchestration
├── README.md               # This file
│
├── backend/                # FastAPI Python backend
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app/
│       ├── main.py         # Application entry point
│       ├── config.py       # Settings & environment
│       ├── database.py     # Database connection
│       ├── models/         # SQLAlchemy models
│       ├── schemas/        # Pydantic schemas
│       ├── routers/        # API endpoints
│       └── services/       # Business logic
│
├── frontend/               # Next.js React frontend
│   └── (coming soon)
│
└── data/                   # CSV data files
    ├── sample_data.csv     # Grid nodes
    └── BlockedPaths.csv    # Blocked edges
```

## 🗺️ System Overview

### The Grid
- 9x9 matrix with 79 traversable nodes
- 4 restaurants: Ramen, Curry, Pizza, Sushi
- 14 delivery points (houses)
- 19 blocked edges (impassable paths)

### The Bots
- 5 autonomous delivery robots
- Each can carry up to 3 orders
- States: IDLE, MOVING, PICKING_UP, DELIVERING

### Order Lifecycle
1. **PENDING** - Order created, waiting for assignment
2. **ASSIGNED** - Bot assigned, heading to restaurant
3. **PICKED_UP** - Bot has food, heading to delivery
4. **DELIVERED** - Order completed

## 🛠️ Tech Stack

### Backend
- **FastAPI** - Modern Python web framework
- **SQLAlchemy** - Database ORM
- **PostgreSQL** - Relational database
- **Alembic** - Database migrations
- **Pydantic** - Data validation

### Frontend (Coming Soon)
- **Next.js** - React framework
- **Tailwind CSS** - Styling
- **React Query** - Data fetching

## 📚 API Documentation

Once the server is running, visit:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## 🧪 Development

### View Logs
```bash
# All services
docker-compose logs -f

# Backend only
docker-compose logs -f backend

# Database only
docker-compose logs -f db
```

### Access Database
```bash
# Connect to PostgreSQL
docker-compose exec db psql -U eagroute -d eagroute
```

### Run Backend Locally (without Docker)
```bash
cd backend
python -m venv venv
source venv/bin/activate  # or `venv\Scripts\activate` on Windows
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## 📝 License

This project was created as a coding challenge for EAGLYS.

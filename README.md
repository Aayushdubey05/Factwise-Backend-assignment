# Factwise Team Project Planner

A Django-based REST API for managing users, teams, project boards, and tasks.

## Overview

This project implements a team project planner tool with APIs for:
- **User Management**: Create, list, describe, update users; get user's teams
- **Team Management**: Create, list, describe, update teams; add/remove/list team members
- **Project Board & Task Management**: Create/close boards, add/update tasks, list boards, export board

## Tech Stack

- **Framework**: Django 6.1 (plain Django views, no DRF)
- **Database**: SQLite (file-based at `db/db.sqlite3`)
- **Persistence**: Django ORM with UUID primary keys

## Design Decisions

### 1. **Architecture**
- **Layered approach**: Base abstract classes (`user_base.py`, `team_base.py`, `project_board_base.py`) define the interface
- **Concrete implementations** in `api/implementations/` extend base classes and use Django ORM
- **REST API views** in `api/views.py` wrap service calls, handle JSON I/O, and map exceptions to HTTP status codes
- **URL routing** follows REST conventions

### 2. **Data Model**
- **User**: `id` (UUID), `name` (unique, max 64), `display_name` (max 64/128), `creation_time`
- **Team**: `id` (UUID), `name` (unique, max 64), `description` (max 128), `admin` (FK→User), `members` (M2M via TeamMember, max 50), `creation_time`
- **Board**: `id` (UUID), `team` (FK), `name` (unique per team, max 64), `description` (max 128), `status` (OPEN/CLOSED), `creation_time`, `end_time`
- **Task**: `id` (UUID), `board` (FK), `title` (unique per board, max 64), `description` (max 128), `user` (FK→assignee), `status` (OPEN/IN_PROGRESS/COMPLETE), `creation_time`

### 3. **Constraints Enforced**
- Unique names (users, teams, boards per team, tasks per board)
- Character length limits per spec
- Max 50 users per team
- Admin auto-added as team member; cannot be removed until replaced
- Tasks only on OPEN boards
- Boards only closable when all tasks COMPLETE
- Task assignee must be team member

### 4. **Error Handling**
Custom exceptions mapped to HTTP codes:
- `ValidationError` → 400
- `NotFoundError` → 404
- `DuplicateError` → 409
- `InvalidStateError` → 409

### 5. **Export Feature**
`export_board` generates a formatted text file in `out/` with board summary, progress bar, and tasks grouped by status (TO DO / IN PROGRESS / DONE).

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/users/` | List all users |
| POST | `/api/users/` | Create user |
| GET | `/api/users/<id>/` | Describe user |
| PATCH | `/api/users/<id>/` | Update user (display_name only) |
| GET | `/api/users/<id>/teams/` | Get user's teams |
| GET | `/api/teams/` | List all teams |
| POST | `/api/teams/` | Create team |
| GET | `/api/teams/<id>/` | Describe team |
| PATCH | `/api/teams/<id>/` | Update team |
| GET | `/api/teams/<id>/members/` | List team members |
| POST | `/api/teams/<id>/members/` | Add users to team |
| DELETE | `/api/teams/<id>/members/` | Remove users from team |
| GET | `/api/teams/<id>/boards/` | List open boards for team |
| POST | `/api/teams/<id>/boards/` | Create board for team |
| POST | `/api/boards/` | Create board (team_id in body) |
| POST | `/api/boards/<id>/close/` | Close board |
| POST | `/api/boards/<id>/tasks/` | Add task to board |
| PATCH | `/api/tasks/<id>/` | Update task status |
| POST | `/api/boards/<id>/export/` | Export board to text file |

## Running Locally

```bash
# Create virtual environment
python -m venv virtual
.\virtual\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run migrations
python manage.py migrate

# Start server
python manage.py runserver
```

## Example Usage

```bash
# Create user
curl -X POST http://localhost:8000/api/users/ \
  -H "Content-Type: application/json" \
  -d '{"name": "john", "display_name": "John Doe"}'

# Create team
curl -X POST http://localhost:8000/api/teams/ \
  -H "Content-Type: application/json" \
  -d '{"name": "backend", "description": "Backend team", "admin": "<user-id>"}'

# Create board
curl -X POST http://localhost:8000/api/teams/<team-id>/boards/ \
  -H "Content-Type: application/json" \
  -d '{"name": "sprint-1", "description": "First sprint", "creation_time": "2026-01-15T10:00:00"}'

# Add task
curl -X POST http://localhost:8000/api/boards/<board-id>/tasks/ \
  -H "Content-Type: application/json" \
  -d '{"title": "API design", "description": "Design REST endpoints", "user_id": "<user-id>", "creation_time": "2026-01-15T10:00:00"}'

# Update task status
curl -X PATCH http://localhost:8000/api/tasks/<task-id>/ \
  -H "Content-Type: application/json" \
  -d '{"id": "<task-id>", "status": "IN_PROGRESS"}'

# Export board
curl -X POST http://localhost:8000/api/boards/<board-id>/export/ \
  -H "Content-Type: application/json" \
  -d '{"id": "<board-id>"}'
```

## Project Structure

```
factwise-python/
├── db/                     # SQLite database (excluded from zip)
├── out/                    # Export output directory (auto-created)
├── factwise/               # Django project
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── api/                    # Main app
│   ├── models.py           # User, Team, Board, Task, TeamMember
│   ├── views.py            # REST API views
│   ├── urls.py             # API URL routing
│   ├── constants.py        # Limits, enums, formats
│   ├── validators.py       # Input validation
│   ├── utils.py            # Helpers (get_or_raise, etc.)
│   ├── exceptions.py       # Custom exceptions
│   ├── exporter.py         # Board text export
│   ├── implementations/    # Concrete base class implementations
│   │   ├── user_impl.py
│   │   ├── team_impl.py
│   │   └── board_impl.py
│   └── migrations/
├── user_base.py            # Abstract user interface
├── team_base.py            # Abstract team interface
├── project_board_base.py   # Abstract board interface
├── manage.py
├── requirements.txt
└── README.md
```
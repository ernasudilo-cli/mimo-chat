# MiMo Chat

Full-stack chat platform powered by Xiaomi MiMo v2.5 Pro reasoning model.

![Python](https://img.shields.io/badge/python-3.11+-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-green)
![License](https://img.shields.io/badge/license-MIT-green)

## Features

- Real-time streaming via WebSocket
- Reasoning trace visualization (see the model think)
- 8 reasoning modes (Step-by-Step, Socratic, Adversarial, ELI5, Academic, Creative, Concise)
- Multi-conversation management with SQLite persistence
- Custom system prompts per conversation
- Export conversations (Markdown / JSON)
- Usage statistics tracking
- Dark theme, responsive UI
- One-click deploy

## Architecture

```
┌─────────────┐     WebSocket      ┌──────────────┐     HTTP/Stream     ┌─────────────┐
│   Frontend   │ ←───────────────→ │   FastAPI     │ ←─────────────────→ │  MiMo API   │
│   (HTML/JS)  │     REST API      │   Backend     │    httpx async      │  (Xiaomi)   │
└─────────────┘                    └──────┬───────┘                     └─────────────┘
                                          │
                                    ┌─────▼─────┐
                                    │  SQLite    │
                                    │  Database  │
                                    └───────────┘
```

## Quick Start

### 1. Clone & Install

```bash
git clone https://github.com/ernasudilo-cli/mimo-chat.git
cd mimo-chat
pip install -r requirements.txt
```

### 2. Configure

```bash
cp .env.example .env
# Edit .env with your MiMo API credentials
```

### 3. Run

```bash
uvicorn backend.app:app --host 0.0.0.0 --port 8000 --reload
```

Open `http://localhost:8000`

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/conversations` | List all conversations |
| POST | `/api/conversations` | Create new conversation |
| GET | `/api/conversations/{id}` | Get conversation with messages |
| PATCH | `/api/conversations/{id}` | Update conversation settings |
| DELETE | `/api/conversations/{id}` | Delete conversation |
| GET | `/api/conversations/{id}/export` | Export as Markdown/JSON |
| GET | `/api/stats` | Usage statistics |
| GET | `/api/modes` | List reasoning modes |
| WS | `/ws/chat/{id}` | Real-time chat stream |

## Reasoning Modes

| Mode | Description |
|------|-------------|
| default | MiMo's natural reasoning style |
| step-by-step | Explicit sequential breakdown |
| socratic | Self-questioning approach |
| adversarial | Argues both sides before concluding |
| eli5 | Simple explanations with analogies |
| academic | Formal logical structure |
| creative | Lateral thinking and metaphors |
| concise | Direct, no filler |

## Project Structure

```
mimo-chat/
├── backend/
│   ├── __init__.py
│   ├── app.py          # FastAPI routes + WebSocket
│   ├── client.py       # MiMo API async client
│   └── database.py     # SQLAlchemy models
├── frontend/
│   ├── index.html      # Main HTML
│   ├── css/style.css   # Stylesheet
│   └── js/app.js       # Client-side JavaScript
├── tests/
│   └── test_backend.py # Unit tests
├── .env.example
├── requirements.txt
├── setup.py
├── LICENSE
└── README.md
```

## Tech Stack

- **Backend:** Python 3.11+, FastAPI, SQLAlchemy, httpx
- **Frontend:** Vanilla HTML/CSS/JS (no framework)
- **Database:** SQLite
- **Communication:** WebSocket + REST
- **Model:** Xiaomi MiMo v2.5 Pro

## License

MIT

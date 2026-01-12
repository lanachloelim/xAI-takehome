# Grok X Search

A Grok-powered intelligent search system for X (Twitter) posts that enables natural language discovery and retrieval with AI-enhanced query understanding and summarization.

Demo video: https://youtu.be/yE4BMmodays

![Grok X Search](https://img.shields.io/badge/Powered%20by-Grok%20AI-blue)
![Python](https://img.shields.io/badge/Python-3.11+-green)
![React](https://img.shields.io/badge/React-18-blue)
![Docker](https://img.shields.io/badge/Docker-Ready-blue)

## Features

### Core Capabilities

- **Grok AI Integration**: Leverages Grok API for intelligent query understanding, content analysis, and summarization
- **Real X Data Scraping**: Uses Desearch API to fetch real posts from X with full metadata, media, and links
- **Natural Language Search**: Understands user intent and expands queries automatically
- **Token-Based Retrieval**: Fast keyword/token search with boolean operators (AND, OR, NOT)
- **Smart Filtering**: Filter by sentiment, date range, engagement metrics
- **AI Summarization**: Generates contextual summaries of search results
- **Post Enrichment**: Automatic extraction of topics, sentiment, entities, and keywords
- **Media Display**: Shows images, videos, and external links from posts

### Technical Features

- **FastAPI Backend**: High-performance async Python API
- **React Frontend**: Modern, responsive UI with Tailwind CSS
- **SQLite Database**: Lightweight storage with full-text search indexing
- **Docker Support**: Easy deployment with docker-compose
- **Rate Limiting**: Respectful data collection practices

## Architecture

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   React UI      │────▶│   FastAPI       │────▶│   Grok API      │
│   (Port 3000)   │     │   (Port 8000)   │     │   (x.ai)        │
└─────────────────┘     └────────┬────────┘     └─────────────────┘
                                │                        │
                       ┌────────▼────────┐     ┌────────▼────────┐
                       │   SQLite DB     │     │  Desearch API   │
                       │   (Posts/Index) │     │  (Real X Data)  │
                       └─────────────────┘     └─────────────────┘
```

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Grok API key from [console.x.ai](https://console.x.ai)
  - Use promo code `grok_eng_7e2c1f9d` for $20 free credits

### Option 1: Docker (Recommended)

```bash
# Clone the repository
git clone <repository-url>
cd xAI-takehome

# Set up environment
cp .env.example .env
# Edit .env and add your XAI_API_KEY

# Build and run
docker-compose up --build

# Access the app
# Frontend: http://localhost:3000
# Backend API: http://localhost:8000/docs
```

### Option 2: Local Development

**Backend:**
```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set environment variables
export XAI_API_KEY=your_api_key_here

# Run the server
uvicorn app.main:app --reload --port 8000
```

**Frontend:**
```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm start
```

## API Reference

### Search Endpoints

#### POST `/api/v1/search`
Full search with Grok-powered query understanding.

```json
{
  "query": "AI technology innovations",
  "filters": {
    "sentiment": "positive",
    "date_range": "week",
    "min_likes": 1000
  },
  "sort_by": "relevance",
  "limit": 20
}
```

**Response:**
```json
{
  "posts": [...],
  "total": 42,
  "query_understanding": {
    "intent": "Find posts about AI technology innovations",
    "expanded_keywords": ["artificial intelligence", "tech", "innovation", "ML"],
    "confidence": 0.92
  },
  "summary": "The search results show strong interest in AI developments..."
}
```

#### GET `/api/v1/search/quick?q=query`
Quick search for autocomplete (no AI enhancement).

### Data Endpoints

#### POST `/api/v1/accounts/scrape?username=elonmusk`
Scrape posts from an X account.

#### POST `/api/v1/seed`
Seed database with sample posts from popular accounts.

#### GET `/api/v1/stats`
Get database statistics.

## Search Query Syntax

| Syntax | Example | Description |
|--------|---------|-------------|
| Keywords | `AI technology` | Match posts containing these terms |
| Exact phrase | `"machine learning"` | Match exact phrase |
| Exclude | `-crypto` | Exclude posts with term |
| OR operator | `Tesla OR SpaceX` | Match either term |
| Combined | `AI -crypto "deep learning"` | Complex queries |

## Example Queries

1. **Basic Search**: `artificial intelligence`
2. **Phrase Search**: `"climate change"`
3. **Exclusion**: `Tesla -stock -price`
4. **Boolean**: `AI OR machine learning`
5. **Complex**: `"renewable energy" -nuclear positive`

## Project Structure

```
xAI-takehome/
├── backend/
│   ├── app/
│   │   ├── main.py          # FastAPI application entry
│   │   ├── config.py        # Configuration settings
│   │   ├── models.py        # Database & Pydantic models
│   │   ├── database.py      # Database connection
│   │   ├── grok_client.py   # Grok API integration
│   │   ├── search.py        # Search service
│   │   ├── scraper.py       # X post scraper
│   │   └── routes.py        # API endpoints
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── App.js           # Main React component
│   │   ├── api.js           # API client
│   │   └── index.js         # Entry point
│   ├── public/
│   ├── package.json
│   ├── nginx.conf
│   └── Dockerfile
├── docker-compose.yml
├── .env.example
└── README.md
```

## Data Collection

### X (Twitter) API Integration

This project uses **Desearch API** (a third-party X scraper) for data collection instead of the official X API.

**Why Desearch API?**
- **Cost-effective**: Free tier available vs. X API Basic tier ($100/month minimum)
- **Immediate access**: No approval process or tier upgrades needed
- **Project feasibility**: Enables rapid prototyping and demonstration
- **Full metadata**: Provides complete post data including media, links, and engagement metrics

**Production Considerations:**
- **Best practice**: Use official X API v2 for production applications
- **Benefits of official API**: 
  - Direct access to X platform
  - Official support and SLA
  - Better rate limits at scale
  - Compliance with X Terms of Service
- **Migration path**: The scraper architecture (`scraper.py`) is designed to easily swap Desearch API with official X API by updating the client implementation

**Current Implementation:**
- Scrapes real posts from 15+ popular tech accounts
- ~300 posts seeded on startup
- Full metadata: author, timestamp, likes, retweets, replies, views
- Media URLs and external links preserved
- Rate limiting: 1 request/second

## Technical Specifications

### Backend
- **Framework**: FastAPI 0.109
- **Database**: SQLAlchemy 2.0 with SQLite
- **AI Integration**: OpenAI-compatible client for Grok API
- **Data Source**: Desearch API for X post scraping
- **Python**: 3.11+

### Frontend
- **Framework**: React 18
- **Styling**: Tailwind CSS (CDN)
- **Icons**: Lucide React
- **HTTP Client**: Axios

### Search Algorithm
1. **Query Understanding**: Grok analyzes natural language query
2. **Keyword Expansion**: AI suggests related terms
3. **Token Matching**: Boolean search on indexed tokens
4. **Filtering**: Apply sentiment, date, engagement filters
5. **Ranking**: Sort by relevance, date, or engagement
6. **Summarization**: Grok generates result summary

## Troubleshooting

### API Key Issues
```
Error: 401 Unauthorized
```
- Verify `XAI_API_KEY` is set correctly
- Check API key validity at console.x.ai

### Database Issues
```
Error: No such table: posts
```
- Database auto-initializes on startup
- Delete `backend/data/x_search.db` and restart

### Docker Issues
```bash
# Rebuild containers
docker-compose down
docker-compose up --build

# Check logs
docker-compose logs backend
docker-compose logs frontend
```

### No Search Results
- Click "Seed Data" button to populate sample posts
- Or use API: `POST /api/v1/seed`

## Rate Limits

- **Grok API**: Subject to x.ai rate limits
- **Scraper**: 1 request/second (configurable)
- **Search**: No internal rate limits

## Future Improvements

- [ ] Embedding-based semantic search (vector similarity)
- [ ] Real X API integration (requires API access)
- [ ] User authentication
- [ ] Search history and saved queries
- [ ] Export functionality
- [ ] Advanced analytics dashboard

## License

MIT License - See LICENSE file for details

## Acknowledgments

- Built with [Grok](https://x.ai) by xAI
- Powered by FastAPI and React

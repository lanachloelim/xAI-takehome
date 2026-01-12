from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
import logging

from .database import get_db
from .models import (
    Account, Post, AccountCreate, AccountResponse, 
    PostResponse, SearchQuery, SearchResult
)
from .search import search_service
from .scraper import scraper
from .grok_client import grok_client

logger = logging.getLogger(__name__)

router = APIRouter()


# Health check
@router.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}


# Account endpoints
@router.get("/accounts", response_model=List[AccountResponse])
async def list_accounts(
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db)
):
    """List all scraped accounts."""
    accounts = db.query(Account).offset(skip).limit(limit).all()
    return accounts


@router.get("/accounts/{username}", response_model=AccountResponse)
async def get_account(username: str, db: Session = Depends(get_db)):
    """Get account by username."""
    account = db.query(Account).filter(Account.username == username).first()
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    return account


@router.post("/accounts/scrape")
async def scrape_account(
    username: str,
    background_tasks: BackgroundTasks,
    max_posts: int = 20,
    db: Session = Depends(get_db)
):
    """Scrape posts from an X account."""
    # Check if account already exists
    existing = db.query(Account).filter(Account.username == username).first()
    
    # Scrape the account
    result = await scraper.scrape_account(username, max_posts)
    
    # Create or update account
    if existing:
        account = existing
        account.last_scraped = datetime.utcnow()
    else:
        account = Account(
            username=result["account"]["username"],
            display_name=result["account"]["display_name"],
            bio=result["account"]["bio"],
            followers_count=result["account"]["followers_count"],
            following_count=result["account"]["following_count"],
            verified=result["account"]["verified"],
            last_scraped=datetime.utcnow()
        )
        db.add(account)
        db.flush()
    
    # Add posts
    posts_added = 0
    for post_data in result["posts"]:
        # Check if post already exists
        existing_post = db.query(Post).filter(Post.post_id == post_data["post_id"]).first()
        if existing_post:
            continue
        
        # Enrich post with Grok metadata
        enriched = await scraper.enrich_post_with_grok(post_data, username)
        
        # Create search tokens
        search_tokens = search_service.create_search_tokens(
            enriched["content"],
            enriched.get("keywords", [])
        )
        
        post = Post(
            post_id=enriched["post_id"],
            account_id=account.id,
            content=enriched["content"],
            created_at=enriched["created_at"],
            likes=enriched["likes"],
            retweets=enriched["retweets"],
            replies=enriched["replies"],
            views=enriched["views"],
            post_type=enriched["post_type"],
            has_media=enriched["has_media"],
            has_links=enriched["has_links"],
            media_urls=enriched.get("media_urls", []),
            links=enriched.get("links", []),
            summary=enriched.get("summary"),
            topics=enriched.get("topics"),
            sentiment=enriched.get("sentiment"),
            entities=enriched.get("entities"),
            keywords=enriched.get("keywords"),
            search_tokens=search_tokens
        )
        db.add(post)
        posts_added += 1
    
    db.commit()
    
    return {
        "message": f"Successfully scraped @{username}",
        "posts_added": posts_added,
        "account_id": account.id
    }


@router.post("/accounts/scrape-batch")
async def scrape_batch(
    usernames: List[str],
    max_posts_per_account: int = 10,
    db: Session = Depends(get_db)
):
    """Scrape multiple accounts in batch."""
    results = []
    for username in usernames:
        try:
            result = await scrape_account(
                username=username,
                background_tasks=BackgroundTasks(),
                max_posts=max_posts_per_account,
                db=db
            )
            results.append({"username": username, "status": "success", **result})
        except Exception as e:
            results.append({"username": username, "status": "error", "error": str(e)})
    
    return {"results": results}


# Post endpoints
@router.get("/posts", response_model=List[PostResponse])
async def list_posts(
    skip: int = 0,
    limit: int = 20,
    sort_by: str = "date",
    db: Session = Depends(get_db)
):
    """List all posts with pagination."""
    query = db.query(Post)
    
    if sort_by == "date":
        query = query.order_by(Post.created_at.desc())
    elif sort_by == "engagement":
        query = query.order_by((Post.likes + Post.retweets).desc())
    
    posts = query.offset(skip).limit(limit).all()
    return posts


@router.get("/posts/{post_id}")
async def get_post(post_id: str, db: Session = Depends(get_db)):
    """Get a specific post by ID."""
    post = db.query(Post).filter(Post.post_id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    return post


# Search endpoints
@router.post("/search", response_model=SearchResult)
async def search(search_query: SearchQuery, db: Session = Depends(get_db)):
    """
    Search posts with Grok-powered query understanding.
    
    Supports:
    - Natural language queries
    - Boolean operators (AND, OR, NOT/-)
    - Quoted phrases for exact match
    - Filters: sentiment, date_range, has_media, author, min_likes
    - Sorting: relevance, date, engagement
    """
    return search_service.search(db, search_query)


@router.get("/search/quick")
async def quick_search(
    q: str = Query(..., min_length=1),
    limit: int = 10,
    db: Session = Depends(get_db)
):
    """Quick search for autocomplete suggestions."""
    posts = search_service.quick_search(db, q, limit)
    return [{"post_id": p.post_id, "content": p.content[:100], "author": p.account.username} for p in posts]


@router.post("/search/understand")
async def understand_query(query: str):
    """Get Grok's understanding of a search query."""
    understanding = grok_client.understand_query(query)
    return understanding


@router.post("/search/clarify")
async def clarify_query(query: str):
    """Check if query is ambiguous and get clarification."""
    clarification = grok_client.clarify_ambiguous_query(query)
    return clarification


# Stats endpoints
@router.get("/stats")
async def get_stats(db: Session = Depends(get_db)):
    """Get database statistics."""
    total_posts = db.query(Post).count()
    total_accounts = db.query(Account).count()
    
    return {
        "total_posts": total_posts,
        "total_accounts": total_accounts,
        "last_updated": datetime.utcnow().isoformat()
    }


# Seed data endpoint
@router.post("/seed")
async def seed_database(db: Session = Depends(get_db)):
    """Seed database with real posts from popular accounts."""
    popular_accounts = [
        "elonmusk", "sama", "billgates", "naval", "pmarca",
        "paulg", "balajis", "VitalikButerin", "karpathy", "ylecun",
        "AndrewYNg", "fchollet", "hardmaru", "jeffdean", "goodfellow_ian"
    ]
    
    results = []
    for username in popular_accounts:
        try:
            result = await scrape_account(
                username=username,
                background_tasks=BackgroundTasks(),
                max_posts=20,
                db=db
            )
            results.append({"username": username, "status": "success", **result})
        except Exception as e:
            results.append({"username": username, "status": "error", "error": str(e)})
    
    return {"message": "Database seeded", "results": results}

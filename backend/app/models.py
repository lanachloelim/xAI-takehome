from datetime import datetime
from typing import Optional, List
from sqlalchemy import Column, Integer, String, DateTime, Float, Text, Boolean, JSON, ForeignKey, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from pydantic import BaseModel, Field

Base = declarative_base()


# SQLAlchemy Models
class Account(Base):
    __tablename__ = "accounts"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(255), unique=True, index=True, nullable=False)
    display_name = Column(String(255))
    bio = Column(Text)
    followers_count = Column(Integer, default=0)
    following_count = Column(Integer, default=0)
    verified = Column(Boolean, default=False)
    profile_image_url = Column(String(512))
    created_at = Column(DateTime, default=datetime.utcnow)
    last_scraped = Column(DateTime)
    
    posts = relationship("Post", back_populates="account")


class Post(Base):
    __tablename__ = "posts"
    
    id = Column(Integer, primary_key=True, index=True)
    post_id = Column(String(64), unique=True, index=True, nullable=False)
    account_id = Column(Integer, ForeignKey("accounts.id"), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, nullable=False)
    
    # Engagement metrics
    likes = Column(Integer, default=0)
    retweets = Column(Integer, default=0)
    replies = Column(Integer, default=0)
    views = Column(Integer, default=0)
    
    # Post metadata
    post_type = Column(String(50), default="text")  # text, link, media, quote
    has_media = Column(Boolean, default=False)
    has_links = Column(Boolean, default=False)
    media_urls = Column(JSON)  # List of media URLs (images, videos)
    links = Column(JSON)  # List of external links
    language = Column(String(10), default="en")
    
    # AI-generated metadata
    summary = Column(Text)
    topics = Column(JSON)  # List of topics
    sentiment = Column(String(20))  # positive, negative, neutral
    entities = Column(JSON)  # Named entities extracted
    keywords = Column(JSON)  # Extracted keywords for search
    
    # Search indexing
    search_tokens = Column(Text)  # Tokenized content for full-text search
    
    # Timestamps
    indexed_at = Column(DateTime, default=datetime.utcnow)
    
    account = relationship("Account", back_populates="posts")
    
    __table_args__ = (
        Index('idx_posts_content_search', 'search_tokens'),
        Index('idx_posts_created_at', 'created_at'),
    )


# Pydantic Models for API
class AccountCreate(BaseModel):
    username: str
    display_name: Optional[str] = None
    bio: Optional[str] = None
    followers_count: Optional[int] = 0
    verified: Optional[bool] = False


class AccountResponse(BaseModel):
    id: int
    username: str
    display_name: Optional[str]
    bio: Optional[str]
    followers_count: int
    verified: bool
    last_scraped: Optional[datetime]
    
    class Config:
        from_attributes = True


class PostCreate(BaseModel):
    post_id: str
    account_id: int
    content: str
    created_at: datetime
    likes: int = 0
    retweets: int = 0
    replies: int = 0
    views: int = 0
    post_type: str = "text"
    has_media: bool = False
    has_links: bool = False


class PostResponse(BaseModel):
    id: int
    post_id: str
    content: str
    created_at: datetime
    likes: int
    retweets: int
    replies: int
    views: int
    post_type: str
    has_media: bool = False
    has_links: bool = False
    media_urls: Optional[List[str]] = None
    links: Optional[List[str]] = None
    summary: Optional[str]
    topics: Optional[List[str]]
    sentiment: Optional[str]
    account: AccountResponse
    
    class Config:
        from_attributes = True


class SearchQuery(BaseModel):
    query: str
    filters: Optional[dict] = Field(default_factory=dict)
    sort_by: str = "relevance"  # relevance, date, engagement
    limit: int = 20
    offset: int = 0


class SearchResult(BaseModel):
    posts: List[PostResponse]
    total: int
    query_understanding: Optional[dict] = None
    summary: Optional[str] = None


class QueryUnderstanding(BaseModel):
    original_query: str
    interpreted_intent: str
    expanded_keywords: List[str]
    filters_detected: dict
    confidence: float

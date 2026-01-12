import os
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # API Settings
    API_V1_PREFIX: str = "/api/v1"
    PROJECT_NAME: str = "Grok X Search"
    DEBUG: bool = True
    
    # Database
    DATABASE_URL: str = "sqlite:///./data/x_search.db"
    
    # Grok API
    XAI_API_KEY: str = ""
    XAI_API_BASE_URL: str = "https://api.x.ai/v1"
    GROK_MODEL: str = "grok-3-latest"
    
    # X API Credentials (Official - requires paid tier)
    X_API_KEY: str = "TxCS3s2zOR4BmINXDL5rOId4h"
    X_API_KEY_SECRET: str = "D7NGkmIjg1uEuIUg3K5zoE9ZiWmYRhgDyhhSm3zoACq7dd4W6H"
    X_BEARER_TOKEN: str = "AAAAAAAAAAAAAAAAAAAAAJDO6wEAAAAAVeUlG6K5dJJbuvyjSL3N+wYRgvA=oWbkxQ2EWvSQ8zomw3bYTTv6gEEeq0rADTQSbheQPJ0kU7WBuW"
    X_ACCESS_TOKEN: str = "1523195577827176448-251KJh4NdHHooAHpGYtJeWzRDO2Xdq"
    X_ACCESS_TOKEN_SECRET: str = "aSnOyZYNQn2sBrnvuE3AEsBe3gJpwpKt72K5QtbVo7iiE"
    
    # Desearch API (Third-party X scraper)
    DESEARCH_API_KEY: str = "dt_$mURISKt72QKSLbt3lmKExcBGlr6kPKuFDjbR8JxmoKg"
    DESEARCH_API_URL: str = "https://api.desearch.ai/twitter"
    
    # Scraping settings
    SCRAPE_RATE_LIMIT: float = 1.0  # seconds between requests
    MAX_POSTS_PER_ACCOUNT: int = 100
    
    # Search settings
    MAX_SEARCH_RESULTS: int = 50
    
    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

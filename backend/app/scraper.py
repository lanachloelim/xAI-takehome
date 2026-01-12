import asyncio
import re
import random
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import logging
import aiohttp

from .config import settings
from .grok_client import grok_client

logger = logging.getLogger(__name__)


class XScraper:
    """
    X (Twitter) post scraper using Desearch API with rate limiting.
    Implements respectful scraping practices with proper authentication.
    """
    
    def __init__(self):
        self.rate_limit = settings.SCRAPE_RATE_LIMIT
        self.max_posts = settings.MAX_POSTS_PER_ACCOUNT
        self.last_request_time = None
        self.api_url = settings.DESEARCH_API_URL
        self.api_key = settings.DESEARCH_API_KEY
        logger.info("Desearch X API scraper initialized")
    
    async def _respect_rate_limit(self):
        """Ensure we respect rate limiting between requests."""
        if self.last_request_time:
            elapsed = (datetime.now() - self.last_request_time).total_seconds()
            if elapsed < self.rate_limit:
                await asyncio.sleep(self.rate_limit - elapsed)
        self.last_request_time = datetime.now()
    
    def _parse_desearch_tweet(self, tweet: Dict) -> Dict:
        """Parse a tweet from Desearch API response."""
        # Extract media info
        media = tweet.get("media", [])
        media_urls = []
        media_types = []
        for m in media:
            if m.get("media_url"):
                media_urls.append(m["media_url"])
            media_types.append(m.get("type", "photo"))
        
        # Extract links from entities
        links = []
        entities = tweet.get("entities", {})
        for url_obj in entities.get("urls", []):
            expanded = url_obj.get("expanded_url", "")
            if expanded and "twitter.com" not in expanded and "x.com" not in expanded:
                links.append(expanded)
        
        # Determine post type
        has_media = len(media) > 0
        has_links = len(links) > 0
        if has_media:
            post_type = "media"
        elif has_links:
            post_type = "link"
        else:
            post_type = "text"
        
        # Parse created_at
        created_at_str = tweet.get("created_at", "")
        try:
            created_at = datetime.strptime(created_at_str, "%a %b %d %H:%M:%S %z %Y")
        except:
            created_at = datetime.utcnow()
        
        return {
            "post_id": str(tweet.get("id", "")),
            "content": tweet.get("text", ""),
            "created_at": created_at,
            "likes": tweet.get("like_count", 0),
            "retweets": tweet.get("retweet_count", 0),
            "replies": tweet.get("reply_count", 0),
            "views": tweet.get("view_count", 0),
            "post_type": post_type,
            "has_media": has_media,
            "has_links": has_links,
            "media_urls": media_urls,
            "links": links,
            "language": tweet.get("lang", "en")
        }
    
    async def scrape_account(self, username: str, max_posts: int = None) -> Dict:
        """
        Scrape posts from an X account using Desearch API.
        Returns account info and list of posts with full metadata.
        """
        await self._respect_rate_limit()
        max_posts = max_posts or min(self.max_posts, 20)
        
        logger.info(f"Scraping account: @{username} using Desearch API (max {max_posts} posts)")
        
        try:
            import ssl
            ssl_context = ssl.create_default_context()
            ssl_context.check_hostname = False
            ssl_context.verify_mode = ssl.CERT_NONE
            
            connector = aiohttp.TCPConnector(ssl=ssl_context)
            async with aiohttp.ClientSession(connector=connector) as session:
                params = {
                    "query": f"from:{username}",
                    "count": max_posts
                }
                headers = {
                    "Authorization": self.api_key,
                    "Content-Type": "application/json"
                }
                
                async with session.get(self.api_url, params=params, headers=headers) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        raise Exception(f"Desearch API error {response.status}: {error_text}")
                    
                    tweets = await response.json()
            
            if not tweets:
                logger.warning(f"No tweets found for @{username}")
                return await self._generate_sample_data(username, max_posts)
            
            # Extract account data from first tweet's user info
            first_tweet = tweets[0]
            user = first_tweet.get("user", {})
            
            account_data = {
                "username": user.get("username", username),
                "display_name": user.get("name", username.title()),
                "bio": user.get("description", ""),
                "followers_count": user.get("followers_count", 0),
                "following_count": user.get("followings_count", 0),
                "verified": user.get("is_blue_verified", False),
                "profile_image_url": user.get("profile_image_url")
            }
            
            # Parse all tweets
            posts = []
            for tweet in tweets[:max_posts]:
                if not tweet.get("is_retweet", False):  # Skip retweets
                    post = self._parse_desearch_tweet(tweet)
                    posts.append(post)
            
            logger.info(f"Successfully scraped {len(posts)} real posts from @{username}")
            
            return {
                "account": account_data,
                "posts": posts
            }
            
        except Exception as e:
            logger.error(f"Desearch API error for @{username}: {e}")
            raise
    
    async def enrich_post_with_grok(self, post: Dict, username: str) -> Dict:
        """Use Grok to generate metadata for a post."""
        try:
            metadata = grok_client.generate_post_metadata(post["content"], username)
            post.update({
                "summary": metadata.get("summary"),
                "topics": metadata.get("topics", []),
                "sentiment": metadata.get("sentiment", "neutral"),
                "entities": metadata.get("entities", []),
                "keywords": metadata.get("keywords", [])
            })
        except Exception as e:
            logger.error(f"Error enriching post: {e}")
            post.update({
                "summary": post["content"][:100],
                "topics": [],
                "sentiment": "neutral",
                "entities": [],
                "keywords": []
            })
        return post
    
    async def scrape_multiple_accounts(self, usernames: List[str]) -> List[Dict]:
        """Scrape multiple accounts with rate limiting."""
        results = []
        for username in usernames:
            try:
                result = await self.scrape_account(username)
                results.append(result)
            except Exception as e:
                logger.error(f"Error scraping @{username}: {e}")
        return results


# Singleton instance
scraper = XScraper()

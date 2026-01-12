import re
from typing import List, Dict, Optional, Tuple
from sqlalchemy import or_, and_, func, desc
from sqlalchemy.orm import Session
import logging

from .models import Post, Account, SearchQuery, SearchResult, PostResponse, AccountResponse
from .grok_client import grok_client

logger = logging.getLogger(__name__)


class SearchService:
    """Token-based search service with Grok-powered query understanding."""
    
    def __init__(self):
        self.stop_words = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
            'of', 'with', 'by', 'from', 'is', 'are', 'was', 'were', 'be', 'been',
            'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would',
            'could', 'should', 'may', 'might', 'must', 'shall', 'can', 'this',
            'that', 'these', 'those', 'i', 'you', 'he', 'she', 'it', 'we', 'they'
        }
    
    def tokenize(self, text: str) -> List[str]:
        """Tokenize text for search indexing."""
        # Lowercase and extract words
        text = text.lower()
        # Keep hashtags and mentions intact
        tokens = re.findall(r'@\w+|#\w+|\b\w+\b', text)
        # Filter stop words but keep hashtags and mentions
        return [t for t in tokens if t not in self.stop_words or t.startswith(('@', '#'))]
    
    def create_search_tokens(self, content: str, keywords: List[str] = None) -> str:
        """Create search token string for a post."""
        tokens = self.tokenize(content)
        if keywords:
            tokens.extend([k.lower() for k in keywords])
        return ' '.join(set(tokens))
    
    def parse_boolean_query(self, query: str) -> Dict:
        """Parse boolean operators in query."""
        result = {
            'must': [],      # AND terms
            'should': [],    # OR terms
            'must_not': [],  # NOT terms
            'phrases': []    # Exact phrases in quotes
        }
        
        # Extract quoted phrases
        phrases = re.findall(r'"([^"]+)"', query)
        result['phrases'] = phrases
        query = re.sub(r'"[^"]+"', '', query)
        
        # Parse NOT terms (-)
        not_terms = re.findall(r'-(\w+)', query)
        result['must_not'] = not_terms
        query = re.sub(r'-\w+', '', query)
        
        # Parse OR groups
        or_matches = re.findall(r'(\w+)\s+OR\s+(\w+)', query, re.IGNORECASE)
        for match in or_matches:
            result['should'].extend(match)
        query = re.sub(r'\w+\s+OR\s+\w+', '', query, flags=re.IGNORECASE)
        
        # Remaining terms are AND (must)
        remaining = self.tokenize(query)
        result['must'] = remaining
        
        return result
    
    def build_search_conditions(self, parsed_query: Dict, query_understanding: Dict) -> List:
        """Build SQLAlchemy conditions from parsed query."""
        conditions = []
        
        # If we have ONLY OR terms (no AND terms), treat them as pure OR
        if parsed_query['should'] and not parsed_query['must'] and not parsed_query['phrases']:
            or_conditions = [Post.search_tokens.ilike(f'%{term}%') for term in parsed_query['should']]
            if or_conditions:
                conditions.append(or_(*or_conditions))
        else:
            # Must have terms (AND)
            for term in parsed_query['must']:
                conditions.append(Post.search_tokens.ilike(f'%{term}%'))
            
            # Should have terms (OR) - only add if we have must terms
            if parsed_query['should'] and parsed_query['must']:
                or_conditions = [Post.search_tokens.ilike(f'%{term}%') for term in parsed_query['should']]
                if or_conditions:
                    conditions.append(or_(*or_conditions))
            
            # Exact phrases
            for phrase in parsed_query['phrases']:
                conditions.append(Post.content.ilike(f'%{phrase}%'))
        
        # Must not have terms (NOT)
        for term in parsed_query['must_not']:
            conditions.append(~Post.search_tokens.ilike(f'%{term}%'))
        
        # Add expanded keywords from Grok
        expanded = query_understanding.get('expanded_keywords', [])
        if expanded and not parsed_query['must'] and not parsed_query['should']:
            # If no explicit must or should terms, use expanded keywords as OR
            or_conditions = [Post.search_tokens.ilike(f'%{kw.lower()}%') for kw in expanded[:5]]
            if or_conditions:
                conditions.append(or_(*or_conditions))
        
        return conditions
    
    def apply_filters(self, query, filters: Dict, query_understanding: Dict):
        """Apply filters to search query."""
        # Sentiment filter
        sentiment = filters.get('sentiment') or query_understanding.get('filters', {}).get('sentiment')
        if sentiment and sentiment != 'any':
            query = query.filter(Post.sentiment == sentiment)
        
        # Date range filter
        date_range = filters.get('date_range') or query_understanding.get('filters', {}).get('date_range')
        if date_range and date_range != 'any':
            from datetime import datetime, timedelta
            now = datetime.utcnow()
            if date_range == 'recent':
                query = query.filter(Post.created_at >= now - timedelta(days=1))
            elif date_range == 'week':
                query = query.filter(Post.created_at >= now - timedelta(weeks=1))
            elif date_range == 'month':
                query = query.filter(Post.created_at >= now - timedelta(days=30))
        
        # Media filter
        has_media = filters.get('has_media')
        if has_media is not None:
            query = query.filter(Post.has_media == has_media)
        
        # Author filter
        author = filters.get('author')
        if author:
            query = query.join(Account).filter(Account.username.ilike(f'%{author}%'))
        
        # Engagement filter
        min_likes = filters.get('min_likes')
        if min_likes:
            query = query.filter(Post.likes >= min_likes)
        
        return query
    
    def apply_sorting(self, query, sort_by: str):
        """Apply sorting to search results."""
        if sort_by == 'date':
            return query.order_by(desc(Post.created_at))
        elif sort_by == 'engagement':
            return query.order_by(desc(Post.likes + Post.retweets))
        else:  # relevance - we'll use a simple heuristic
            return query.order_by(desc(Post.likes), desc(Post.created_at))
    
    def search(self, db: Session, search_query: SearchQuery) -> SearchResult:
        """Execute search with Grok-powered query understanding."""
        # Step 1: Use Grok to understand the query
        query_understanding = grok_client.understand_query(search_query.query)
        
        # Step 2: Parse boolean operators
        parsed_query = self.parse_boolean_query(search_query.query)
        
        # Step 3: Build search conditions
        conditions = self.build_search_conditions(parsed_query, query_understanding)
        
        # Step 4: Build base query
        if conditions:
            base_query = db.query(Post).filter(and_(*conditions))
        else:
            # Fallback: simple content search
            base_query = db.query(Post).filter(
                Post.content.ilike(f'%{search_query.query}%')
            )
        
        # Step 5: Apply filters
        base_query = self.apply_filters(base_query, search_query.filters, query_understanding)
        
        # Step 6: Get total count
        total = base_query.count()
        
        # Step 7: Apply sorting and pagination
        base_query = self.apply_sorting(base_query, search_query.sort_by)
        posts = base_query.offset(search_query.offset).limit(search_query.limit).all()
        
        # Step 8: Format results
        post_responses = []
        for post in posts:
            post_responses.append(PostResponse(
                id=post.id,
                post_id=post.post_id,
                content=post.content,
                created_at=post.created_at,
                likes=post.likes,
                retweets=post.retweets,
                replies=post.replies,
                views=post.views,
                post_type=post.post_type,
                summary=post.summary,
                topics=post.topics,
                sentiment=post.sentiment,
                account=AccountResponse(
                    id=post.account.id,
                    username=post.account.username,
                    display_name=post.account.display_name,
                    bio=post.account.bio,
                    followers_count=post.account.followers_count,
                    verified=post.account.verified,
                    last_scraped=post.account.last_scraped
                )
            ))
        
        # Step 9: Generate summary if we have results
        summary = None
        if posts:
            posts_for_summary = [
                {"author": p.account.username, "content": p.content}
                for p in posts[:10]
            ]
            summary = grok_client.summarize_search_results(search_query.query, posts_for_summary)
        
        return SearchResult(
            posts=post_responses,
            total=total,
            query_understanding=query_understanding,
            summary=summary
        )
    
    def quick_search(self, db: Session, query: str, limit: int = 10) -> List[Post]:
        """Quick search without Grok enhancement for autocomplete."""
        tokens = self.tokenize(query)
        if not tokens:
            return []
        
        conditions = [Post.search_tokens.ilike(f'%{t}%') for t in tokens]
        return db.query(Post).filter(or_(*conditions)).limit(limit).all()


# Singleton instance
search_service = SearchService()

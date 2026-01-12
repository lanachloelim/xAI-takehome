import json
from typing import List, Dict, Optional, Any
from openai import OpenAI
import logging

from .config import settings

logger = logging.getLogger(__name__)


class GrokClient:
    """Client for interacting with Grok API via OpenAI-compatible interface."""
    
    def __init__(self):
        self.client = OpenAI(
            api_key=settings.XAI_API_KEY,
            base_url=settings.XAI_API_BASE_URL
        )
        self.model = settings.GROK_MODEL
    
    def _chat_completion(self, messages: List[Dict], temperature: float = 0.7, max_tokens: int = 1000) -> str:
        """Make a chat completion request to Grok."""
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"Grok API error: {e}")
            raise
    
    def understand_query(self, query: str) -> Dict[str, Any]:
        """Use Grok to understand and expand a search query."""
        system_prompt = """You are a search query analyzer for X (Twitter) posts. 
Analyze the user's search query and extract:
1. The main intent (what they're looking for)
2. Key topics/themes
3. Relevant keywords to expand the search
4. Any implicit filters (date ranges, sentiment, topics)
5. Named entities mentioned

Respond in JSON format:
{
    "intent": "description of what user wants",
    "topics": ["topic1", "topic2"],
    "expanded_keywords": ["keyword1", "keyword2", ...],
    "filters": {
        "sentiment": "positive/negative/neutral/any",
        "date_range": "recent/week/month/any",
        "has_media": true/false/null
    },
    "entities": ["entity1", "entity2"],
    "confidence": 0.0-1.0
}"""
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Analyze this search query: {query}"}
        ]
        
        try:
            response = self._chat_completion(messages, temperature=0.3, max_tokens=500)
            # Parse JSON from response
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            if json_start != -1 and json_end > json_start:
                return json.loads(response[json_start:json_end])
            return {"intent": query, "expanded_keywords": [query], "confidence": 0.5}
        except Exception as e:
            logger.error(f"Query understanding error: {e}")
            return {"intent": query, "expanded_keywords": [query], "confidence": 0.5}
    
    def generate_post_metadata(self, content: str, author: str) -> Dict[str, Any]:
        """Generate rich metadata for a post using Grok."""
        system_prompt = """Analyze this X (Twitter) post and extract metadata.
Respond in JSON format:
{
    "summary": "one-line summary of the post",
    "topics": ["topic1", "topic2"],
    "sentiment": "positive/negative/neutral",
    "entities": ["entity1", "entity2"],
    "keywords": ["keyword1", "keyword2", ...],
    "themes": ["theme1", "theme2"]
}"""
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Post by @{author}:\n{content}"}
        ]
        
        try:
            response = self._chat_completion(messages, temperature=0.3, max_tokens=400)
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            if json_start != -1 and json_end > json_start:
                return json.loads(response[json_start:json_end])
            return {"summary": content[:100], "topics": [], "sentiment": "neutral", "keywords": []}
        except Exception as e:
            logger.error(f"Metadata generation error: {e}")
            return {"summary": content[:100], "topics": [], "sentiment": "neutral", "keywords": []}
    
    def summarize_search_results(self, query: str, posts: List[Dict]) -> str:
        """Generate a summary of search results."""
        if not posts:
            return "No posts found matching your query."
        
        posts_text = "\n\n".join([
            f"@{p.get('author', 'unknown')}: {p.get('content', '')[:300]}"
            for p in posts[:10]
        ])
        
        system_prompt = """You are summarizing X (Twitter) search results.
Given the user's query and matching posts, provide:
1. A brief overview of what was found
2. Key themes across the posts
3. Notable insights or trends
4. Most relevant highlights

Keep it concise (2-3 paragraphs max)."""
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Query: {query}\n\nMatching posts:\n{posts_text}"}
        ]
        
        try:
            return self._chat_completion(messages, temperature=0.5, max_tokens=500)
        except Exception as e:
            logger.error(f"Summarization error: {e}")
            return f"Found {len(posts)} posts matching your query."
    
    def clarify_ambiguous_query(self, query: str) -> Dict[str, Any]:
        """Generate clarification questions for ambiguous queries."""
        system_prompt = """Analyze if this search query is ambiguous and needs clarification.
Respond in JSON:
{
    "is_ambiguous": true/false,
    "ambiguity_type": "term/intent/scope",
    "clarification_question": "question to ask user",
    "suggested_interpretations": ["interpretation1", "interpretation2"]
}"""
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Query: {query}"}
        ]
        
        try:
            response = self._chat_completion(messages, temperature=0.3, max_tokens=300)
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            if json_start != -1 and json_end > json_start:
                return json.loads(response[json_start:json_end])
            return {"is_ambiguous": False}
        except Exception as e:
            logger.error(f"Clarification error: {e}")
            return {"is_ambiguous": False}


# Singleton instance
grok_client = GrokClient()

"""AI Engine — discovery, relevance scoring, and text variation generation."""

from typing import List, Optional
import openai
import json

from config import settings
from services.platform_base import DiscoveredPost


class AIEngine:
    """
    AI-powered engine that:
    1. Scores discovered posts for relevance to the topic
    2. Generates text variations to avoid spam detection
    """

    def __init__(self):
        if settings.openai_api_key:
            self.client = openai.OpenAI(api_key=settings.openai_api_key)
        else:
            self.client = None

    def score_relevance(self, posts: List[DiscoveredPost], topic: str) -> List[DiscoveredPost]:
        """
        Use AI to score each discovered post for relevance to the topic.
        Returns the same posts with relevance_score filled in.
        """
        if not self.client or not posts:
            # Fallback: use simple keyword matching
            for post in posts:
                text = f"{post.title} {post.text}".lower()
                topic_words = topic.lower().split()
                matches = sum(1 for w in topic_words if w in text)
                post.relevance_score = min(matches / max(len(topic_words), 1), 1.0)
            return posts

        # Batch scoring via AI
        try:
            post_summaries = []
            for i, post in enumerate(posts[:50]):  # Limit to 50 for API cost
                post_summaries.append(f"{i}. [{post.platform}] {post.title}: {post.text[:200]}")

            prompt = f"""Rate the relevance of each post to the topic "{topic}" on a scale of 0.0 to 1.0.
Return a JSON array of scores in the same order.

Posts:
{chr(10).join(post_summaries)}

Return ONLY a JSON array like [0.8, 0.3, 0.9, ...] with no other text."""

            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                max_tokens=500,
            )

            scores = json.loads(response.choices[0].message.content.strip())
            for i, score in enumerate(scores):
                if i < len(posts):
                    posts[i].relevance_score = float(score)

        except Exception as e:
            print(f"AI relevance scoring failed, using fallback: {e}")
            return self.score_relevance.__wrapped__(self, posts, topic) if hasattr(self.score_relevance, '__wrapped__') else posts

        return posts

    def generate_variations(self, text: str, count: int = 10, topic: str = "") -> List[str]:
        """
        Generate unique variations of the text for each post.
        Each variation conveys the same message but with different wording.
        """
        if not self.client:
            # Fallback: simple variations
            variations = [text]
            prefixes = [
                "Honestly, ", "I think that ", "In my opinion, ",
                "Gotta say, ", "You know what, ", "I believe ",
                "It's clear that ", "Can't deny that ", "Real talk, ",
            ]
            for i in range(min(count - 1, len(prefixes))):
                variations.append(f"{prefixes[i]}{text[0].lower()}{text[1:]}")
            return variations[:count]

        try:
            prompt = f"""Generate {count} unique variations of this text. 
Each should convey the exact same meaning but use different wording, tone, and structure.
Make them sound natural and human — like different people saying the same thing.

Topic context: {topic}
Original text: "{text}"

Return ONLY a JSON array of strings. No other text."""

            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.9,
                max_tokens=2000,
            )

            variations = json.loads(response.choices[0].message.content.strip())
            return variations[:count]

        except Exception as e:
            print(f"AI variation generation failed: {e}")
            return [text] * count  # Fallback to same text

    def filter_by_language(self, posts: List[DiscoveredPost], language: str) -> List[DiscoveredPost]:
        """Filter posts by language using AI detection."""
        if language == "all" or not self.client:
            return posts

        # Simple heuristic: check if most characters are in expected alphabet
        filtered = []
        for post in posts:
            # For now, keep all posts and let the platform search handle language filtering
            filtered.append(post)
        return filtered

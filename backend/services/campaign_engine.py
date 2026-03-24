"""Campaign orchestration engine — runs the full pipeline from discovery to posting."""

import random
import time
from datetime import datetime, timedelta
from typing import List, Dict
from math import ceil

from services.platform_base import PlatformConnector, DiscoveredPost, PostResult
from services.ai_engine import AIEngine


class CampaignEngine:
    """
    Orchestrates the full campaign pipeline:
    1. Discover relevant discussions across platforms
    2. Score by relevance
    3. Generate text variations
    4. Post with smart delays
    """

    def __init__(self, connectors: Dict[str, PlatformConnector], ai_engine: AIEngine):
        self.connectors = connectors  # platform_name -> connector instance
        self.ai_engine = ai_engine

    def discover(
        self,
        topic: str,
        distribution: Dict[str, int],
        recency_hours: int = 24,
        location: str = None,
        language: str = "en",
        trending_only: bool = False,
        min_relevance: float = 0.7,
    ) -> Dict[str, List[DiscoveredPost]]:
        """
        Search all connected platforms for relevant discussions.
        Returns {platform: [DiscoveredPost, ...]} filtered by relevance.
        """
        results = {}

        for platform, count in distribution.items():
            connector = self.connectors.get(platform)
            if not connector:
                continue

            # Search with extra buffer (3x) since many will be filtered
            raw_posts = connector.search(
                topic=topic,
                limit=count * 3,
                recency_hours=recency_hours,
                location=location,
                language=language,
                trending_only=trending_only,
            )

            # Score relevance
            scored = self.ai_engine.score_relevance(raw_posts, topic)

            # Filter by min relevance and take top N
            filtered = [p for p in scored if p.relevance_score >= min_relevance]
            filtered.sort(key=lambda p: p.relevance_score, reverse=True)
            results[platform] = filtered[:count]

        return results

    def generate_variations(
        self,
        text: str,
        total_count: int,
        topic: str,
        enabled: bool = True,
    ) -> List[str]:
        """Generate text variations (or return copies of original if disabled)."""
        if not enabled:
            return [text] * total_count
        return self.ai_engine.generate_variations(text, count=total_count, topic=topic)

    def execute_posts(
        self,
        discovered: Dict[str, List[DiscoveredPost]],
        variations: List[str],
        on_post_complete=None,
    ) -> List[dict]:
        """
        Post to all discovered targets with smart delays.
        on_post_complete: callback(platform, target_id, result, variation)
        Returns list of post results.
        """
        results = []
        variation_idx = 0

        # Flatten all posts into a single queue, interleaving platforms
        queue = []
        for platform, posts in discovered.items():
            for post in posts:
                queue.append((platform, post))

        # Shuffle to avoid posting to same platform consecutively
        random.shuffle(queue)

        for platform, target in queue:
            connector = self.connectors.get(platform)
            if not connector:
                continue

            # Get next variation
            variation = variations[variation_idx % len(variations)]
            variation_idx += 1

            # Validate text for platform
            is_valid, error = connector.validate_text(variation)
            if not is_valid:
                results.append({
                    "platform": platform,
                    "target_id": target.post_id,
                    "success": False,
                    "error": error,
                })
                continue

            # Post
            result = connector.post_comment(target.post_id, variation)
            post_data = {
                "platform": platform,
                "target_id": target.post_id,
                "target_url": target.url,
                "posted_text": variation,
                "success": result.success,
                "post_id": result.post_id,
                "post_url": result.post_url,
                "error": result.error,
            }
            results.append(post_data)

            # Callback to save to DB
            if on_post_complete:
                on_post_complete(post_data)

            # Smart delay: 30-120 seconds (randomized to look human)
            delay = random.uniform(30, 120)
            time.sleep(delay)

        return results

    def calculate_delete_at(
        self,
        posted_at: datetime,
        expiry_mode: str,
        expiry_value: int,
        campaign_started_at: datetime = None,
        last_post_at: datetime = None,
    ) -> datetime:
        """Calculate when a post should be deleted based on expiry configuration."""
        if expiry_mode == "days_after_last_post":
            # Will be recalculated when campaign completes
            # For now, use posted_at + expiry_value as estimate
            base = last_post_at or posted_at
            return base + timedelta(days=expiry_value)
        elif expiry_mode == "days_after_first_post":
            base = campaign_started_at or posted_at
            return base + timedelta(days=expiry_value)
        elif expiry_mode == "fixed_date":
            return posted_at + timedelta(days=expiry_value)  # Fallback
        else:
            # Never delete
            return datetime(2099, 12, 31)

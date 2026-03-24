import { useState, useEffect } from 'react';
import { getConnectedPlatforms } from '../api';

const PLATFORM_COLORS = {
    reddit: '#FF4500', twitter: '#1DA1F2', youtube: '#FF0000',
    discord: '#5865F2', telegram: '#0088CC', github: '#f0f0f0',
    linkedin: '#0A66C2', mastodon: '#6364FF', bluesky: '#0085FF',
    devto: '#0A0A0A', hashnode: '#2962FF', gitlab: '#FC6D26',
    slack: '#4A154B', disqus: '#2E9FFF', wordpress: '#21759B',
    notion: '#f0f0f0', tumblr: '#35465C', trello: '#0079BF',
    stackoverflow: '#F48024', hackernews: '#FF6600',
};

const PLATFORM_ICONS = {
    reddit: '🟠', twitter: '𝕏', youtube: '▶️', discord: '💬',
    telegram: '📱', github: '🐙', linkedin: '💼', mastodon: '🐘',
    bluesky: '🦋', devto: '👩‍💻', hashnode: '📝', gitlab: '🦊',
    slack: '💬', disqus: '💭', wordpress: '📰', notion: '📋',
    tumblr: '📓', trello: '📊', stackoverflow: '📚', hackernews: '🔥',
};

const PLATFORM_NAMES = {
    reddit: 'Reddit', twitter: 'Twitter/X', youtube: 'YouTube',
    discord: 'Discord', telegram: 'Telegram', github: 'GitHub',
    linkedin: 'LinkedIn', mastodon: 'Mastodon', bluesky: 'Bluesky',
    devto: 'Dev.to', hashnode: 'Hashnode', gitlab: 'GitLab',
    slack: 'Slack', disqus: 'Disqus', wordpress: 'WordPress',
    notion: 'Notion', tumblr: 'Tumblr', trello: 'Trello',
    stackoverflow: 'Stack Overflow', hackernews: 'Hacker News',
};

const DAILY_LIMITS = {
    reddit: 150, twitter: 300, youtube: 150, discord: 500,
    telegram: 400, github: 100, linkedin: 50, mastodon: 300,
    bluesky: 300, devto: 50, hashnode: 50, gitlab: 100,
    slack: 500, disqus: 800, wordpress: 200, notion: 100,
    tumblr: 200, trello: 100, stackoverflow: 50, hackernews: 30,
};

export default function DashboardPage() {
    const [connected, setConnected] = useState([]);
    const allPlatforms = Object.keys(PLATFORM_NAMES);

    useEffect(() => {
        getConnectedPlatforms()
            .then(res => setConnected(res.data.connections || []))
            .catch(() => { });
    }, []);

    const connectedNames = connected.map(c => c.platform);
    const totalLimit = connectedNames.reduce((sum, p) => sum + (DAILY_LIMITS[p] || 0), 0);

    return (
        <div className="fade-in">
            <div className="page-header">
                <h2>Dashboard</h2>
                <p>Welcome to AI Social Poster — manage your campaigns across 20 platforms</p>
            </div>

            {/* Stats */}
            <div className="stats-grid">
                <div className="stat-card">
                    <div className="stat-value">{connectedNames.length}</div>
                    <div className="stat-label">Connected Platforms</div>
                </div>
                <div className="stat-card">
                    <div className="stat-value">{totalLimit}</div>
                    <div className="stat-label">Daily Post Capacity</div>
                </div>
                <div className="stat-card">
                    <div className="stat-value">20</div>
                    <div className="stat-label">Supported Platforms</div>
                </div>
                <div className="stat-card">
                    <div className="stat-value">0</div>
                    <div className="stat-label">Active Campaigns</div>
                </div>
            </div>

            {/* Platform Overview */}
            <div className="card">
                <div className="card-header">
                    <span className="card-title">Platforms</span>
                    <span className="badge badge-connected">{connectedNames.length} connected</span>
                </div>
                <div className="card-grid">
                    {allPlatforms.map(platform => {
                        const isConnected = connectedNames.includes(platform);
                        return (
                            <div key={platform} className="platform-card">
                                <div
                                    className="platform-icon"
                                    style={{ background: PLATFORM_COLORS[platform] + '22', color: PLATFORM_COLORS[platform] }}
                                >
                                    {PLATFORM_ICONS[platform]}
                                </div>
                                <div className="platform-info">
                                    <h4>{PLATFORM_NAMES[platform]}</h4>
                                    <p>{DAILY_LIMITS[platform]} posts/day</p>
                                </div>
                                <span className={`badge ${isConnected ? 'badge-connected' : 'badge-disconnected'}`}>
                                    {isConnected ? '● Connected' : '○ Not connected'}
                                </span>
                            </div>
                        );
                    })}
                </div>
            </div>
        </div>
    );
}

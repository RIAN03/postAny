import { useState, useEffect } from 'react';
import { getAvailablePlatforms, getConnectedPlatforms, connectPlatform, disconnectPlatform } from '../api';

const PLATFORM_ICONS = {
    reddit: '🟠', twitter: '𝕏', youtube: '▶️', discord: '💬',
    telegram: '📱', github: '🐙', linkedin: '💼', mastodon: '🐘',
    bluesky: '🦋', devto: '👩‍💻', hashnode: '📝', gitlab: '🦊',
    slack: '💬', disqus: '💭', wordpress: '📰', notion: '📋',
    tumblr: '📓', trello: '📊', stackoverflow: '📚', hackernews: '🔥',
};

const AUTH_FIELDS = {
    oauth2: [{ key: 'access_token', label: 'Access Token', type: 'password' }],
    token: [{ key: 'api_key', label: 'API Key / Token', type: 'password' }],
    password: [
        { key: 'username', label: 'Username', type: 'text' },
        { key: 'password', label: 'App Password', type: 'password' },
    ],
    cookie: [{ key: 'session_cookie', label: 'Session Cookie', type: 'password' }],
};

export default function PlatformsPage() {
    const [platforms, setPlatforms] = useState({});
    const [connected, setConnected] = useState([]);
    const [expandedPlatform, setExpandedPlatform] = useState(null);
    const [credentials, setCredentials] = useState({});
    const [loading, setLoading] = useState('');

    useEffect(() => {
        loadData();
    }, []);

    const loadData = async () => {
        try {
            const [availRes, connRes] = await Promise.all([
                getAvailablePlatforms(),
                getConnectedPlatforms(),
            ]);
            setPlatforms(availRes.data.platforms || {});
            setConnected(connRes.data.connections || []);
        } catch (err) {
            // fallback data for when backend is not running
            setPlatforms({
                reddit: { name: 'Reddit', auth_type: 'oauth2', daily_limit: 150 },
                twitter: { name: 'Twitter/X', auth_type: 'oauth2', daily_limit: 300 },
                youtube: { name: 'YouTube', auth_type: 'oauth2', daily_limit: 150 },
                discord: { name: 'Discord', auth_type: 'token', daily_limit: 500 },
                telegram: { name: 'Telegram', auth_type: 'token', daily_limit: 400 },
                github: { name: 'GitHub', auth_type: 'token', daily_limit: 100 },
                linkedin: { name: 'LinkedIn', auth_type: 'oauth2', daily_limit: 50 },
                mastodon: { name: 'Mastodon', auth_type: 'oauth2', daily_limit: 300 },
                bluesky: { name: 'Bluesky', auth_type: 'password', daily_limit: 300 },
                devto: { name: 'Dev.to', auth_type: 'token', daily_limit: 50 },
                hashnode: { name: 'Hashnode', auth_type: 'token', daily_limit: 50 },
                gitlab: { name: 'GitLab', auth_type: 'token', daily_limit: 100 },
                slack: { name: 'Slack', auth_type: 'oauth2', daily_limit: 500 },
                disqus: { name: 'Disqus', auth_type: 'oauth2', daily_limit: 800 },
                wordpress: { name: 'WordPress', auth_type: 'password', daily_limit: 200 },
                notion: { name: 'Notion', auth_type: 'token', daily_limit: 100 },
                tumblr: { name: 'Tumblr', auth_type: 'oauth2', daily_limit: 200 },
                trello: { name: 'Trello', auth_type: 'token', daily_limit: 100 },
                stackoverflow: { name: 'Stack Overflow', auth_type: 'oauth2', daily_limit: 50 },
                hackernews: { name: 'Hacker News', auth_type: 'cookie', daily_limit: 30 },
            });
        }
    };

    const connectedNames = connected.map(c => c.platform);

    const handleConnect = async (platformKey) => {
        setLoading(platformKey);
        try {
            await connectPlatform({
                platform: platformKey,
                credentials: credentials[platformKey] || {},
                platform_username: credentials[platformKey]?.username || '',
            });
            await loadData();
            setExpandedPlatform(null);
        } catch (err) {
            alert('Failed to connect: ' + (err.response?.data?.detail || err.message));
        }
        setLoading('');
    };

    const handleDisconnect = async (platformKey) => {
        setLoading(platformKey);
        try {
            await disconnectPlatform(platformKey);
            await loadData();
        } catch (err) {
            alert('Failed to disconnect: ' + (err.response?.data?.detail || err.message));
        }
        setLoading('');
    };

    return (
        <div className="fade-in">
            <div className="page-header">
                <h2>Connect Platforms</h2>
                <p>Connect your accounts to start posting. Each platform only needs to be connected once.</p>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                {Object.entries(platforms).map(([key, info]) => {
                    const isConnected = connectedNames.includes(key);
                    const isExpanded = expandedPlatform === key;
                    const authType = info.auth_type || 'token';
                    const fields = AUTH_FIELDS[authType] || AUTH_FIELDS.token;

                    return (
                        <div key={key} className="card" style={{ padding: '16px 20px' }}>
                            <div className="flex items-center justify-between">
                                <div className="flex items-center gap-16">
                                    <span style={{ fontSize: '24px' }}>{PLATFORM_ICONS[key] || '🌐'}</span>
                                    <div>
                                        <div style={{ fontWeight: 600, fontSize: '15px' }}>{info.name}</div>
                                        <div className="text-sm text-muted">
                                            {info.daily_limit} posts/day · {authType.toUpperCase()}
                                        </div>
                                    </div>
                                </div>

                                <div className="flex items-center gap-8">
                                    {isConnected ? (
                                        <>
                                            <span className="badge badge-connected">● Connected</span>
                                            <button
                                                className="btn btn-sm btn-danger"
                                                onClick={() => handleDisconnect(key)}
                                                disabled={loading === key}
                                            >
                                                {loading === key ? '...' : 'Disconnect'}
                                            </button>
                                        </>
                                    ) : (
                                        <button
                                            className="btn btn-sm btn-primary"
                                            onClick={() => setExpandedPlatform(isExpanded ? null : key)}
                                        >
                                            {isExpanded ? 'Cancel' : 'Connect'}
                                        </button>
                                    )}
                                </div>
                            </div>

                            {/* Credential Input Form */}
                            {isExpanded && !isConnected && (
                                <div className="slide-in" style={{ marginTop: '16px', paddingTop: '16px', borderTop: '1px solid var(--border)' }}>
                                    {fields.map(field => (
                                        <div key={field.key} className="form-group" style={{ marginBottom: '12px' }}>
                                            <label>{field.label}</label>
                                            <input
                                                className="form-input"
                                                type={field.type}
                                                placeholder={`Enter your ${field.label.toLowerCase()}`}
                                                value={credentials[key]?.[field.key] || ''}
                                                onChange={(e) => setCredentials(prev => ({
                                                    ...prev,
                                                    [key]: { ...prev[key], [field.key]: e.target.value },
                                                }))}
                                            />
                                        </div>
                                    ))}
                                    <button
                                        className="btn btn-primary btn-sm"
                                        onClick={() => handleConnect(key)}
                                        disabled={loading === key}
                                    >
                                        {loading === key ? 'Connecting...' : `Connect ${info.name}`}
                                    </button>
                                </div>
                            )}
                        </div>
                    );
                })}
            </div>
        </div>
    );
}

import { useState } from 'react';
import { createCampaign } from '../api';

export default function CreateCampaignPage({ onCreated }) {
    const [form, setForm] = useState({
        text: '',
        topic: '',
        location: '',
        language: 'en',
        recency_hours: 24,
        trending_only: false,
        min_relevance_score: 0.7,
        ai_variations_enabled: true,
        target_post_count: 100,
        expiry_mode: 'days_after_last_post',
        expiry_value: 7,
    });
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState('');
    const [success, setSuccess] = useState(false);

    const update = (key, value) => setForm(prev => ({ ...prev, [key]: value }));

    const handleSubmit = async (e) => {
        e.preventDefault();
        setLoading(true);
        setError('');
        try {
            await createCampaign(form);
            setSuccess(true);
            if (onCreated) onCreated();
        } catch (err) {
            setError(err.response?.data?.detail || 'Failed to create campaign');
        }
        setLoading(false);
    };

    if (success) {
        return (
            <div className="fade-in" style={{ textAlign: 'center', padding: '80px 0' }}>
                <div style={{ fontSize: '64px', marginBottom: '16px' }}>🎯</div>
                <h2>Campaign Created!</h2>
                <p className="text-muted" style={{ marginTop: '8px' }}>Your campaign is ready. Go to Campaigns to start it.</p>
                <button className="btn btn-primary mt-24" onClick={() => { setSuccess(false); setForm({ ...form, text: '', topic: '' }); }}>
                    Create Another
                </button>
            </div>
        );
    }

    return (
        <div className="fade-in">
            <div className="page-header">
                <h2>Create Campaign</h2>
                <p>Set up a new AI-powered posting campaign across your connected platforms</p>
            </div>

            <form className="campaign-form" onSubmit={handleSubmit}>
                {/* Content */}
                <div className="section-title">📝 Content</div>
                <div className="form-group">
                    <label>Your Text</label>
                    <textarea
                        className="form-textarea"
                        placeholder="Write the text you want to post..."
                        value={form.text}
                        onChange={(e) => update('text', e.target.value)}
                        required
                    />
                </div>

                <div className="form-group">
                    <label>Topic / Keyword</label>
                    <input
                        className="form-input"
                        placeholder="e.g. F1, cryptocurrency, cloud computing"
                        value={form.topic}
                        onChange={(e) => update('topic', e.target.value)}
                        required
                    />
                </div>

                {/* Filters */}
                <div className="section-title" style={{ marginTop: '24px' }}>🎯 Targeting Filters</div>

                <div className="form-row">
                    <div className="form-group">
                        <label>📍 Location (Optional)</label>
                        <input
                            className="form-input"
                            placeholder="e.g. India, USA, UK"
                            value={form.location}
                            onChange={(e) => update('location', e.target.value)}
                        />
                    </div>
                    <div className="form-group">
                        <label>🌍 Language</label>
                        <select className="form-select" value={form.language} onChange={(e) => update('language', e.target.value)}>
                            <option value="en">English</option>
                            <option value="hi">Hindi</option>
                            <option value="es">Spanish</option>
                            <option value="fr">French</option>
                            <option value="de">German</option>
                            <option value="pt">Portuguese</option>
                            <option value="ja">Japanese</option>
                            <option value="all">All Languages</option>
                        </select>
                    </div>
                </div>

                <div className="form-row">
                    <div className="form-group">
                        <label>⏰ Recency (hours)</label>
                        <select className="form-select" value={form.recency_hours} onChange={(e) => update('recency_hours', parseInt(e.target.value))}>
                            <option value={6}>Last 6 hours</option>
                            <option value={12}>Last 12 hours</option>
                            <option value={24}>Last 24 hours</option>
                            <option value={48}>Last 48 hours</option>
                            <option value={168}>Last 7 days</option>
                            <option value={720}>Last 30 days</option>
                        </select>
                    </div>
                    <div className="form-group">
                        <label>📊 Min Relevance Score</label>
                        <div className="flex items-center gap-8">
                            <input
                                type="range" min="0" max="100" step="5"
                                value={form.min_relevance_score * 100}
                                onChange={(e) => update('min_relevance_score', parseInt(e.target.value) / 100)}
                                style={{ flex: 1 }}
                            />
                            <span style={{ minWidth: '40px', textAlign: 'right', fontWeight: 600 }}>
                                {Math.round(form.min_relevance_score * 100)}%
                            </span>
                        </div>
                    </div>
                </div>

                <div className="form-row">
                    <div className="form-group">
                        <label className="toggle">
                            <input type="checkbox" checked={form.trending_only} onChange={(e) => update('trending_only', e.target.checked)} />
                            <span className="toggle-track" />
                            <span>🔥 Trending Only</span>
                        </label>
                    </div>
                    <div className="form-group">
                        <label className="toggle">
                            <input type="checkbox" checked={form.ai_variations_enabled} onChange={(e) => update('ai_variations_enabled', e.target.checked)} />
                            <span className="toggle-track" />
                            <span>🤖 AI Text Variations</span>
                        </label>
                    </div>
                </div>

                {/* Post Count */}
                <div className="section-title" style={{ marginTop: '24px' }}>🔢 Post Count & Scheduling</div>

                <div className="form-row">
                    <div className="form-group">
                        <label>Number of Posts</label>
                        <select className="form-select" value={form.target_post_count} onChange={(e) => update('target_post_count', parseInt(e.target.value))}>
                            <option value={10}>10 posts</option>
                            <option value={25}>25 posts</option>
                            <option value={50}>50 posts</option>
                            <option value={100}>100 posts</option>
                            <option value={250}>250 posts</option>
                            <option value={500}>500 posts</option>
                            <option value={1000}>1,000 posts</option>
                            <option value={2500}>2,500 posts</option>
                            <option value={5000}>5,000 posts</option>
                        </select>
                    </div>
                    <div className="form-group">
                        <label>🗑️ Auto-Delete After</label>
                        <div className="form-row">
                            <input
                                className="form-input"
                                type="number"
                                min="1" max="365"
                                value={form.expiry_value}
                                onChange={(e) => update('expiry_value', parseInt(e.target.value))}
                            />
                            <select className="form-select" value={form.expiry_mode} onChange={(e) => update('expiry_mode', e.target.value)}>
                                <option value="days_after_last_post">days after last post</option>
                                <option value="days_after_first_post">days after first post</option>
                                <option value="fixed_date">fixed date</option>
                                <option value="never">never (keep forever)</option>
                            </select>
                        </div>
                    </div>
                </div>

                {/* Submit */}
                {error && (
                    <div style={{ background: 'var(--danger-bg)', border: '1px solid var(--danger)', borderRadius: 'var(--radius-sm)', padding: '12px 16px', color: 'var(--danger)', fontSize: '14px', marginBottom: '16px' }}>
                        ⚠️ {error}
                    </div>
                )}

                <button className="btn btn-primary btn-lg" type="submit" disabled={loading} style={{ marginTop: '8px' }}>
                    {loading ? 'Creating...' : '🚀 Create Campaign'}
                </button>
            </form>
        </div>
    );
}

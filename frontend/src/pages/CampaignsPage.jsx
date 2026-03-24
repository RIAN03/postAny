import { useState, useEffect } from 'react';
import { getCampaigns, startCampaign, cancelCampaign, deleteAllPosts } from '../api';

const STATUS_BADGES = {
    draft: 'badge-draft',
    running: 'badge-running',
    completed: 'badge-connected',
    cancelled: 'badge-disconnected',
    paused: 'badge-draft',
};

export default function CampaignsPage() {
    const [campaigns, setCampaigns] = useState([]);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        loadCampaigns();
    }, []);

    const loadCampaigns = async () => {
        try {
            const res = await getCampaigns();
            setCampaigns(res.data.campaigns || []);
        } catch {
            setCampaigns([]);
        }
        setLoading(false);
    };

    const handleStart = async (id) => {
        try {
            await startCampaign(id);
            loadCampaigns();
        } catch (err) {
            alert('Failed: ' + (err.response?.data?.detail || err.message));
        }
    };

    const handleCancel = async (id) => {
        if (!confirm('Cancel this campaign? Queued posts won\'t be sent, but already posted content will remain until auto-delete.')) return;
        try {
            await cancelCampaign(id);
            loadCampaigns();
        } catch (err) {
            alert('Failed: ' + (err.response?.data?.detail || err.message));
        }
    };

    const handleDeleteAll = async (id) => {
        if (!confirm('Delete ALL posts from this campaign now? This will remove every comment across all platforms immediately. This cannot be undone.')) return;
        try {
            const res = await deleteAllPosts(id);
            alert(res.data.message);
            loadCampaigns();
        } catch (err) {
            alert('Failed: ' + (err.response?.data?.detail || err.message));
        }
    };

    return (
        <div className="fade-in">
            <div className="page-header">
                <h2>Campaigns</h2>
                <p>View and manage your posting campaigns</p>
            </div>

            {loading ? (
                <div className="text-muted pulse" style={{ padding: '40px', textAlign: 'center' }}>Loading campaigns...</div>
            ) : campaigns.length === 0 ? (
                <div className="card" style={{ textAlign: 'center', padding: '60px' }}>
                    <div style={{ fontSize: '48px', marginBottom: '12px' }}>📋</div>
                    <h3>No campaigns yet</h3>
                    <p className="text-muted mt-16">Create your first campaign to start posting across platforms</p>
                </div>
            ) : (
                <div className="table-container">
                    <table>
                        <thead>
                            <tr>
                                <th>Topic</th>
                                <th>Text</th>
                                <th>Posts</th>
                                <th>Status</th>
                                <th>Expiry</th>
                                <th>Created</th>
                                <th>Actions</th>
                            </tr>
                        </thead>
                        <tbody>
                            {campaigns.map(c => (
                                <tr key={c.id}>
                                    <td style={{ fontWeight: 600 }}>🎯 {c.topic}</td>
                                    <td style={{ maxWidth: '200px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                                        {c.original_text}
                                    </td>
                                    <td>
                                        <span style={{ fontWeight: 600 }}>{c.posts_completed}</span>
                                        <span className="text-muted"> / {c.target_post_count}</span>
                                        {c.posts_deleted > 0 && (
                                            <div className="text-sm text-muted">🗑️ {c.posts_deleted} deleted</div>
                                        )}
                                    </td>
                                    <td>
                                        <span className={`badge ${STATUS_BADGES[c.status] || 'badge-draft'}`}>
                                            {c.status}
                                        </span>
                                    </td>
                                    <td className="text-sm">
                                        {c.expiry_mode === 'never' ? '♾️ Never' : `${c.expiry_value} days`}
                                    </td>
                                    <td className="text-sm text-muted">
                                        {new Date(c.created_at).toLocaleDateString()}
                                    </td>
                                    <td>
                                        <div className="flex gap-8">
                                            {c.status === 'draft' && (
                                                <button className="btn btn-sm btn-primary" onClick={() => handleStart(c.id)}>
                                                    ▶️ Start
                                                </button>
                                            )}
                                            {c.status === 'running' && (
                                                <button className="btn btn-sm btn-danger" onClick={() => handleCancel(c.id)}>
                                                    ⏹️ Cancel
                                                </button>
                                            )}
                                            {(c.status === 'completed' || c.status === 'running' || c.status === 'cancelled') && c.posts_completed > 0 && (
                                                <button className="btn btn-sm btn-danger" onClick={() => handleDeleteAll(c.id)} title="Delete all posts from all platforms now">
                                                    🗑️ Delete All Posts
                                                </button>
                                            )}
                                        </div>
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            )}
        </div>
    );
}

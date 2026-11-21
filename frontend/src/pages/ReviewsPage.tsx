import React, { useState, useEffect } from 'react';
import { api } from '../api/client';
import type { DocumentVersion } from '../types';
import { CheckCircle, XCircle, AlertCircle, RefreshCw, FileText } from 'lucide-react';


export const ReviewsPage: React.FC = () => {
  const [reviews, setReviews] = useState<DocumentVersion[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [commentMap, setCommentMap] = useState<Record<string, string>>({});

  const fetchReviews = async () => {
    setLoading(true);
    try {
      const data = await api.getPendingReviews();
      setReviews(data);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchReviews();
  }, []);

  const handleReviewAction = async (versionId: string, status: 'approved' | 'rejected') => {
    try {
      const comments = commentMap[versionId] || '';
      await api.reviewVersion(versionId, status, comments);
      await fetchReviews();
    } catch (err: any) {
      alert(`Review action rejected: ${err.message}`);
    }
  };

  return (
    <div className="p-8 max-w-6xl mx-auto space-y-6">
      <div className="flex items-center justify-between pb-4 border-b border-slate-200">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Document Review Queue</h1>
          <p className="text-xs text-slate-500 mt-1">
            Designated reviewers and compliance officers verify documents before inclusion in RAG vector index.
          </p>
        </div>
        <button
          onClick={fetchReviews}
          className="flex items-center gap-1.5 px-3 py-1.5 border border-slate-300 rounded-lg text-xs font-semibold text-slate-700 hover:bg-slate-50 transition"
        >
          <RefreshCw className="h-3.5 w-3.5" />
          <span>Refresh Queue</span>
        </button>
      </div>

      {error && (
        <div className="p-3 bg-rose-50 border border-rose-200 rounded-lg text-xs text-rose-700 flex items-center gap-2">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <div className="space-y-4">
        {reviews.length === 0 ? (
          <div className="p-12 text-center bg-white border border-slate-200 rounded-xl text-slate-400 text-xs">
            {loading ? 'Loading pending reviews...' : 'No documents currently awaiting review.'}
          </div>
        ) : (
          reviews.map((rev) => (
            <div key={rev.id} className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm space-y-3">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="p-2 bg-indigo-50 text-indigo-600 rounded-lg">
                    <FileText className="h-5 w-5" />
                  </div>
                  <div>
                    <div className="font-semibold text-sm text-slate-800">{rev.file_name}</div>
                    <div className="text-xs text-slate-400">
                      Version {rev.version_number} • {(rev.file_size_bytes / 1024).toFixed(1)} KB • {rev.mime_type}
                    </div>
                  </div>
                </div>
                <div className="text-xs font-mono text-slate-400">
                  Uploaded: {new Date(rev.created_at).toLocaleString()}
                </div>
              </div>

              <div>
                <input
                  type="text"
                  placeholder="Reviewer comments or justification..."
                  value={commentMap[rev.id] || ''}
                  onChange={(e) => setCommentMap({ ...commentMap, [rev.id]: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-200 rounded-lg text-xs focus:ring-2 focus:ring-indigo-500"
                />
              </div>

              <div className="flex justify-end gap-2 pt-2 border-t border-slate-100">
                <button
                  onClick={() => handleReviewAction(rev.id, 'rejected')}
                  className="px-3 py-1.5 border border-rose-300 text-rose-700 hover:bg-rose-50 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition"
                >
                  <XCircle className="h-3.5 w-3.5" />
                  <span>Reject</span>
                </button>
                <button
                  onClick={() => handleReviewAction(rev.id, 'approved')}
                  className="px-3 py-1.5 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-xs font-semibold flex items-center gap-1.5 transition"
                >
                  <CheckCircle className="h-3.5 w-3.5" />
                  <span>Approve & Index</span>
                </button>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
};

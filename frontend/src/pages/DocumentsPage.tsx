import React, { useState, useEffect } from 'react';
import { api } from '../api/client';
import type { DocumentItem } from '../types';
import { useAuth } from '../context/AuthContext';

import { Upload, FileText, CheckCircle, Clock, AlertCircle, RefreshCw } from 'lucide-react';

export const DocumentsPage: React.FC = () => {
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Upload Form states
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [isCompanyWide, setIsCompanyWide] = useState(true);
  const [file, setFile] = useState<File | null>(null);

  const { user } = useAuth();
  const roles = user?.roles || [];
  const canUpload = roles.includes('administrator') || roles.includes('department_manager');

  const fetchDocs = async () => {
    setLoading(true);
    try {
      const data = await api.getDocuments();
      setDocuments(data);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDocs();
  }, []);

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file || !title) return;

    setUploading(true);
    setError(null);
    try {
      const formData = new FormData();
      formData.append('title', title);
      formData.append('description', description);
      formData.append('is_company_wide', String(isCompanyWide));
      formData.append('file', file);

      await api.uploadDocument(formData);
      setTitle('');
      setDescription('');
      setFile(null);
      await fetchDocs();
    } catch (err: any) {
      setError(err.message || 'Upload failed');
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="p-4 sm:p-6 lg:p-8 max-w-6xl mx-auto space-y-5 sm:space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-4 border-b border-slate-200">
        <div>
          <h1 className="text-lg sm:text-xl font-bold text-slate-900">Document Knowledge Library</h1>
          <p className="text-xs text-slate-500 mt-1">
            Access authorized corporate policies, specifications, and departmental documentation.
          </p>
        </div>
        <button
          onClick={fetchDocs}
          className="self-start sm:self-auto flex items-center gap-1.5 px-3 py-1.5 border border-slate-300 rounded-lg text-xs font-semibold text-slate-700 hover:bg-slate-50 transition cursor-pointer"
        >
          <RefreshCw className="h-3.5 w-3.5" />
          <span>Refresh</span>
        </button>
      </div>

      {error && (
        <div className="p-3 bg-rose-50 border border-rose-200 rounded-lg text-xs text-rose-700 flex items-center gap-2">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Upload Box for Managers/Admins */}
      {canUpload && (
        <div className="bg-white border border-slate-200 rounded-xl p-4 sm:p-6 shadow-sm">
          <h2 className="text-sm font-bold text-slate-800 mb-4 flex items-center gap-2">
            <Upload className="h-4 w-4 text-indigo-600" />
            <span>Upload New Document</span>
          </h2>
          <form onSubmit={handleUpload} className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Document Title</label>
              <input
                type="text"
                required
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g. Employee Code of Conduct 2026"
                className="w-full px-3 py-2 border border-slate-300 rounded-lg text-xs focus:ring-2 focus:ring-indigo-500"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">File (PDF, DOCX, TXT, CSV, XLSX)</label>
              <input
                type="file"
                required
                accept=".pdf,.docx,.txt,.csv,.xlsx"
                onChange={(e) => setFile(e.target.files ? e.target.files[0] : null)}
                className="w-full text-xs text-slate-500 file:mr-3 file:py-1.5 file:px-3 file:rounded-lg file:border-0 file:text-xs file:font-semibold file:bg-indigo-50 file:text-indigo-700 hover:file:bg-indigo-100"
              />
            </div>

            <div className="md:col-span-2">
              <label className="block text-xs font-semibold text-slate-700 mb-1">Description (Optional)</label>
              <input
                type="text"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Brief summary of document content and purpose"
                className="w-full px-3 py-2 border border-slate-300 rounded-lg text-xs focus:ring-2 focus:ring-indigo-500"
              />
            </div>

            <div className="md:col-span-2 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div className="flex items-center gap-2">
                <input
                  type="checkbox"
                  id="isCompanyWide"
                  checked={isCompanyWide}
                  onChange={(e) => setIsCompanyWide(e.target.checked)}
                  className="rounded border-slate-300 text-indigo-600"
                />
                <label htmlFor="isCompanyWide" className="text-xs text-slate-700 font-medium">
                  Company-wide access (visible across all departments upon approval)
                </label>
              </div>

              <button
                type="submit"
                disabled={uploading || !file || !title}
                className="w-full sm:w-auto px-4 py-2 bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white rounded-lg text-xs font-semibold transition cursor-pointer"
              >
                {uploading ? 'Uploading & Processing...' : 'Upload Document'}
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Mobile Card List */}
      <div className="md:hidden space-y-3">
        {documents.length === 0 ? (
          <div className="bg-white border border-slate-200 rounded-xl p-8 text-center text-xs text-slate-400">
            {loading ? 'Loading documents...' : 'No accessible documents found.'}
          </div>
        ) : (
          documents.map((d) => (
            <div key={d.id} className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm space-y-2.5">
              <div className="flex items-start justify-between gap-2">
                <div className="flex items-start gap-2 min-w-0">
                  <FileText className="h-4 w-4 text-slate-400 shrink-0 mt-0.5" />
                  <div className="min-w-0">
                    <div className="font-semibold text-xs text-slate-800 break-words">{d.title}</div>
                    {d.description && <div className="text-[11px] text-slate-400 mt-0.5 break-words">{d.description}</div>}
                  </div>
                </div>
                <span className="font-mono text-[11px] text-slate-500 shrink-0">v{d.latest_version || 1}</span>
              </div>
              <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-slate-100 text-[10px]">
                <div className="flex flex-wrap items-center gap-1.5">
                  <span className={`px-2 py-0.5 rounded font-medium ${d.is_company_wide ? 'bg-blue-50 text-blue-700' : 'bg-slate-100 text-slate-700'}`}>
                    {d.is_company_wide ? 'Company-wide' : d.department_name || 'Department-scoped'}
                  </span>
                  <span
                    className={`inline-flex items-center gap-1 px-2 py-0.5 rounded font-semibold ${
                      d.status === 'approved'
                        ? 'bg-emerald-50 text-emerald-700'
                        : d.status === 'pending_review'
                        ? 'bg-amber-50 text-amber-700'
                        : 'bg-rose-50 text-rose-700'
                    }`}
                  >
                    {d.status === 'approved' && <CheckCircle className="h-3 w-3" />}
                    {d.status === 'pending_review' && <Clock className="h-3 w-3" />}
                    <span className="capitalize">{d.status?.replace('_', ' ') || 'Unknown'}</span>
                  </span>
                </div>
                <span className="text-slate-400 font-mono">{new Date(d.created_at).toLocaleDateString()}</span>
              </div>
            </div>
          ))
        )}
      </div>

      {/* Tablet & Laptop Table */}
      <div className="hidden md:block bg-white border border-slate-200 rounded-xl overflow-hidden shadow-sm">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-600 border-b border-slate-200 uppercase font-semibold text-[10px] tracking-wider">
              <tr>
                <th className="px-4 py-3">Document</th>
                <th className="px-4 py-3">Scope</th>
                <th className="px-4 py-3">Latest Version</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Date</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {documents.length === 0 ? (
                <tr>
                  <td colSpan={5} className="px-4 py-8 text-center text-slate-400">
                    {loading ? 'Loading documents...' : 'No accessible documents found.'}
                  </td>
                </tr>
              ) : (
                documents.map((d) => (
                  <tr key={d.id} className="hover:bg-slate-50 transition">
                    <td className="px-4 py-3">
                      <div className="font-semibold text-slate-800 flex items-center gap-2">
                        <FileText className="h-4 w-4 text-slate-400 shrink-0" />
                        <span>{d.title}</span>
                      </div>
                      {d.description && <div className="text-[11px] text-slate-400 mt-0.5">{d.description}</div>}
                    </td>
                    <td className="px-4 py-3 whitespace-nowrap">
                      <span className={`px-2 py-0.5 rounded text-[10px] font-medium ${d.is_company_wide ? 'bg-blue-50 text-blue-700' : 'bg-slate-100 text-slate-700'}`}>
                        {d.is_company_wide ? 'Company-wide' : d.department_name || 'Department-scoped'}
                      </span>
                    </td>
                    <td className="px-4 py-3 font-mono text-slate-600 whitespace-nowrap">v{d.latest_version || 1}</td>
                    <td className="px-4 py-3 whitespace-nowrap">
                      <span
                        className={`inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-semibold ${
                          d.status === 'approved'
                            ? 'bg-emerald-50 text-emerald-700'
                            : d.status === 'pending_review'
                            ? 'bg-amber-50 text-amber-700'
                            : 'bg-rose-50 text-rose-700'
                        }`}
                      >
                        {d.status === 'approved' && <CheckCircle className="h-3 w-3" />}
                        {d.status === 'pending_review' && <Clock className="h-3 w-3" />}
                        <span className="capitalize">{d.status?.replace('_', ' ') || 'Unknown'}</span>
                      </span>
                    </td>
                    <td className="px-4 py-3 text-slate-400 font-mono text-[11px] whitespace-nowrap">
                      {new Date(d.created_at).toLocaleDateString()}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

import React, { useState, useEffect } from 'react';
import { api } from '../api/client';
import type { AuditLogItem } from '../types';
import { RefreshCw } from 'lucide-react';

export const AuditLogsPage: React.FC = () => {
  const [logs, setLogs] = useState<AuditLogItem[]>([]);
  const [, setLoading] = useState(true);


  const fetchLogs = async () => {
    setLoading(true);
    try {
      const data = await api.getAuditLogs();
      setLogs(data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchLogs();
  }, []);

  return (
    <div className="p-4 sm:p-6 lg:p-8 max-w-6xl mx-auto space-y-5 sm:space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-4 border-b border-slate-200">
        <div>
          <h1 className="text-lg sm:text-xl font-bold text-slate-900">Security Audit Logs</h1>
          <p className="text-xs text-slate-500 mt-1">
            Immutable administrative records of authentication, uploads, review decisions, and access changes.
          </p>
        </div>
        <button
          onClick={fetchLogs}
          className="self-start sm:self-auto flex items-center gap-1.5 px-3 py-1.5 border border-slate-300 rounded-lg text-xs font-semibold text-slate-700 hover:bg-slate-50 transition cursor-pointer"
        >
          <RefreshCw className="h-3.5 w-3.5" />
          <span>Refresh</span>
        </button>
      </div>

      {/* Mobile Cards */}
      <div className="md:hidden space-y-3">
        {logs.map((log) => (
          <div key={log.id} className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm space-y-1.5 font-mono text-[11px]">
            <div className="flex items-center justify-between gap-2">
              <span className="font-semibold text-indigo-700">{log.action}</span>
              <span className="text-[10px] text-slate-400">{new Date(log.created_at).toLocaleString()}</span>
            </div>
            <div className="text-slate-600">
              {log.target_type}: {log.target_id?.slice(0, 8) || 'N/A'}
            </div>
            {log.details && <div className="text-slate-500 break-words pt-1 border-t border-slate-100">{log.details}</div>}
          </div>
        ))}
      </div>

      {/* Tablet & Laptop Table */}
      <div className="hidden md:block bg-white border border-slate-200 rounded-xl overflow-hidden shadow-sm">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-600 border-b border-slate-200 uppercase font-semibold text-[10px] tracking-wider">
              <tr>
                <th className="px-4 py-3">Timestamp</th>
                <th className="px-4 py-3">Action</th>
                <th className="px-4 py-3">Target</th>
                <th className="px-4 py-3">Details</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 font-mono text-[11px]">
              {logs.map((log) => (
                <tr key={log.id} className="hover:bg-slate-50 transition">
                  <td className="px-4 py-3 text-slate-500 whitespace-nowrap">{new Date(log.created_at).toLocaleString()}</td>
                  <td className="px-4 py-3 font-semibold text-indigo-700 whitespace-nowrap">{log.action}</td>
                  <td className="px-4 py-3 text-slate-600 whitespace-nowrap">
                    {log.target_type}: {log.target_id?.slice(0, 8) || 'N/A'}
                  </td>
                  <td className="px-4 py-3 text-slate-500 truncate max-w-xs">{log.details || '-'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

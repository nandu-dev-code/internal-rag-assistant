import React, { useState, useEffect } from 'react';
import { api } from '../api/client';
import { useAuth } from '../context/AuthContext';
import type { PendingRegistration } from '../types';
import { AlertCircle, CheckCircle2, XCircle, Clock, UserCheck } from 'lucide-react';

const ASSIGNABLE_ROLES = ['employee', 'department_manager', 'reviewer', 'administrator'];

export const RegistrationsPage: React.FC = () => {
  const { user } = useAuth();
  const [items, setItems] = useState<PendingRegistration[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedRoles, setSelectedRoles] = useState<Record<string, string>>({});
  const [busyId, setBusyId] = useState<string | null>(null);

  const roles = user?.roles || [];
  const isAdmin = roles.includes('administrator');
  const isHr =
    roles.includes('department_manager') &&
    (user?.department_name || '').trim().toLowerCase() === 'human resources';

  const fetchPending = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.getPendingRegistrations();
      setItems(data);
      const roleDefaults: Record<string, string> = {};
      for (const item of data) {
        roleDefaults[item.id] = item.requested_role || 'employee';
      }
      setSelectedRoles(roleDefaults);
    } catch (err: any) {
      setError(err.message || 'Failed to load registration queue');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchPending();
  }, []);

  const handleHrApprove = async (item: PendingRegistration) => {
    setBusyId(item.id);
    try {
      await api.hrApproveRegistration(item.id, 'Approved by HR');
      await fetchPending();
    } catch (err: any) {
      alert(`HR approval failed: ${err.message}`);
    } finally {
      setBusyId(null);
    }
  };

  const handleAdminApprove = async (item: PendingRegistration) => {
    setBusyId(item.id);
    const chosenRole = selectedRoles[item.id] || item.requested_role || 'employee';
    try {
      await api.adminApproveRegistration(item.id, [chosenRole], 'Final approval by Admin');
      await fetchPending();
    } catch (err: any) {
      alert(`Admin approval failed: ${err.message}`);
    } finally {
      setBusyId(null);
    }
  };

  const handleReject = async (item: PendingRegistration) => {
    const reason = window.prompt(`Optional rejection reason for ${item.full_name}:`, '') ?? undefined;
    setBusyId(item.id);
    try {
      await api.rejectRegistration(item.id, reason || undefined);
      await fetchPending();
    } catch (err: any) {
      alert(`Rejection failed: ${err.message}`);
    } finally {
      setBusyId(null);
    }
  };

  const renderStatusBadge = (status: string) => {
    if (status === 'pending_hr') {
      return (
        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-amber-50 text-amber-700 font-semibold text-[10px] border border-amber-200">
          <Clock className="h-3 w-3" />
          Pending HR Approval
        </span>
      );
    }
    if (status === 'pending_admin') {
      return (
        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-indigo-50 text-indigo-700 font-semibold text-[10px] border border-indigo-200">
          <UserCheck className="h-3 w-3" />
          HR Approved · Pending Admin
        </span>
      );
    }
    return (
      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-rose-50 text-rose-700 font-semibold text-[10px] border border-rose-200">
        <XCircle className="h-3 w-3" />
        Rejected
      </span>
    );
  };

  return (
    <div className="p-4 sm:p-6 lg:p-8 max-w-6xl mx-auto space-y-5 sm:space-y-6">
      <div className="pb-4 border-b border-slate-200">
        <h1 className="text-lg sm:text-xl font-bold text-slate-900">Employee Registration Approvals</h1>
        <p className="text-xs text-slate-500 mt-1">
          Two-stage onboarding: HR approves new employee requests first, then an Administrator grants final activation &amp; role access.
        </p>
      </div>

      {error && (
        <div className="p-3 bg-rose-50 border border-rose-200 rounded-lg text-xs text-rose-700 flex items-center gap-2">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {loading ? (
        <div className="text-xs text-slate-500">Loading registration requests...</div>
      ) : items.length === 0 ? (
        <div className="bg-white border border-slate-200 rounded-xl p-8 text-center text-xs text-slate-500">
          No pending or rejected registration requests.
        </div>
      ) : (
        <>
          {/* Mobile Cards */}
          <div className="md:hidden space-y-3">
            {items.map((item) => {
              const isBusy = busyId === item.id;
              return (
                <div key={item.id} className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm space-y-3">
                  <div className="flex items-start justify-between gap-2">
                    <div className="min-w-0">
                      <div className="font-semibold text-xs text-slate-800 break-words">{item.full_name}</div>
                      <div className="text-slate-400 font-mono text-[11px] break-all">{item.email}</div>
                    </div>
                    <div className="shrink-0">{renderStatusBadge(item.approval_status)}</div>
                  </div>
                  {item.rejection_reason && (
                    <div className="text-[11px] text-rose-600">Reason: {item.rejection_reason}</div>
                  )}
                  <div className="flex flex-wrap items-center justify-between gap-2 text-xs pt-2 border-t border-slate-100">
                    <span className="text-slate-600">{item.department_name || 'Unassigned'}</span>
                    {isAdmin && item.approval_status === 'pending_admin' ? (
                      <select
                        value={selectedRoles[item.id] || item.requested_role || 'employee'}
                        onChange={(e) => setSelectedRoles({ ...selectedRoles, [item.id]: e.target.value })}
                        className="px-2 py-1 border border-slate-300 rounded bg-white text-[11px] font-mono"
                      >
                        {ASSIGNABLE_ROLES.map((r) => (
                          <option key={r} value={r}>
                            {r}
                          </option>
                        ))}
                      </select>
                    ) : (
                      <span className="px-2 py-0.5 rounded bg-slate-100 text-slate-700 font-mono text-[11px]">
                        {item.requested_role || 'employee'}
                      </span>
                    )}
                  </div>
                  <div className="flex flex-wrap gap-2 pt-2 border-t border-slate-100">
                    {isHr && item.approval_status === 'pending_hr' && (
                      <button
                        disabled={isBusy}
                        onClick={() => handleHrApprove(item)}
                        className="flex-1 justify-center inline-flex items-center gap-1 px-3 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold disabled:opacity-50 cursor-pointer"
                      >
                        <CheckCircle2 className="h-3.5 w-3.5" />
                        HR Approve
                      </button>
                    )}
                    {isAdmin && item.approval_status === 'pending_admin' && (
                      <button
                        disabled={isBusy}
                        onClick={() => handleAdminApprove(item)}
                        className="flex-1 justify-center inline-flex items-center gap-1 px-3 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold disabled:opacity-50 cursor-pointer"
                      >
                        <CheckCircle2 className="h-3.5 w-3.5" />
                        Admin Activate
                      </button>
                    )}
                    {((isHr && item.approval_status === 'pending_hr') ||
                      (isAdmin &&
                        (item.approval_status === 'pending_hr' ||
                          item.approval_status === 'pending_admin'))) && (
                      <button
                        disabled={isBusy}
                        onClick={() => handleReject(item)}
                        className="flex-1 justify-center inline-flex items-center gap-1 px-3 py-2 rounded-lg bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 text-xs font-semibold disabled:opacity-50 cursor-pointer"
                      >
                        <XCircle className="h-3.5 w-3.5" />
                        Reject
                      </button>
                    )}
                    {isAdmin && item.approval_status === 'pending_hr' && !isHr && (
                      <span className="text-[11px] text-slate-400">Awaiting HR first</span>
                    )}
                  </div>
                </div>
              );
            })}
          </div>

          {/* Tablet & Laptop Table */}
          <div className="hidden md:block bg-white border border-slate-200 rounded-xl overflow-hidden shadow-sm">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 text-slate-600 border-b border-slate-200 uppercase font-semibold text-[10px] tracking-wider">
                  <tr>
                    <th className="px-4 py-3">Applicant</th>
                    <th className="px-4 py-3">Department</th>
                    <th className="px-4 py-3">Requested Role</th>
                    <th className="px-4 py-3">Approval Stage</th>
                    <th className="px-4 py-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {items.map((item) => {
                    const isBusy = busyId === item.id;
                    return (
                      <tr key={item.id} className="hover:bg-slate-50 transition">
                        <td className="px-4 py-3">
                          <div className="font-semibold text-slate-800">{item.full_name}</div>
                          <div className="text-slate-400 font-mono text-[11px]">{item.email}</div>
                          {item.rejection_reason && (
                            <div className="text-[11px] text-rose-600 mt-0.5">Reason: {item.rejection_reason}</div>
                          )}
                        </td>
                        <td className="px-4 py-3 text-slate-600 whitespace-nowrap">{item.department_name || 'Unassigned'}</td>
                        <td className="px-4 py-3 whitespace-nowrap">
                          {isAdmin && item.approval_status === 'pending_admin' ? (
                            <select
                              value={selectedRoles[item.id] || item.requested_role || 'employee'}
                              onChange={(e) => setSelectedRoles({ ...selectedRoles, [item.id]: e.target.value })}
                              className="px-2 py-1 border border-slate-300 rounded bg-white text-[11px] font-mono"
                            >
                              {ASSIGNABLE_ROLES.map((r) => (
                                <option key={r} value={r}>
                                  {r}
                                </option>
                              ))}
                            </select>
                          ) : (
                            <span className="px-2 py-0.5 rounded bg-slate-100 text-slate-700 font-mono text-[11px]">
                              {item.requested_role || 'employee'}
                            </span>
                          )}
                        </td>
                        <td className="px-4 py-3 whitespace-nowrap">{renderStatusBadge(item.approval_status)}</td>
                        <td className="px-4 py-3 text-right whitespace-nowrap">
                          <div className="inline-flex items-center gap-2">
                            {isHr && item.approval_status === 'pending_hr' && (
                              <button
                                disabled={isBusy}
                                onClick={() => handleHrApprove(item)}
                                className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-emerald-600 hover:bg-emerald-700 text-white text-[11px] font-semibold disabled:opacity-50 cursor-pointer"
                              >
                                <CheckCircle2 className="h-3.5 w-3.5" />
                                HR Approve
                              </button>
                            )}
                            {isAdmin && item.approval_status === 'pending_admin' && (
                              <button
                                disabled={isBusy}
                                onClick={() => handleAdminApprove(item)}
                                className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-indigo-600 hover:bg-indigo-700 text-white text-[11px] font-semibold disabled:opacity-50 cursor-pointer"
                              >
                                <CheckCircle2 className="h-3.5 w-3.5" />
                                Admin Activate
                              </button>
                            )}
                            {((isHr && item.approval_status === 'pending_hr') ||
                              (isAdmin &&
                                (item.approval_status === 'pending_hr' ||
                                  item.approval_status === 'pending_admin'))) && (
                              <button
                                disabled={isBusy}
                                onClick={() => handleReject(item)}
                                className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 text-[11px] font-semibold disabled:opacity-50 cursor-pointer"
                              >
                                <XCircle className="h-3.5 w-3.5" />
                                Reject
                              </button>
                            )}
                            {isAdmin && item.approval_status === 'pending_hr' && !isHr && (
                              <span className="text-[11px] text-slate-400">Awaiting HR first</span>
                            )}
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  );
};

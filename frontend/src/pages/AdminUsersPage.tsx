import React, { useState, useEffect } from 'react';
import { api } from '../api/client';
import type { User } from '../types';
import { AlertCircle } from 'lucide-react';

export const AdminUsersPage: React.FC = () => {
  const [users, setUsers] = useState<User[]>([]);
  const [, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);


  const fetchUsers = async () => {
    setLoading(true);
    try {
      const data = await api.getUsers();
      setUsers(data);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchUsers();
  }, []);

  const handleToggleRole = async (targetUser: User, roleToToggle: string) => {
    const hasRole = targetUser.roles.includes(roleToToggle);
    const updatedRoles = hasRole
      ? targetUser.roles.filter((r) => r !== roleToToggle)
      : [...targetUser.roles, roleToToggle];

    try {
      await api.updateUserPermissions(targetUser.id, updatedRoles, targetUser.is_active);
      await fetchUsers();
    } catch (err: any) {
      alert(`Permission update failed: ${err.message}`);
    }
  };

  return (
    <div className="p-4 sm:p-6 lg:p-8 max-w-6xl mx-auto space-y-5 sm:space-y-6">
      <div className="pb-4 border-b border-slate-200">
        <h1 className="text-lg sm:text-xl font-bold text-slate-900">User &amp; Permission Management</h1>
        <p className="text-xs text-slate-500 mt-1">
          Assign role-based access controls across employee accounts and departments.
        </p>
      </div>

      {error && (
        <div className="p-3 bg-rose-50 border border-rose-200 rounded-lg text-xs text-rose-700 flex items-center gap-2">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Mobile Cards */}
      <div className="md:hidden space-y-3">
        {users.map((u) => (
          <div key={u.id} className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm space-y-3">
            <div className="flex items-start justify-between gap-2">
              <div className="min-w-0">
                <div className="font-semibold text-xs text-slate-800 break-words">{u.full_name}</div>
                <div className="text-slate-400 font-mono text-[11px] break-all">{u.email}</div>
                <div className="text-[11px] text-slate-500 mt-0.5">{u.department_name || 'Unassigned'}</div>
              </div>
              <div className="flex flex-col items-end gap-1 shrink-0">
                <span
                  className={`px-2 py-0.5 rounded text-[10px] font-semibold ${
                    u.is_active ? 'bg-emerald-50 text-emerald-700' : 'bg-rose-50 text-rose-700'
                  }`}
                >
                  {u.is_active ? 'Active' : 'Disabled'}
                </span>
                {u.approval_status && u.approval_status !== 'approved' && (
                  <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-amber-50 text-amber-700">
                    {u.approval_status}
                  </span>
                )}
              </div>
            </div>
            <div className="pt-2 border-t border-slate-100">
              <div className="text-[10px] font-semibold uppercase text-slate-500 mb-1.5">Assigned Roles</div>
              <div className="flex flex-wrap gap-1.5">
                {['employee', 'department_manager', 'reviewer', 'administrator'].map((r) => {
                  const active = u.roles.includes(r);
                  return (
                    <button
                      key={r}
                      onClick={() => handleToggleRole(u, r)}
                      className={`px-2.5 py-1 rounded text-[10px] font-medium border transition cursor-pointer ${
                        active
                          ? 'bg-indigo-50 border-indigo-200 text-indigo-700'
                          : 'bg-slate-50 border-slate-200 text-slate-400 hover:bg-slate-100'
                      }`}
                    >
                      {r}
                    </button>
                  );
                })}
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Tablet & Laptop Table */}
      <div className="hidden md:block bg-white border border-slate-200 rounded-xl overflow-hidden shadow-sm">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-600 border-b border-slate-200 uppercase font-semibold text-[10px] tracking-wider">
              <tr>
                <th className="px-4 py-3">Employee</th>
                <th className="px-4 py-3">Department</th>
                <th className="px-4 py-3">Assigned Roles</th>
                <th className="px-4 py-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {users.map((u) => (
                <tr key={u.id} className="hover:bg-slate-50 transition">
                  <td className="px-4 py-3">
                    <div className="font-semibold text-slate-800">{u.full_name}</div>
                    <div className="text-slate-400 font-mono text-[11px]">{u.email}</div>
                  </td>
                  <td className="px-4 py-3 text-slate-600 whitespace-nowrap">{u.department_name || 'Unassigned'}</td>
                  <td className="px-4 py-3">
                    <div className="flex flex-wrap gap-1.5">
                      {['employee', 'department_manager', 'reviewer', 'administrator'].map((r) => {
                        const active = u.roles.includes(r);
                        return (
                          <button
                            key={r}
                            onClick={() => handleToggleRole(u, r)}
                            className={`px-2 py-0.5 rounded text-[10px] font-medium border transition cursor-pointer ${
                              active
                                ? 'bg-indigo-50 border-indigo-200 text-indigo-700'
                                : 'bg-slate-50 border-slate-200 text-slate-400 hover:bg-slate-100'
                            }`}
                          >
                            {r}
                          </button>
                        );
                      })}
                    </div>
                  </td>
                  <td className="px-4 py-3 whitespace-nowrap">
                    <div className="flex flex-wrap gap-1.5 items-center">
                      <span
                        className={`px-2 py-0.5 rounded text-[10px] font-semibold ${
                          u.is_active ? 'bg-emerald-50 text-emerald-700' : 'bg-rose-50 text-rose-700'
                        }`}
                      >
                        {u.is_active ? 'Active' : 'Disabled'}
                      </span>
                      {u.approval_status && u.approval_status !== 'approved' && (
                        <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-amber-50 text-amber-700">
                          {u.approval_status}
                        </span>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

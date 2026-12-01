import React from 'react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { MessageSquare, FileText, CheckSquare, Users, Shield, LogOut, Building, UserCheck } from 'lucide-react';

export const Layout: React.FC = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  const roles = user?.roles || [];
  const isAdmin = roles.includes('administrator');
  const isReviewer = roles.includes('reviewer') || isAdmin;
  const isHrManager =
    roles.includes('department_manager') &&
    (user?.department_name || '').trim().toLowerCase() === 'human resources';
  const canApproveRegistrations = isAdmin || isHrManager;


  return (
    <div className="flex h-screen bg-slate-50 text-slate-900">
      {/* Sidebar Navigation */}
      <aside className="w-64 bg-slate-900 text-slate-100 flex flex-col justify-between p-4">
        <div>
          <div className="flex items-center gap-3 px-2 py-4 border-b border-slate-800">
            <Building className="h-6 w-6 text-indigo-400" />
            <div>
              <div className="font-semibold text-sm leading-tight">Company AI</div>
              <div className="text-xs text-slate-400">Knowledge Assistant</div>
            </div>
          </div>

          <nav className="mt-6 space-y-1">
            <NavLink
              to="/"
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition ${
                  isActive ? 'bg-indigo-600 text-white' : 'text-slate-300 hover:bg-slate-800'
                }`
              }
            >
              <MessageSquare className="h-4 w-4" />
              AI Assistant Chat
            </NavLink>

            <NavLink
              to="/documents"
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition ${
                  isActive ? 'bg-indigo-600 text-white' : 'text-slate-300 hover:bg-slate-800'
                }`
              }
            >
              <FileText className="h-4 w-4" />
              Document Library
            </NavLink>

            {isReviewer && (
              <NavLink
                to="/reviews"
                className={({ isActive }) =>
                  `flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition ${
                    isActive ? 'bg-indigo-600 text-white' : 'text-slate-300 hover:bg-slate-800'
                  }`
                }
              >
                <CheckSquare className="h-4 w-4" />
                Review Queue
              </NavLink>
            )}

            {canApproveRegistrations && (
              <NavLink
                to="/registrations"
                className={({ isActive }) =>
                  `flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition ${
                    isActive ? 'bg-indigo-600 text-white' : 'text-slate-300 hover:bg-slate-800'
                  }`
                }
              >
                <UserCheck className="h-4 w-4" />
                User Approvals
              </NavLink>
            )}

            {isAdmin && (
              <>
                <div className="pt-4 pb-2 px-3 text-xs font-semibold uppercase tracking-wider text-slate-400">
                  Administration
                </div>
                <NavLink
                  to="/admin/users"
                  className={({ isActive }) =>
                    `flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition ${
                      isActive ? 'bg-indigo-600 text-white' : 'text-slate-300 hover:bg-slate-800'
                    }`
                  }
                >
                  <Users className="h-4 w-4" />
                  Users & Access
                </NavLink>

                <NavLink
                  to="/admin/audit"
                  className={({ isActive }) =>
                    `flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition ${
                      isActive ? 'bg-indigo-600 text-white' : 'text-slate-300 hover:bg-slate-800'
                    }`
                  }
                >
                  <Shield className="h-4 w-4" />
                  Audit Logs
                </NavLink>
              </>
            )}
          </nav>
        </div>

        {/* User Card */}
        <div className="pt-4 border-t border-slate-800">
          <div className="px-2 py-2">
            <div className="font-medium text-sm truncate">{user?.full_name}</div>
            <div className="text-xs text-slate-400 truncate">{user?.email}</div>
            <div className="mt-1 flex flex-wrap gap-1">
              {roles.map((r) => (
                <span key={r} className="px-1.5 py-0.5 text-[10px] bg-slate-800 text-indigo-300 rounded font-mono">
                  {r}
                </span>
              ))}
            </div>
          </div>
          <button
            onClick={handleLogout}
            className="w-full mt-3 flex items-center justify-center gap-2 px-3 py-2 rounded-lg text-sm font-medium text-rose-300 hover:bg-rose-950/40 transition"
          >
            <LogOut className="h-4 w-4" />
            Sign Out
          </button>
        </div>
      </aside>

      {/* Main Content Area */}
      <main className="flex-1 overflow-y-auto">
        <Outlet />
      </main>
    </div>
  );
};

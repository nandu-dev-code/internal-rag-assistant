import React, { useState } from 'react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import {
  MessageSquare,
  FileText,
  CheckSquare,
  Users,
  Shield,
  LogOut,
  Building,
  UserCheck,
  Menu,
  X,
} from 'lucide-react';

export const Layout: React.FC = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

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

  const navLinkClass = ({ isActive }: { isActive: boolean }) =>
    `flex items-center gap-3 px-3 py-2.5 lg:py-2 rounded-lg text-sm font-medium transition ${
      isActive ? 'bg-indigo-600 text-white' : 'text-slate-300 hover:bg-slate-800'
    }`;

  const closeMenu = () => setMobileMenuOpen(false);

  return (
    <div className="flex flex-col lg:flex-row h-dvh bg-slate-50 text-slate-900 overflow-hidden">
      {/* Mobile & Tablet Top Bar */}
      <header className="lg:hidden flex items-center justify-between px-4 py-3 bg-slate-900 text-slate-100 border-b border-slate-800 shrink-0">
        <div className="flex items-center gap-2.5 min-w-0">
          <button
            type="button"
            onClick={() => setMobileMenuOpen(true)}
            aria-label="Open navigation menu"
            className="p-1.5 -ml-1.5 rounded-lg text-slate-300 hover:bg-slate-800 hover:text-white transition"
          >
            <Menu className="h-5 w-5" />
          </button>
          <Building className="h-5 w-5 text-indigo-400 shrink-0" />
          <div className="truncate">
            <span className="font-semibold text-sm">Company AI</span>
            <span className="hidden sm:inline text-xs text-slate-400 ml-2">Knowledge Assistant</span>
          </div>
        </div>
        <div className="flex items-center gap-2 shrink-0">
          {roles[0] && (
            <span className="px-2 py-0.5 text-[10px] bg-slate-800 text-indigo-300 rounded font-mono">
              {roles[0]}
            </span>
          )}
        </div>
      </header>

      {/* Mobile & Tablet Backdrop */}
      {mobileMenuOpen && (
        <div
          onClick={closeMenu}
          className="fixed inset-0 z-40 bg-slate-950/50 backdrop-blur-[1px] lg:hidden"
        />
      )}

      {/* Sidebar Navigation (Drawer on mobile/tablet, pinned on laptop/desktop) */}
      <aside
        className={`fixed inset-y-0 left-0 z-50 w-72 sm:w-64 bg-slate-900 text-slate-100 flex flex-col justify-between p-4 transform transition-transform duration-200 ease-out lg:static lg:translate-x-0 lg:shrink-0 ${
          mobileMenuOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="overflow-y-auto">
          <div className="flex items-center justify-between px-2 py-3 lg:py-4 border-b border-slate-800">
            <div className="flex items-center gap-3">
              <Building className="h-6 w-6 text-indigo-400 shrink-0" />
              <div>
                <div className="font-semibold text-sm leading-tight">Company AI</div>
                <div className="text-xs text-slate-400">Knowledge Assistant</div>
              </div>
            </div>
            <button
              type="button"
              onClick={closeMenu}
              aria-label="Close navigation menu"
              className="lg:hidden p-1 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800"
            >
              <X className="h-5 w-5" />
            </button>
          </div>

          <nav className="mt-5 space-y-1">
            <NavLink to="/" end className={navLinkClass} onClick={closeMenu}>
              <MessageSquare className="h-4 w-4 shrink-0" />
              AI Assistant Chat
            </NavLink>

            <NavLink to="/documents" className={navLinkClass} onClick={closeMenu}>
              <FileText className="h-4 w-4 shrink-0" />
              Document Library
            </NavLink>

            {isReviewer && (
              <NavLink to="/reviews" className={navLinkClass} onClick={closeMenu}>
                <CheckSquare className="h-4 w-4 shrink-0" />
                Review Queue
              </NavLink>
            )}

            {canApproveRegistrations && (
              <NavLink to="/registrations" className={navLinkClass} onClick={closeMenu}>
                <UserCheck className="h-4 w-4 shrink-0" />
                User Approvals
              </NavLink>
            )}

            {isAdmin && (
              <>
                <div className="pt-4 pb-2 px-3 text-xs font-semibold uppercase tracking-wider text-slate-400">
                  Administration
                </div>
                <NavLink to="/admin/users" className={navLinkClass} onClick={closeMenu}>
                  <Users className="h-4 w-4 shrink-0" />
                  Users &amp; Access
                </NavLink>

                <NavLink to="/admin/audit" className={navLinkClass} onClick={closeMenu}>
                  <Shield className="h-4 w-4 shrink-0" />
                  Audit Logs
                </NavLink>
              </>
            )}
          </nav>
        </div>

        {/* User Card */}
        <div className="pt-4 border-t border-slate-800 shrink-0">
          <div className="px-2 py-2">
            <div className="font-medium text-sm truncate">{user?.full_name}</div>
            <div className="text-xs text-slate-400 truncate">{user?.email}</div>
            <div className="mt-1.5 flex flex-wrap gap-1">
              {roles.map((r) => (
                <span key={r} className="px-1.5 py-0.5 text-[10px] bg-slate-800 text-indigo-300 rounded font-mono">
                  {r}
                </span>
              ))}
            </div>
          </div>
          <button
            onClick={handleLogout}
            className="w-full mt-3 flex items-center justify-center gap-2 px-3 py-2 rounded-lg text-sm font-medium text-rose-300 hover:bg-rose-950/40 transition cursor-pointer"
          >
            <LogOut className="h-4 w-4" />
            Sign Out
          </button>
        </div>
      </aside>

      {/* Main Content Area */}
      <main className="flex-1 min-w-0 min-h-0 overflow-y-auto">
        <Outlet />
      </main>
    </div>
  );
};

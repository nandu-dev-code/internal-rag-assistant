import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Lock, Mail, AlertCircle, Building, ShieldCheck, UserPlus } from 'lucide-react';

const ROLE_OPTIONS = [
  { value: 'employee', label: 'Employee' },
  { value: 'department_manager', label: 'Department Manager (incl. HR)' },
  { value: 'reviewer', label: 'Designated Reviewer' },
  { value: 'administrator', label: 'Administrator' },
];

export const LoginPage: React.FC = () => {
  const [email, setEmail] = useState('employee@company.internal');
  const [password, setPassword] = useState('EmployeePass123!');
  const [role, setRole] = useState('employee');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const { login } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      await login(email, password, role);
      navigate('/');
    } catch (err: any) {
      setError(err.message || 'Login failed');
    } finally {
      setLoading(false);
    }
  };

  const setDemoCredentials = (roleEmail: string, rolePass: string, selectedRole: string) => {
    setEmail(roleEmail);
    setPassword(rolePass);
    setRole(selectedRole);
    setError(null);
  };

  return (
    <div className="min-h-dvh bg-slate-100 flex flex-col justify-center items-center p-4">
      <div className="max-w-md w-full bg-white rounded-xl shadow-sm border border-slate-200 p-5 sm:p-8">
        <div className="flex flex-col items-center mb-6 text-center">
          <div className="p-3 bg-indigo-50 rounded-full text-indigo-600 mb-2">
            <Building className="h-8 w-8" />
          </div>
          <h1 className="text-lg sm:text-xl font-bold text-slate-900">Internal AI Knowledge Assistant</h1>
          <p className="text-xs sm:text-sm text-slate-500 mt-1">Sign in with your role &amp; corporate credentials</p>
        </div>

        {error && (
          <div className="mb-4 p-3 bg-rose-50 border border-rose-200 rounded-lg flex items-center gap-2 text-sm text-rose-700">
            <AlertCircle className="h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1">
              Sign In As Role
            </label>
            <div className="relative">
              <ShieldCheck className="h-4 w-4 absolute left-3 top-3 text-slate-400" />
              <select
                value={role}
                onChange={(e) => setRole(e.target.value)}
                className="w-full pl-9 pr-3 py-2 border border-slate-300 rounded-lg text-sm bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
              >
                {ROLE_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1">
              Email Address
            </label>
            <div className="relative">
              <Mail className="h-4 w-4 absolute left-3 top-3 text-slate-400" />
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full pl-9 pr-3 py-2 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
                placeholder="name@company.internal"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1">
              Password
            </label>
            <div className="relative">
              <Lock className="h-4 w-4 absolute left-3 top-3 text-slate-400" />
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full pl-9 pr-3 py-2 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
                placeholder="••••••••••••"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full py-2.5 px-4 bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white text-sm font-semibold rounded-lg shadow transition cursor-pointer"
          >
            {loading ? 'Authenticating...' : 'Sign In'}
          </button>
        </form>

        <div className="mt-4 text-center">
          <Link
            to="/register"
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-indigo-600 hover:text-indigo-700"
          >
            <UserPlus className="h-3.5 w-3.5" />
            New employee? Register for HR & Admin approval
          </Link>
        </div>

        <div className="mt-6 pt-6 border-t border-slate-100">
          <div className="text-xs font-semibold text-slate-500 mb-2">Quick Sign-in (Seed Users):</div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs">
            <button
              type="button"
              onClick={() => setDemoCredentials('employee@company.internal', 'EmployeePass123!', 'employee')}
              className="p-2 border border-slate-200 rounded text-left hover:bg-slate-50 cursor-pointer"
            >
              <div className="font-semibold text-slate-700">Employee</div>
              <div className="text-slate-400">Engineering</div>
            </button>
            <button
              type="button"
              onClick={() => setDemoCredentials('hrmanager@company.internal', 'ManagerSecure123!', 'department_manager')}
              className="p-2 border border-slate-200 rounded text-left hover:bg-slate-50 cursor-pointer"
            >
              <div className="font-semibold text-slate-700">HR Dept Manager</div>
              <div className="text-slate-400">Human Resources</div>
            </button>
            <button
              type="button"
              onClick={() => setDemoCredentials('reviewer@company.internal', 'ReviewerPass123!', 'reviewer')}
              className="p-2 border border-slate-200 rounded text-left hover:bg-slate-50 cursor-pointer"
            >
              <div className="font-semibold text-slate-700">Reviewer</div>
              <div className="text-slate-400">Legal/Compliance</div>
            </button>
            <button
              type="button"
              onClick={() => setDemoCredentials('admin@company.internal', 'AdminSecurePass123!', 'administrator')}
              className="p-2 border border-slate-200 rounded text-left hover:bg-slate-50 cursor-pointer"
            >
              <div className="font-semibold text-slate-700">Administrator</div>
              <div className="text-slate-400">Full System Access</div>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { Layout } from './components/Layout';
import { LoginPage } from './pages/LoginPage';
import { RegisterPage } from './pages/RegisterPage';
import { ChatPage } from './pages/ChatPage';
import { DocumentsPage } from './pages/DocumentsPage';
import { ReviewsPage } from './pages/ReviewsPage';
import { RegistrationsPage } from './pages/RegistrationsPage';
import { AdminUsersPage } from './pages/AdminUsersPage';
import { AuditLogsPage } from './pages/AuditLogsPage';

const ProtectedRoute: React.FC<{
  children: React.ReactNode;
  requiredRole?: string;
  allowHrManager?: boolean;
}> = ({
  children,
  requiredRole,
  allowHrManager = false,
}) => {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="h-screen w-screen flex items-center justify-center bg-slate-50 text-xs text-slate-500">
        Authenticating session...
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  const isHrManager =
    allowHrManager &&
    user.roles.includes('department_manager') &&
    (user.department_name || '').trim().toLowerCase() === 'human resources';

  if (
    requiredRole &&
    !user.roles.includes(requiredRole) &&
    !user.roles.includes('administrator') &&
    !isHrManager
  ) {
    return (
      <div className="p-8 text-center text-xs text-rose-600">
        Access Denied: You lack permissions for this section.
      </div>
    );
  }

  return <>{children}</>;
};

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route
            path="/"
            element={
              <ProtectedRoute>
                <Layout />
              </ProtectedRoute>
            }
          >
            <Route index element={<ChatPage />} />
            <Route path="documents" element={<DocumentsPage />} />
            <Route
              path="reviews"
              element={
                <ProtectedRoute requiredRole="reviewer">
                  <ReviewsPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="registrations"
              element={
                <ProtectedRoute requiredRole="administrator" allowHrManager>
                  <RegistrationsPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="admin/users"
              element={
                <ProtectedRoute requiredRole="administrator">
                  <AdminUsersPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="admin/audit"
              element={
                <ProtectedRoute requiredRole="administrator">
                  <AuditLogsPage />
                </ProtectedRoute>
              }
            />
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;

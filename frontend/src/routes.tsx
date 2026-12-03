import { lazy, Suspense } from 'react';
import type { ReactNode } from 'react';
import { Route } from 'react-router-dom';

// Admin pages load on demand, so public visitors never download admin code.
const AdminLayout = lazy(() => import('./components/admin/AdminLayout').then((m) => ({ default: m.AdminLayout })));
const Login = lazy(() => import('./pages/admin/Login').then((m) => ({ default: m.Login })));
const AdminDashboard = lazy(() => import('./pages/admin/AdminDashboard').then((m) => ({ default: m.AdminDashboard })));
const AdminCollection = lazy(() => import('./pages/admin/AdminCollection').then((m) => ({ default: m.AdminCollection })));
const AdminSkills = lazy(() => import('./pages/admin/AdminSkills').then((m) => ({ default: m.AdminSkills })));
const AdminExperience = lazy(() => import('./pages/admin/AdminExperience').then((m) => ({ default: m.AdminExperience })));
const AdminProfile = lazy(() => import('./pages/admin/AdminProfile').then((m) => ({ default: m.AdminProfile })));
const AdminIntegrations = lazy(() => import('./pages/admin/AdminIntegrations').then((m) => ({ default: m.AdminIntegrations })));
const AdminMessages = lazy(() => import('./pages/admin/AdminMessages').then((m) => ({ default: m.AdminMessages })));
const AdminSettings = lazy(() => import('./pages/admin/AdminSettings').then((m) => ({ default: m.AdminSettings })));

function page(element: ReactNode): React.JSX.Element {
  return <Suspense fallback={<div className="admin-loading">Loading…</div>}>{element}</Suspense>;
}

export const routes = (
  <>
    <Route path="/admin/login" element={page(<Login />)} />
    <Route path="/admin" element={page(<AdminLayout />)}>
      <Route index element={page(<AdminDashboard />)} />
      <Route path="profile" element={page(<AdminProfile />)} />
      <Route path="skills" element={page(<AdminSkills />)} />
      <Route path="projects" element={page(<AdminCollection title="Projects" />)} />
      <Route path="achievements" element={page(<AdminCollection title="Achievements" />)} />
      <Route path="certifications" element={page(<AdminCollection title="Certifications" />)} />
      <Route path="education" element={page(<AdminCollection title="Education" />)} />
      <Route path="experience" element={page(<AdminExperience />)} />
      <Route path="integrations" element={page(<AdminIntegrations />)} />
      <Route path="messages" element={page(<AdminMessages />)} />
      <Route path="settings" element={page(<AdminSettings />)} />
    </Route>
  </>
);

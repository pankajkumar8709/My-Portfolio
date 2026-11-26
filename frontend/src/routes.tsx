import { Route } from 'react-router-dom';
import { AdminLayout } from './components/admin/AdminLayout';
import { Login } from './pages/admin/Login';
import { AdminDashboard } from './pages/admin/AdminDashboard';
import { AdminCollection } from './pages/admin/AdminCollection';
import { AdminSkills } from './pages/admin/AdminSkills';
import { AdminProfile } from './pages/admin/AdminProfile';
import { AdminActivity } from './pages/admin/AdminActivity';
import { AdminMessages } from './pages/admin/AdminMessages';
import { AdminSettings } from './pages/admin/AdminSettings';

export const routes = <><Route path="/admin/login" element={<Login />} /><Route path="/admin" element={<AdminLayout />}><Route index element={<AdminDashboard />} /><Route path="profile" element={<AdminProfile />} /><Route path="skills" element={<AdminSkills />} /><Route path="projects" element={<AdminCollection title="Projects" />} /><Route path="achievements" element={<AdminCollection title="Achievements" />} /><Route path="certifications" element={<AdminCollection title="Certifications" />} /><Route path="education" element={<AdminCollection title="Education" />} /><Route path="activity" element={<AdminActivity />} /><Route path="messages" element={<AdminMessages />} /><Route path="settings" element={<AdminSettings />} /></Route></>;

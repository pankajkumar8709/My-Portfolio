import { useQuery } from '@tanstack/react-query';
import { api } from './client';
import type { Achievement, Certification, Education, Heatmap, Profile, Project, ProjectDetail, SkillCategory, Stats } from './types';

export const queryKeys = {
  profile: ['profile'] as const, skills: ['skills'] as const, projects: ['projects'] as const,
  achievements: ['achievements'] as const, certifications: ['certifications'] as const,
  education: ['education'] as const, stats: ['stats'] as const, heatmap: ['heatmap'] as const,
};
export const useProfile = () => useQuery({ queryKey: queryKeys.profile, queryFn: () => api.get<Profile>('/profile') });
export const useSkills = () => useQuery({ queryKey: queryKeys.skills, queryFn: () => api.get<SkillCategory[]>('/skills') });
export const useProjects = () => useQuery({ queryKey: queryKeys.projects, queryFn: () => api.get<Project[]>('/projects') });
export const useProject = (slug: string) => useQuery({ queryKey: [...queryKeys.projects, slug], queryFn: () => api.get<ProjectDetail>(`/projects/${encodeURIComponent(slug)}`) });
export const useAchievements = () => useQuery({ queryKey: queryKeys.achievements, queryFn: () => api.get<Achievement[]>('/achievements') });
export const useCertifications = () => useQuery({ queryKey: queryKeys.certifications, queryFn: () => api.get<Certification[]>('/certifications') });
export const useEducation = () => useQuery({ queryKey: queryKeys.education, queryFn: () => api.get<Education[]>('/education') });
export const useStats = () => useQuery({ queryKey: queryKeys.stats, queryFn: () => api.get<Stats>('/stats') });
export const useHeatmap = () => useQuery({ queryKey: queryKeys.heatmap, queryFn: () => api.get<Heatmap>('/streaks/heatmap') });

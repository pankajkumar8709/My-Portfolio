import { keepPreviousData, useQuery } from '@tanstack/react-query';
import { api } from './client';
import type { Achievement, Certification, Education, Experience, ActivitySource, ActivitySummary, Profile, Project, ProjectDetail, SkillCategory, Stats } from './types';

export const queryKeys = {
  profile: ['profile'] as const, skills: ['skills'] as const, projects: ['projects'] as const,
  achievements: ['achievements'] as const, certifications: ['certifications'] as const,
  education: ['education'] as const, stats: ['stats'] as const, activity: ['activity'] as const, experience: ['experience'] as const,
};
export const useProfile = () => useQuery({ queryKey: queryKeys.profile, queryFn: () => api.get<Profile>('/profile') });
export const useSkills = () => useQuery({ queryKey: queryKeys.skills, queryFn: () => api.get<SkillCategory[]>('/skills') });
export const useProjects = () => useQuery({ queryKey: queryKeys.projects, queryFn: () => api.get<Project[]>('/projects') });
export const useProject = (slug: string) => useQuery({ queryKey: [...queryKeys.projects, slug], queryFn: () => api.get<ProjectDetail>(`/projects/${encodeURIComponent(slug)}`) });
export const useAchievements = () => useQuery({ queryKey: queryKeys.achievements, queryFn: () => api.get<Achievement[]>('/achievements') });
export const useCertifications = () => useQuery({ queryKey: queryKeys.certifications, queryFn: () => api.get<Certification[]>('/certifications') });
export const useEducation = () => useQuery({ queryKey: queryKeys.education, queryFn: () => api.get<Education[]>('/education') });
export const useStats = () => useQuery({ queryKey: queryKeys.stats, queryFn: () => api.get<Stats>('/stats') });
export const useActivity = (source: ActivitySource, year: number | null) => useQuery({
  queryKey: [...queryKeys.activity, source, year ?? 'rolling'],
  queryFn: () => api.get<ActivitySummary>(`/activity/${source}${year ? `?year=${year}` : ''}`),
  placeholderData: keepPreviousData,
});
export const useExperience = () => useQuery({ queryKey: queryKeys.experience, queryFn: () => api.get<Experience[]>('/experience') });

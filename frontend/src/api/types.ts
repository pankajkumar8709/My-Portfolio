export interface Profile {
  id: number; full_name: string; headline: string; subheadline: string; typed_titles: string[]; about_md: string;
  email: string; location: string; github_url: string; linkedin_url: string; photo_path: string | null;
  resume_path: string | null; open_to_work: boolean; show_experience: boolean; meta_title: string; meta_description: string;
}
export interface Skill { id: number; category_id: number; name: string; icon_key: string | null; level: number | null; is_visible: boolean; sort_order: number }
export interface SkillCategory { id: number; name: string; sort_order: number; skills: Skill[] }
export interface Project {
  id: number; slug: string; title: string; tagline: string; tech_stack: string[]; github_url: string | null; live_url: string | null;
  demo_video_url: string | null; cover_image: string | null; status: 'completed' | 'in_progress'; start_date: string | null;
  end_date: string | null; is_featured: boolean; is_visible: boolean; sort_order: number;
}
export interface ProjectDetail extends Project {
  problem: string | null; solution: string | null; how_it_works_md: string | null; features: string[];
  challenges: string | null; results: string | null; screenshots: string[];
}
export interface Achievement {
  id: number; title: string; description: string | null; category: string; date: string | null; link_url: string | null;
  image_path: string | null; icon_key: string | null; is_featured: boolean; is_visible: boolean; sort_order: number;
}
export interface Certification { id: number; title: string; issuer: string | null; issue_date: string | null; credential_url: string | null; image_path: string | null; is_visible: boolean; sort_order: number }
export interface Education { id: number; degree: string; institute: string; location: string; board_or_university: string; end_year: number; score_text: string; sort_order: number }
export interface Stats { projects_count: number; achievements_count: number; certifications_count: number }
export interface HeatmapDay { date: string; count: number; level: number; future: boolean }
export type ActivitySource = 'github' | 'leetcode';
export interface ActivitySummary {
  source: ActivitySource; username: string; synced: boolean; last_synced_at: string | null; year: number | null; years: number[];
  start: string; end: string; items: HeatmapDay[];
  current_streak: number; longest_streak: number; total_active_days: number; total_count: number; stats: Record<string, number | string | null>;
}
export interface Integration {
  source: ActivitySource; username: string; configured: boolean; active_days: number; ok: boolean | null; message: string | null;
  last_attempt_at: string | null; last_success_at: string | null; stats: Record<string, number | string | null>;
}
export interface ApiDetail { detail: string }
export interface AdminUser { username: string }
export interface ContactMessage { id: number; name: string; email: string; message: string; is_read: boolean; created_at: string }
export type EmploymentType = 'internship' | 'full_time' | 'part_time' | 'contract' | 'freelance' | 'research' | 'volunteer' | 'other';
export interface Experience {
  id: number; role: string; company: string; company_url: string | null; employment_type: EmploymentType; location: string | null;
  start_date: string; end_date: string | null; is_current: boolean; summary: string | null; highlights: string[]; tech_stack: string[];
  logo_path: string | null;
}

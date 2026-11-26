import type { IconType } from 'react-icons';
import { SiC, SiCss3, SiDocker, SiFastapi, SiFlask, SiGit, SiGithub, SiGooglegemini, SiHtml5, SiJavascript, SiKotlin, SiNumpy, SiPandas, SiPostgresql, SiPython, SiReact, SiScikitlearn, SiSqlite, SiSupabase, SiTailwindcss, SiTypescript } from 'react-icons/si';
import { SiNextdotjs, SiOpenjdk } from 'react-icons/si';

export const iconMap: Record<string, IconType> = {
  python: SiPython, c: SiC, java: SiOpenjdk, javascript: SiJavascript, typescript: SiTypescript,
  react: SiReact, nextdotjs: SiNextdotjs, fastapi: SiFastapi, flask: SiFlask, html5: SiHtml5, css3: SiCss3,
  tailwindcss: SiTailwindcss, git: SiGit, github: SiGithub, sqlite: SiSqlite, postgresql: SiPostgresql,
  supabase: SiSupabase, docker: SiDocker, kotlin: SiKotlin, pandas: SiPandas, numpy: SiNumpy,
  scikitlearn: SiScikitlearn, gemini: SiGooglegemini,
};

export function SkillIcon({ iconKey, label }: { iconKey: string | null; label: string }): React.JSX.Element {
  const Icon = iconKey ? iconMap[iconKey] : undefined;
  return Icon ? <Icon aria-label={label} role="img" /> : <span className="icon-fallback" aria-label={label}>{label.slice(0, 1).toUpperCase()}</span>;
}

import json
import re
from dataclasses import dataclass
from html import escape

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Profile, Project

DEFAULT_IMAGE = "/og-image.png"
_TITLE = re.compile(r"<title>.*?</title>", re.IGNORECASE | re.DOTALL)
_DESCRIPTION = re.compile(r'<meta\s+name="description"[^>]*>', re.IGNORECASE)


@dataclass(frozen=True)
class PageMeta:
    title: str
    description: str
    path: str
    image: str
    kind: str = "website"
    noindex: bool = False
    status_code: int = 200


def absolute(base: str, path: str) -> str:
    if path.startswith(("http://", "https://")):
        return path
    return f"{base}{path if path.startswith('/') else '/' + path}"


def _short(text: str, limit: int = 200) -> str:
    flat = " ".join(text.split())
    return flat if len(flat) <= limit else flat[: limit - 1].rstrip() + "…"


def meta_for_path(session: Session, path: str) -> PageMeta | None:
    """Return page metadata for a public URL path, or None when the profile is not set up."""
    profile = session.get(Profile, 1)
    if profile is None:
        return None
    image = profile.photo_path or DEFAULT_IMAGE
    clean = "/" + path.strip("/")
    if clean.startswith("/admin"):
        return PageMeta("Admin", "", clean, DEFAULT_IMAGE, noindex=True)
    if clean.startswith("/projects/"):
        slug = clean.removeprefix("/projects/")
        project = session.scalar(select(Project).where(Project.slug == slug, Project.is_visible.is_(True)))
        if project is None:
            return PageMeta("Project not found", "", clean, DEFAULT_IMAGE, noindex=True, status_code=404)
        return PageMeta(
            f"{project.title} | {profile.full_name}",
            _short(project.tagline),
            clean,
            project.cover_image or image,
            kind="article",
        )
    if clean == "/":
        return PageMeta(profile.meta_title, _short(profile.meta_description), "/", image)
    return PageMeta(f"Page not found | {profile.full_name}", "", clean, image, noindex=True, status_code=404)


def _person_jsonld(profile: Profile, base: str) -> dict[str, object]:
    same_as = [url for url in (profile.github_url, profile.linkedin_url) if url]
    data: dict[str, object] = {
        "@context": "https://schema.org",
        "@type": "Person",
        "name": profile.full_name,
        "jobTitle": profile.headline,
        "url": base + "/",
        "email": f"mailto:{profile.email}",
        "address": {"@type": "PostalAddress", "addressLocality": profile.location},
        "sameAs": same_as,
    }
    if profile.photo_path:
        data["image"] = absolute(base, profile.photo_path)
    return data


def render_head(meta: PageMeta, profile: Profile, base: str) -> str:
    url = absolute(base, meta.path)
    image = absolute(base, meta.image)
    title = escape(meta.title, quote=True)
    description = escape(meta.description, quote=True)
    lines = [f"<title>{title}</title>"]
    if description:
        lines.append(f'<meta name="description" content="{description}" />')
    if meta.noindex:
        lines.append('<meta name="robots" content="noindex" />')
    else:
        lines.append(f'<link rel="canonical" href="{escape(url, quote=True)}" />')
        lines += [
            f'<meta property="og:type" content="{meta.kind}" />',
            f'<meta property="og:site_name" content="{escape(profile.full_name, quote=True)}" />',
            f'<meta property="og:title" content="{title}" />',
            f'<meta property="og:description" content="{description}" />',
            f'<meta property="og:url" content="{escape(url, quote=True)}" />',
            f'<meta property="og:image" content="{escape(image, quote=True)}" />',
            '<meta name="twitter:card" content="summary_large_image" />',
            f'<meta name="twitter:title" content="{title}" />',
            f'<meta name="twitter:description" content="{description}" />',
            f'<meta name="twitter:image" content="{escape(image, quote=True)}" />',
        ]
        if meta.path == "/":
            payload = json.dumps(_person_jsonld(profile, base)).replace("</", "<\\/")
            lines.append(f'<script type="application/ld+json">{payload}</script>')
    return "\n    ".join(lines)


def inject_head(html: str, head: str) -> str:
    stripped = _DESCRIPTION.sub("", _TITLE.sub("", html, count=1), count=1)
    return stripped.replace("</head>", f"    {head}\n  </head>", 1)

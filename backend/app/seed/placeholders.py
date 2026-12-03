"""Fill empty content fields with clearly marked placeholder text.

Run manually: python -m app.seed.placeholders
It only fills fields that are empty, so it never overwrites content entered in
the admin panel. Replace every "[Placeholder]" value through the admin panel.
"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import SessionLocal
from app.models import Achievement, Certification, Project, Skill, SkillCategory

TAG = "[Placeholder] "

PROJECT_TEXT = {
    "problem": TAG + "Describe the real-world problem this project solves and who it is for.",
    "solution": TAG + "Describe your approach and the main design decisions.",
    "how_it_works_md": TAG + "Explain the architecture: data flow, models used, APIs and storage.",
    "challenges": TAG + "What was hard, and what did you learn?",
    "results": TAG + "Add measurable results: accuracy or F1, dataset size, latency, users, rank.",
}
PLACEHOLDER_FEATURES = [TAG + "Key feature one", TAG + "Key feature two", TAG + "Key feature three"]

# Skills commonly asked for in AI/ML and backend internships. Remove any you do not use.
EXTRA_SKILLS = {
    "AI and ML": ["scikit-learn", "pandas", "NumPy", "PyTorch", "LangChain", "Vector Databases"],
    "Databases": ["SQL"],
    "Tools": ["Docker", "Linux"],
}


def fill_projects(session: Session) -> None:
    for project in session.scalars(select(Project)):
        for field, text in PROJECT_TEXT.items():
            if not getattr(project, field):
                setattr(project, field, text)
        if not project.features:
            project.features = list(PLACEHOLDER_FEATURES)


def fill_achievements(session: Session) -> None:
    for item in session.scalars(select(Achievement)):
        if not item.description:
            item.description = TAG + "What you built or achieved, your rank or result."


def fill_certifications(session: Session) -> None:
    for item in session.scalars(select(Certification)):
        if not item.issuer:
            item.issuer = TAG + "Issuing organisation"


def add_skills(session: Session) -> None:
    for category_name, names in EXTRA_SKILLS.items():
        category = session.scalar(select(SkillCategory).where(SkillCategory.name == category_name))
        if category is None:
            continue
        existing = {skill.name.lower() for skill in category.skills}
        for name in names:
            if name.lower() not in existing:
                category.skills.append(
                    Skill(name=name, icon_key=None, level=None, is_visible=True, sort_order=len(category.skills))
                )


def main() -> None:
    with SessionLocal() as session:
        fill_projects(session)
        fill_achievements(session)
        fill_certifications(session)
        add_skills(session)
        session.commit()


if __name__ == "__main__":
    main()

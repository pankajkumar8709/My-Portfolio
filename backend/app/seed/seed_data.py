from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.db import SessionLocal
from app.core.security import hash_password
from app.models import (
    Achievement,
    AdminUser,
    Certification,
    Education,
    Profile,
    Project,
    Skill,
    SkillCategory,
)


def add_if_empty(session: Session, model: type[object], values: list[dict[str, object]]) -> None:
    if session.scalar(select(func.count()).select_from(model)):
        return
    session.add_all(model(**row) for row in values)  # type: ignore[call-arg]


def seed() -> None:
    with SessionLocal() as session:
        if session.scalar(select(func.count()).select_from(AdminUser)) == 0:
            from app.core.config import get_settings
            settings = get_settings()
            session.add(AdminUser(username=settings.admin_username, password_hash=hash_password(settings.admin_password)))
        add_if_empty(session, Profile, [{"id": 1, "full_name": "Pankaj Kumar Mahto", "headline": "Machine Learning and Backend Developer", "subheadline": "I build AI-powered apps with Python, FastAPI and RAG. Third-year B.Tech CSE student looking for an internship.", "typed_titles": ["Machine Learning Developer", "FastAPI Backend Developer", "RAG and GenAI Builder"], "about_md": "I am a third-year B.Tech Computer Science and Engineering student at Gandhi Institute of Engineering and Technology, Gunupur, with a 9.00 CGPA up to the 4th semester. I enjoy building machine learning and AI-powered applications with Python and FastAPI.\n\nOutside of coding I like playing outdoor games and listening to music. I am looking for an internship where I can work on real projects and keep learning.", "email": "pankkumar6201@gmail.com", "location": "Gunupur, Odisha, India", "github_url": "https://github.com/pankajkumar8709", "linkedin_url": "https://www.linkedin.com/in/pankaj-kumar-mahto-78a453213", "open_to_work": True, "meta_title": "Pankaj Kumar Mahto | ML and Backend Developer", "meta_description": "Portfolio of Pankaj Kumar Mahto, a B.Tech CSE student building machine learning, RAG and FastAPI projects."}])
        add_if_empty(session, Education, [
            {"degree": "Bachelor of Technology (Computer Science and Engineering)", "institute": "Gandhi Institute of Engineering and Technology", "location": "Gunupur, Odisha", "board_or_university": "GIET", "end_year": 2028, "score_text": "9.00 CGPA up to 4th semester", "sort_order": 0},
            {"degree": "Intermediate", "institute": "Vivekananda Vidya Mandir", "location": "Ranchi, Jharkhand", "board_or_university": "CBSE", "end_year": 2024, "score_text": "87%", "sort_order": 1},
            {"degree": "Matriculation", "institute": "Munam Public School", "location": "Hazaribagh, Jharkhand", "board_or_university": "CBSE", "end_year": 2022, "score_text": "89%", "sort_order": 2}])
        add_if_empty(session, Certification, [{"title": title, "is_visible": True, "sort_order": index} for index, title in enumerate(["Java", "C Language", "Python"])])
        categories = [
            ("Languages", [("Python", "python"), ("C", "c"), ("Java", "java"), ("JavaScript", "javascript")]),
            ("AI and ML", [("Machine Learning", None), ("RAG", None), ("Gemini API", "gemini")]),
            ("Backend", [("FastAPI", "fastapi"), ("Flask", "flask"), ("REST APIs", None), ("JWT Authentication", None)]),
            ("Frontend", [("HTML", "html5"), ("CSS", "css3"), ("JavaScript", "javascript"), ("React", "react")]),
            ("Databases", [("SQLite", "sqlite"), ("PostgreSQL", "postgresql"), ("Supabase", "supabase")]),
            ("Core CS", [("Data Structures and Algorithms", None)]),
            ("Tools", [("Git", "git"), ("GitHub", "github")])]
        if session.scalar(select(func.count()).select_from(SkillCategory)) == 0:
            for order, (name, entries) in enumerate(categories):
                category = SkillCategory(name=name, sort_order=order)
                category.skills = [Skill(name=skill, icon_key=icon, level=None, is_visible=True, sort_order=index) for index, (skill, icon) in enumerate(entries)]
                session.add(category)
        projects = [
            ("Legal Assistant using RAG", "A question-answering assistant for legal documents built with retrieval-augmented generation.", ["Python", "FastAPI", "RAG"], "completed", True),
            ("LifeOS Agent", "A personal AI platform for managing documents and everyday tasks, built for the Swarnandhra College Hackathon 2026.", ["FastAPI", "Gemini", "Supabase", "pgvector", "Next.js", "Kotlin"], "in_progress", True),
            ("ML-powered Health Diagnosis System", "A machine learning system that predicts health conditions from symptoms.", ["Python", "Machine Learning"], "completed", True),
            ("Crop Recommendation System", "A machine learning model that recommends crops from soil and weather inputs.", ["Python", "Machine Learning"], "completed", False),
            ("Complaint Management System", "A system for submitting and tracking complaints.", [], "completed", False),
            ("Ecommerce", "An online shopping application.", [], "completed", False),
            ("Amazon ML Challenge 2026: Business Entity Resolution", "Matching business records across three noisy data sources from the US, India and France.", ["Python", "TF-IDF", "LightGBM", "CatBoost"], "in_progress", False)]
        add_if_empty(session, Project, [{"slug": slug, "title": title, "tagline": tagline, "tech_stack": tags, "features": ["JWT authentication", "PDF text extraction", "Chat-first interface"] if title == "LifeOS Agent" else [], "screenshots": [], "status": status, "is_featured": featured, "is_visible": True, "sort_order": index} for index, (slug, title, tagline, tags, status, featured) in enumerate([(slug, title, tagline, tags, status, featured) for slug, (title, tagline, tags, status, featured) in zip(["legal-assistant-using-rag", "lifeos-agent", "ml-powered-health-diagnosis-system", "crop-recommendation-system", "complaint-management-system", "ecommerce", "amazon-ml-challenge-2026-business-entity-resolution"], projects, strict=True)])])
        add_if_empty(session, Achievement, [{"title": title, "category": category, "date": None, "is_featured": True, "is_visible": True, "sort_order": index} for index, (title, category) in enumerate([("Participant, Swarnandhra College Hackathon 2026", "hackathon"), ("Participant, Amazon ML Challenge 2026", "competition"), ("9.00 CGPA up to the 4th semester", "academic")])])
        session.commit()


if __name__ == "__main__":
    seed()

import argparse
import random
from datetime import date, timedelta

from app.core.config import get_settings
from app.core.db import SessionLocal
from app.models import ActivityLog


def main() -> None:
    parser = argparse.ArgumentParser(description="Insert clearly fake heatmap activity for local demos.")
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()
    if not args.demo:
        parser.error("Pass --demo to confirm inserting fake activity")
    if get_settings().app_env == "production":
        raise SystemExit("Refusing to insert fake demo activity in production")
    with SessionLocal() as session:
        for offset in range(120):
            if random.random() < 0.35:
                continue
            session.add(ActivityLog(date=date.today() - timedelta(days=offset), category=random.choice(["coding", "dsa", "learning"]), count=random.randint(1, 8), note="FAKE DEMO ACTIVITY", source="manual"))
        session.commit()
    print("Inserted fake demo activity for heatmap testing. This data is fake.")


if __name__ == "__main__":
    main()

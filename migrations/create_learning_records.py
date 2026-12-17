from sqlalchemy import inspect

from backend.database import engine
from backend.models import LearningRecord


def create_learning_records():

    print("=" * 50)
    print("RecallOPS AI - Database Migration")
    print("=" * 50)

    try:

        with engine.begin() as connection:

            inspector = inspect(connection)

            if not inspector.has_table("resolutions"):
                raise RuntimeError(
                    "The resolutions table does not exist."
                )

            if inspector.has_table("learning_records"):

                print(
                    "Learning records table already exists."
                )

            else:

                LearningRecord.__table__.create(
                    bind=connection,
                    checkfirst=True
                )

                print(
                    "Learning records table created successfully."
                )

        inspector = inspect(engine)

        columns = inspector.get_columns(
            "learning_records"
        )

        print("\nLearning Records Table Structure:")

        for column in columns:

            print(
                f"{column['name']}: "
                f"{column['type']}"
            )

        print("\nDatabase migration completed.")

    except Exception:

        print("Database migration failed.")
        raise


if __name__ == "__main__":
    create_learning_records()
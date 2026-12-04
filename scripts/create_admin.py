
from getpass import getpass

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.security import hash_password
from app.db.models.user import User
from app.db.session import SessionLocal


def main():
    print("\n=== Create Administrator Account ===\n")

    name = input("Administrator name: ").strip()
    email = input("Administrator email: ").strip().lower()

    if not name or not email:
        print("Name and email are required.")
        return

    password = getpass("Enter administrator password: ")
    confirm_password = getpass("Confirm administrator password: ")

    if password != confirm_password:
        print("Passwords do not match.")
        return

    if len(password) < 8:
        print("Password must contain at least 8 characters.")
        return

    db = SessionLocal()

    try:
        existing_user = db.scalar(
            select(User).where(User.email == email)
        )

        if existing_user:
            print("This email is already registered.")
            print("No existing account was changed.")
            return

        admin = User(
            name=name,
            email=email,
            hashed_password=hash_password(password),
            role="ADMIN",
            is_active=True,
        )

        db.add(admin)
        db.commit()
        db.refresh(admin)

        print("\nAdministrator created successfully!")
        print(f"User ID: {admin.id}")
        print(f"Email: {admin.email}")
        print(f"Role: {admin.role}")
        print(f"Active: {admin.is_active}")

    except IntegrityError:
        db.rollback()
        print("Could not create administrator. Check whether the email is already registered.")

    except Exception:
        db.rollback()
        print("An unexpected error occurred. Check your application configuration.")

    finally:
        db.close()


if __name__ == "__main__":
    main()

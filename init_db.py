#!/usr/bin/env python3
"""
Database initialization script
Creates the database if it doesn't exist and runs all migrations
"""
import asyncio
import sys
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
import os
from dotenv import load_dotenv

load_dotenv()

async def create_database():
    """Create the database if it doesn't exist"""
    
    # Get database URL without database name
    db_url = os.getenv("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost:5432/support_agent")
    
    # Parse the URL to get connection parameters
    parts = db_url.replace("postgresql+asyncpg://", "").split("@")
    auth = parts[0]
    host_db = parts[1].split("/")
    host_port = host_db[0]
    db_name = host_db[1] if len(host_db) > 1 else "support_agent"
    
    # Connect to postgres database to create our database
    admin_url = f"postgresql+asyncpg://{auth}@{host_port}/postgres"
    
    print(f"Connecting to PostgreSQL...")
    engine = create_async_engine(admin_url, isolation_level="AUTOCOMMIT")
    
    try:
        async with engine.connect() as conn:
            # Check if database exists
            result = await conn.execute(
                text(f"SELECT 1 FROM pg_database WHERE datname = '{db_name}'")
            )
            exists = result.scalar()
            
            if not exists:
                print(f"Creating database '{db_name}'...")
                await conn.execute(text(f"CREATE DATABASE {db_name}"))
                print(f"Database '{db_name}' created successfully!")
            else:
                print(f"Database '{db_name}' already exists.")
    except Exception as e:
        print(f"Error creating database: {e}")
        sys.exit(1)
    finally:
        await engine.dispose()

async def init_tables():
    """Initialize database tables"""
    from app.database import init_db
    
    print("Initializing database tables...")
    try:
        await init_db()
        print("Database tables initialized successfully!")
    except Exception as e:
        print(f"Error initializing tables: {e}")
        sys.exit(1)

async def create_default_user():
    """Create a default admin user"""
    from app.database import AsyncSessionLocal
    from app.models.user import User
    from app.auth import get_password_hash
    from sqlalchemy import select
    
    async with AsyncSessionLocal() as session:
        try:
            # Check if any users exist
            result = await session.execute(select(User))
            existing_user = result.scalar_one_or_none()
            
            if not existing_user:
                print("Creating default admin user...")
                admin_user = User(
                    email="admin@example.com",
                    username="admin",
                    hashed_password=get_password_hash("admin123"),
                    is_superuser=True,
                    is_active=True
                )
                session.add(admin_user)
                await session.commit()
                print("Default admin user created!")
                print("  Email: admin@example.com")
                print("  Username: admin")
                print("  Password: admin123")
                print("  ⚠️  Please change the password after first login!")
            else:
                print("Users already exist. Skipping default user creation.")
        except Exception as e:
            print(f"Error creating default user: {e}")
            await session.rollback()

async def main():
    """Main initialization function"""
    print("=" * 60)
    print("Support Agent - Database Initialization")
    print("=" * 60)
    print()
    
    # Step 1: Create database
    await create_database()
    print()
    
    # Step 2: Create tables
    await init_tables()
    print()
    
    # Step 3: Create default user
    await create_default_user()
    print()
    
    print("=" * 60)
    print("Initialization complete!")
    print("=" * 60)
    print()
    print("You can now start the application with: python main.py")
    print()

if __name__ == "__main__":
    asyncio.run(main())
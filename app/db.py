# app/db.py
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv
import os
import logging

# -------------------------------
# 🧩 Setup logging
# -------------------------------
logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

# -------------------------------
# 📥 Load environment variables
# -------------------------------
load_dotenv()

# -------------------------------
# 🌐 Environment mode
# -------------------------------
ENV = os.getenv("ENV", "development")

# -------------------------------
# 🗄️ Construct DB URLs
# -------------------------------
def build_db_url(prefix: str):
    host = os.getenv(f"{prefix}_DB_HOST")
    port = os.getenv(f"{prefix}_DB_PORT")
    name = os.getenv(f"{prefix}_DB_NAME")
    user = os.getenv(f"{prefix}_DB_USER")
    password = os.getenv(f"{prefix}_DB_PASS")

    if not all([host, port, name, user, password]):
        logger.warning(f"{prefix} database variables are incomplete. Skipping.")
        return None

    return f"postgresql://{user}:{password}@{host}:{port}/{name}"

ADMIN_DATABASE_URL = build_db_url("ADMIN")
SANDBOX_DATABASE_URL = build_db_url("SANDBOX")
LIVE_DATABASE_URL = build_db_url("LIVE")

# -------------------------------
# 🧱 SQLAlchemy base
# -------------------------------
Base = declarative_base()

def create_session(db_url: str, label: str):
    """Helper to safely create SQLAlchemy session factories."""
    if not db_url:
        logger.warning(f"{label} database URL not set. Skipping connection.")
        return None
    try:
        engine = create_engine(db_url, pool_pre_ping=True)
        SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
        logger.info(f"{label} database engine created successfully.")
        return SessionLocal
    except Exception as e:
        logger.error(f"Error creating {label} database session: {e}")
        return None

# -------------------------------
# 🔌 Create session factories
# -------------------------------
AdminSessionLocal = create_session(ADMIN_DATABASE_URL, "Admin")
SandboxSessionLocal = create_session(SANDBOX_DATABASE_URL, "Sandbox")
LiveSessionLocal = create_session(LIVE_DATABASE_URL, "Live")

# -------------------------------
# 🧩 Dependency functions
# -------------------------------
def get_db():
    """Admin DB session (default internal connection)."""
    if not AdminSessionLocal:
        raise RuntimeError("Admin database not configured.")
    db = AdminSessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_sandbox_db():
    """Sandbox DB session."""
    if not SandboxSessionLocal:
        raise RuntimeError("Sandbox database not configured.")
    db = SandboxSessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_live_db():
    """Live DB session."""
    if not LiveSessionLocal:
        raise RuntimeError("Live database not configured.")
    db = LiveSessionLocal()
    try:
        yield db
    finally:
        db.close()

# -------------------------------
# ⚙️ Optional: Engine getter (for migrations or Base.metadata.create_all)
# -------------------------------
def get_engine(env: str = None):
    """Return engine based on ENV."""
    target = env or ENV
    if target == "sandbox":
        return create_engine(SANDBOX_DATABASE_URL)
    elif target == "live":
        return create_engine(LIVE_DATABASE_URL)
    else:
        return create_engine(ADMIN_DATABASE_URL)

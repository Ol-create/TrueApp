# from fastapi import APIRouter, Depends, HTTPException, status
# from sqlalchemy.orm import Session
# from sqlalchemy import text
# from app.db import get_db, get_sandbox_db, get_live_db
# from app.models import Company
# from app.schemas import CompanySignupRequest
# from app.utils.security import hash_secret
# import secrets
# import uuid
# import logging

# router = APIRouter()
# logger = logging.getLogger(__name__)


# def generate_credentials(prefix: str) -> dict:
#     """Generate an API key and secret (raw + hashed)."""
#     api_key_raw = f"{prefix}_key_{secrets.token_hex(16)}"
#     api_secret_raw = f"{prefix}_secret_{secrets.token_hex(32)}"
#     return {
#         "api_key_raw": api_key_raw,
#         "api_secret_raw": api_secret_raw,
#         "api_key_hashed": hash_secret(api_key_raw),
#         "api_secret_hashed": hash_secret(api_secret_raw),
#     }


# @router.post("/companies/signup")
# async def company_signup(
#     payload: CompanySignupRequest,
#     db: Session = Depends(get_db),
#     sandbox_db: Session = Depends(get_sandbox_db),
#     live_db: Session = Depends(get_live_db),
# ):
#     """
#     Register a new company and issue sandbox/live API credentials.
#     Syncs each to the respective database.
#     """
#     # Check if company exists
#     existing_company = db.query(Company).filter(Company.name == payload.name).first()
#     if existing_company:
#         raise HTTPException(
#             status_code=status.HTTP_400_BAD_REQUEST,
#             detail=f"Company '{payload.name}' already exists.",
#         )

#     # Generate credentials
#     sandbox_creds = generate_credentials("test_tv")
#     live_creds = generate_credentials("live_tv")

#     company_id = uuid.uuid4()

#     try:
#         # Save to internal DB (tracking)
#         company = Company(
#             id=company_id,
#             name=payload.name,
#             sandbox_api_key=sandbox_creds["api_key_hashed"],
#             sandbox_api_secret=sandbox_creds["api_secret_hashed"],
#             live_api_key=live_creds["api_key_hashed"],
#             live_api_secret=live_creds["api_secret_hashed"],
#         )
#         db.add(company)
#         db.commit()
#         db.refresh(company)

#         # Save to SANDBOX DB using raw SQL
#         sandbox_db.execute(
#             text(
#                 """
#                 INSERT INTO companies (id, name, api_key, api_secret, created_at)
#                 VALUES (:id, :name, :api_key, :api_secret, NOW())
#                 """
#             ),
#             {
#                 "id": str(company_id),
#                 "name": payload.name,
#                 "api_key": sandbox_creds["api_key_hashed"],
#                 "api_secret": sandbox_creds["api_secret_hashed"],
#             },
#         )
#         sandbox_db.commit()

#         # Save to LIVE DB using raw SQL
#         live_db.execute(
#             text(
#                 """
#                 INSERT INTO companies (id, name, api_key, api_secret, created_at)
#                 VALUES (:id, :name, :api_key, :api_secret, NOW())
#                 """
#             ),
#             {
#                 "id": str(company_id),
#                 "name": payload.name,
#                 "api_key": live_creds["api_key_hashed"],
#                 "api_secret": live_creds["api_secret_hashed"],
#             },
#         )
#         live_db.commit()

#         logger.info(f"✅ Company '{payload.name}' registered successfully across environments.")

#     except Exception as e:
#         logger.exception(f"Error during company signup: {e}")
#         db.rollback()
#         sandbox_db.rollback()
#         live_db.rollback()
#         raise HTTPException(
#             status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
#             detail="Internal error while registering company.",
#         )

#     # Return raw credentials (visible only once)
#     return {
#         "id": str(company_id),
#         "name": payload.name,
#         "sandbox": {
#             "api_key": sandbox_creds["api_key_raw"],
#             "api_secret": sandbox_creds["api_secret_raw"],
#         },
#         "live": {
#             "api_key": live_creds["api_key_raw"],
#             "api_secret": live_creds["api_secret_raw"],
#         },
#     }


# @router.get("/companies/{company_id}")
# async def get_company_by_id(
#     company_id: str,
#     db: Session = Depends(get_db)
# ):
#     """
#     Retrieve a company by its ID.
#     """
#     try:
#         company = db.query(Company).filter(Company.id == company_id).first()
#         if not company:
#             raise HTTPException(
#                 status_code=status.HTTP_404_NOT_FOUND,
#                 detail=f"Company with ID '{company_id}' not found."
#             )

#         return {
#             "id": str(company.id),
#             "name": company.name,
#             "sandbox_api_key": company.sandbox_api_key,
#             "sandbox_api_secret": company.sandbox_api_secret,
#             "live_api_key": company.live_api_key,
#             "live_api_secret": company.live_api_secret,
#         }

#     except Exception as e:
#         logger.exception(f"Error retrieving company with ID {company_id}: {e}")
#         raise HTTPException(
#             status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
#             detail="Internal error while fetching company details."
#         )


from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.db import get_db, get_sandbox_db, get_live_db
from app.models import Company
from app.schemas import CompanySignupRequest
from app.utils.security import encrypt_value, decrypt_value, generate_secret_key
import secrets
import uuid
import logging

router = APIRouter()
logger = logging.getLogger(__name__)

# =====================================================
# 🧩 Helper – Generate API credentials
# =====================================================
def generate_credentials(prefix: str) -> dict:
    """Generate an API key and secret (raw + encrypted)."""
    api_key_raw = f"{prefix}_key_{secrets.token_hex(16)}"
    api_secret_raw = f"{prefix}_secret_{secrets.token_hex(32)}"
    return {
        "api_key_raw": api_key_raw,
        "api_secret_raw": api_secret_raw,
        "api_key_encrypted": encrypt_value(api_key_raw),
        "api_secret_encrypted": encrypt_value(api_secret_raw),
    }

# =====================================================
# 🏗️ Company Signup
# =====================================================
@router.post("/companies/signup")
async def company_signup(
    payload: CompanySignupRequest,
    db: Session = Depends(get_db),
    sandbox_db: Session = Depends(get_sandbox_db),
    live_db: Session = Depends(get_live_db),
):
    """Register a new company and issue encrypted sandbox/live API credentials."""
    existing_company = db.query(Company).filter(Company.name == payload.name).first()
    if existing_company:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Company '{payload.name}' already exists.",
        )

    # Generate credentials (both environments)
    sandbox_creds = generate_credentials("test_tv")
    live_creds = generate_credentials("live_tv")
    company_id = uuid.uuid4()

    try:
        # Save to internal DB (tracking)
        company = Company(
            id=company_id,
            name=payload.name,
            sandbox_api_key=sandbox_creds["api_key_encrypted"],
            sandbox_api_secret=sandbox_creds["api_secret_encrypted"],
            live_api_key=live_creds["api_key_encrypted"],
            live_api_secret=live_creds["api_secret_encrypted"],
        )
        db.add(company)
        db.commit()
        db.refresh(company)

        # Save to SANDBOX DB
        sandbox_db.execute(
            text(
                """
                INSERT INTO companies (id, name, api_key, api_secret, created_at)
                VALUES (:id, :name, :api_key, :api_secret, NOW())
                """
            ),
            {
                "id": str(company_id),
                "name": payload.name,
                "api_key": sandbox_creds["api_key_encrypted"],
                "api_secret": sandbox_creds["api_secret_encrypted"],
            },
        )
        sandbox_db.commit()

        # Save to LIVE DB
        live_db.execute(
            text(
                """
                INSERT INTO companies (id, name, api_key, api_secret, created_at)
                VALUES (:id, :name, :api_key, :api_secret, NOW())
                """
            ),
            {
                "id": str(company_id),
                "name": payload.name,
                "api_key": live_creds["api_key_encrypted"],
                "api_secret": live_creds["api_secret_encrypted"],
            },
        )
        live_db.commit()

        logger.info(f"✅ Company '{payload.name}' registered successfully across environments.")

    except Exception as e:
        logger.exception(f"Error during company signup: {e}")
        db.rollback()
        sandbox_db.rollback()
        live_db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal error while registering company.",
        )

    # Return decrypted credentials (visible only once)
    return {
        "id": str(company_id),
        "name": payload.name,
        "sandbox": {
            "api_key": sandbox_creds["api_key_raw"],
            "api_secret": sandbox_creds["api_secret_raw"],
        },
        "live": {
            "api_key": live_creds["api_key_raw"],
            "api_secret": live_creds["api_secret_raw"],
        },
    }

# =====================================================
# 🔍 Get Company by ID
# =====================================================
@router.get("/companies/{company_id}")
async def get_company_by_id(
    company_id: str,
    db: Session = Depends(get_db),
):
    """Retrieve a company by its ID and decrypt stored API credentials."""
    try:
        company = db.query(Company).filter(Company.id == company_id).first()
        if not company:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Company with ID '{company_id}' not found.",
            )

        # Decrypt values before returning
        return {
            "id": str(company.id),
            "name": company.name,
            "sandbox": {
                "api_key": decrypt_value(company.sandbox_api_key),
                "api_secret": decrypt_value(company.sandbox_api_secret),
            },
            "live": {
                "api_key": decrypt_value(company.live_api_key),
                "api_secret": decrypt_value(company.live_api_secret),
            },
        }

    except Exception as e:
        logger.exception(f"Error retrieving company with ID {company_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal error while fetching company details.",
        )

# =====================================================
# 🧾 Get All Companies (Names and IDs only)
# =====================================================
@router.get("/companies")
async def get_all_companies(
    db: Session = Depends(get_db),
):
    """
    Retrieve all registered companies (only ID and name).
    Useful for admin dashboards or dropdown selections.
    """
    try:
        companies = db.query(Company.id, Company.name).all()

        if not companies:
            return {"message": "No companies found", "companies": []}

        # Format the output as a list of dicts
        result = [{"id": str(c.id), "name": c.name} for c in companies]

        return {"count": len(result), "companies": result}

    except Exception as e:
        logger.exception(f"Error retrieving companies list: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal error while fetching companies list.",
        )

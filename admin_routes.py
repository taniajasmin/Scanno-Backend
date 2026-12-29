import hmac
import os
from fastapi import APIRouter, HTTPException, Header
from utils.file_handler import read_admin_data, write_admin_data
from utils.auth import generate_token, verify_token
from openai import OpenAI

router = APIRouter(prefix="/admin", tags=["Admin"])


def _load_admin_config() -> dict:
    try:
        return read_admin_data()
    except FileNotFoundError:
        return {
            "admin_username": os.getenv("ADMIN_USERNAME", ""),
            "admin_password": os.getenv("ADMIN_PASSWORD", ""),
            "openai_api_key": os.getenv("OPENAI_API_KEY", ""),
        }


@router.post("/login")
def admin_login(credentials: dict):
    data = _load_admin_config()
    username = str(credentials.get("username") or "")
    password = str(credentials.get("password") or "")
    expected_user = str(data.get("admin_username") or "")
    expected_pass = str(data.get("admin_password") or "")

    if not expected_user or not expected_pass:
        raise HTTPException(status_code=500, detail="Admin credentials not configured")

    if hmac.compare_digest(username, expected_user) and hmac.compare_digest(password, expected_pass):
        token = generate_token(username)
        return {"message": "Login successful", "token": token}
    raise HTTPException(status_code=401, detail="Invalid credentials")


@router.get("/key")
def get_current_key(authorization: str = Header(None)):
    if not authorization or not verify_token(authorization):
        raise HTTPException(status_code=401, detail="Unauthorized")

    data = _load_admin_config()
    api_key = data.get("openai_api_key") or ""
    key_preview = api_key[:8] + "..." if api_key else "Not set"
    return {"current_key": key_preview}


@router.put("/key")
def update_api_key(update_data: dict, authorization: str = Header(None)):
    if not authorization or not verify_token(authorization):
        raise HTTPException(status_code=401, detail="Unauthorized")

    new_key = update_data.get("new_key")
    if not new_key or not str(new_key).startswith("sk-"):
        raise HTTPException(status_code=400, detail="Invalid key format")

    try:
        client = OpenAI(api_key=new_key)
        client.models.list()  # validate before persisting
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid or inactive API key")

    data = _load_admin_config()
    data["openai_api_key"] = new_key
    write_admin_data(data)

    return {"message": "OpenAI key updated successfully"}


@router.get("/verify-token")
def verify_admin_token(authorization: str = Header(None)):
    if not authorization or not verify_token(authorization):
        raise HTTPException(status_code=401, detail="Unauthorized")
    return {"message": "Token is valid"}

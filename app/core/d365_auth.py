import time
import requests
from app.core.config import settings

# _token_cache = {"access_token": None, "expires_at": 0}
_token_cache = {
    "d365": {
        "access_token": None,
        "expires_at": 0,
    },
    "powerbi": {
        "access_token": None,
        "expires_at": 0,
    },
}
def get_d365_token() -> str:
    now = int(time.time())
    if _token_cache["access_token"] and now < (_token_cache["expires_at"] - 60):
        return _token_cache["access_token"]

    token_url = f"https://login.microsoftonline.com/{settings.AAD_TENANT_ID}/oauth2/v2.0/token"
    # f"https://sndfs.hiqelectronics.com/{settings.AAD_TENANT_ID}/oauth2/token"
    # f"https://login.microsoftonline.com/{settings.AAD_TENANT_ID}/oauth2/v2.0/token"
    data = {
        "client_id": settings.D365_CLIENT_ID,
        "client_secret": settings.D365_CLIENT_SECRET,
        "grant_type": "client_credentials",
        "resource": settings.D365_RESOURCE,
    }

    resp = requests.post(token_url, data=data, timeout=settings.HTTP_TIMEOUT_SECONDS)
    resp.raise_for_status() 

    js = resp.json()
    access_token = js["access_token"]
    expires_in = int(js.get("expires_in", "3600"))

    _token_cache["access_token"] = access_token
    _token_cache["expires_at"] = now + expires_in
    return access_token


# ========== STEP 2: Get MSAL Token for Power BI (NEW) ==========
def get_powerbi_msal_token() -> str:
    """
    Get an app-only Microsoft Entra token for Power BI REST APIs.
    """

    now = int(time.time())
    cache = _token_cache["powerbi"]

    if (
        cache["access_token"]
        and now < cache["expires_at"] - 60
    ):
        return cache["access_token"]

    tenant_id = str(settings.POWERBI_TENANT_ID).strip()
    client_id = str(settings.POWERBI_CLIENT_ID).strip()
    client_secret = str(settings.POWERBI_CLIENT_SECRET).strip()

    if not tenant_id:
        raise RuntimeError("POWERBI_TENANT_ID is missing.")

    if not client_id:
        raise RuntimeError("POWERBI_CLIENT_ID is missing.")

    if not client_secret:
        raise RuntimeError("POWERBI_CLIENT_SECRET is missing.")

    token_url = (
        f"https://login.microsoftonline.com/"
        f"{tenant_id}/oauth2/v2.0/token"
    )

    data = {
        "client_id": client_id,
        "client_secret": client_secret,
        "grant_type": "client_credentials",
        "scope": (
            "https://analysis.windows.net/"
            "powerbi/api/.default"
        ),
    }

    try:
        response = requests.post(
            token_url,
            data=data,
            timeout=settings.HTTP_TIMEOUT_SECONDS,
        )
    except requests.RequestException as exc:
        raise RuntimeError(
            f"Unable to connect to Microsoft Entra: {exc}"
        ) from exc

    if not response.ok:
        try:
            error_body = response.json()
        except ValueError:
            error_body = response.text

        raise RuntimeError(
            "Power BI Entra authentication failed. "
            f"Status={response.status_code}, "
            f"TenantID={tenant_id}, "
            f"ClientID={client_id}, "
            f"Response={error_body}"
        )

    token_data = response.json()

    access_token = token_data.get("access_token")

    if not access_token:
        raise RuntimeError(
            f"access_token missing from response: {token_data}"
        )

    expires_in = int(token_data.get("expires_in", 3600))

    cache["access_token"] = access_token
    cache["expires_at"] = now + expires_in

    print(
        f"Power BI Entra token acquired. "
        f"Expires in {expires_in} seconds."
    )

    return access_token

# def get_powerbi_msal_token() -> str:
#     """Get token for Power BI service from Azure AD"""
#     now = int(time.time())
#     # Return cached token if still valid (with 60 sec buffer)
#     if _token_cache["powerbi"]["access_token"] and now < (_token_cache["powerbi"]["expires_at"] - 60):
#         return _token_cache["powerbi"]["access_token"]
 
#     # Azure AD token endpoint for Power BI
#     token_url = f"https://login.microsoftonline.com/{settings.POWERBI_TENANT_ID}/oauth2/v2.0/token"
#     data = {
#         "client_id": settings.POWERBI_CLIENT_ID,  # Same as D365, or different
#         "client_secret": settings.POWERBI_CLIENT_SECRET,
#         "grant_type": "client_credentials",
#         "scope": "https://analysis.windows.net/powerbi/api/.default",  # Power BI API scope
#     }
 
#     resp = requests.post(token_url, data=data, timeout=settings.HTTP_TIMEOUT_SECONDS)
#     resp.raise_for_status()
 
#     js = resp.json()
#     access_token = js["access_token"]
#     expires_in = int(js.get("expires_in", "3600"))
 
#     _token_cache["powerbi"]["access_token"] = access_token
#     _token_cache["powerbi"]["expires_at"] = now + expires_in
#     print(f"✅ Power BI MSAL Token cached (expires in {expires_in}s)")
#     return access_token
 
 
# ========== STEP 3: Generate Power BI Embed Token (NEW) ==========
def generate_powerbi_embed_token(report_id: str, workspace_id: str) -> str:
    """
    Generate embed token for Power BI report
    Uses MSAL token to call Power BI API
    """
    # Get MSAL token from Azure AD
    msal_token = get_powerbi_msal_token()
    # Call Power BI API to generate embed token
    api_url = f"https://api.powerbi.com/v1.0/myorg/groups/{workspace_id}/reports/{report_id}/GenerateToken"
    headers = {
        "Authorization": f"Bearer {msal_token}",
        "Content-Type": "application/json"
    }
    body = {
        "accessLevel": "View",
        "lifetimeMinutes": 60  # Token valid for 1 hour
    }
    resp = requests.post(api_url, headers=headers, json=body, timeout=settings.HTTP_TIMEOUT_SECONDS)
    resp.raise_for_status()
    embed_token = resp.json()["token"]
    print(f"✅ Power BI Embed Token generated")
    return embed_token
 
 
# ========== FAST API ENDPOINT ==========
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
 
router = APIRouter(prefix="/api/powerbi", tags=["powerbi"])
 
class TokenRequest(BaseModel):
    reportId: str
    workspaceId: str
 
@router.post("/token")
async def get_powerbi_token(request: TokenRequest):
    """
    Frontend calls this endpoint to get Power BI embed token
    Request:
    {
        "reportId": "f1475e35-663d-4c6a-bc67-0016f796640f",
        "workspaceId": "workspace-id-here"
    }
    Response:
    {
        "embedToken": "eyJ0eXAiOiJKV1QiL...",
        "embedUrl": "https://app.powerbi.com/reportEmbed?reportId=..."
    }
    """
    try:
        embed_token = generate_powerbi_embed_token(
            request.reportId,
            request.workspaceId
        )
        return {
            "embedToken": embed_token,
            "embedUrl": f"https://app.powerbi.com/reportEmbed?reportId={request.reportId}",
            "tokenType": "Aad"
        }
    except requests.exceptions.RequestException as e:
        raise HTTPException(status_code=500, detail=f"Power BI API error: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Token generation failed: {str(e)}")
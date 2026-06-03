"""
Discord OAuth2 authentication for the dashboard.
"""

import httpx
import asyncio
from fastapi import HTTPException
from itsdangerous import URLSafeTimedSerializer
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from bot.config import Config


class DiscordOAuth:
    """Discord OAuth2 handler."""
    
    API_ENDPOINT = "https://discord.com/api/v10"
    
    def __init__(self):
        # NOTE: We intentionally do NOT cache these at init time.
        # Config class vars are read once at module load, so use properties
        # to always pick up the correct Vercel env var values.
        self.serializer = URLSafeTimedSerializer(Config.DASHBOARD_SECRET_KEY)
        
        # Debug logging (masked)
        masked_secret = f"{Config.OAUTH2_CLIENT_SECRET[:4]}...{Config.OAUTH2_CLIENT_SECRET[-4:]}" if Config.OAUTH2_CLIENT_SECRET else "None"
        print(f"OAuth Init: Client ID: {Config.OAUTH2_CLIENT_ID}")
        print(f"OAuth Init: Redirect URI: {Config.OAUTH2_REDIRECT_URI}")
        print(f"OAuth Init: Client Secret: {masked_secret}")
    
    @property
    def client_id(self):
        return Config.OAUTH2_CLIENT_ID

    @property
    def client_secret(self):
        return Config.OAUTH2_CLIENT_SECRET

    @property
    def redirect_uri(self):
        return Config.OAUTH2_REDIRECT_URI
    
    def get_oauth_url(self, state: str = None, redirect_uri: str = None, scope: str = "identify guilds") -> str:
        """Get OAuth2 authorization URL for user login."""
        uri = redirect_uri or self.redirect_uri
        # Ensure scope is URL encoded conceptually, but practically spaces work in most browsers or use %20
        # converting spaces to %20 just in case
        scope_encoded = scope.replace(" ", "%20")
        
        url = (
            f"{self.API_ENDPOINT}/oauth2/authorize"
            f"?client_id={self.client_id}"
            f"&redirect_uri={uri}"
            f"&response_type=code"
            f"&scope={scope_encoded}"
        )
        if state:
            url += f"&state={state}"
        return url

    def get_bot_invite_url(self, guild_id: str = None, permissions: str = "8") -> str:
        """Get URL to invite bot to a server."""
        # Standard invite URL, does not use OAuth2 callback flow usually, 
        # but redirects to dashboard after invite if configured in Dev Portal.
        # We will use the redirect_uri to bring them back to dashboard if possible.
        
        url = (
            f"{self.API_ENDPOINT}/oauth2/authorize"
            f"?client_id={self.client_id}"
            f"&scope=bot%20applications.commands"
            f"&permissions={permissions}"
            f"&response_type=code" 
            f"&redirect_uri={self.redirect_uri}"
        )
        if guild_id:
            url += f"&guild_id={guild_id}&disable_guild_select=true"
        # We pass a state to know this was an invite
        url += f"&state=invite"
        
        return url
    
    async def exchange_code(self, code: str) -> dict:
        """Exchange authorization code for access token."""
        data = {
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": self.redirect_uri
        }
        
        headers = {
            "Content-Type": "application/x-www-form-urlencoded"
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.API_ENDPOINT}/oauth2/token",
                data=data,
                headers=headers
            )
            
            if response.status_code != 200:
                raise HTTPException(status_code=400, detail="Failed to exchange code")
            
            return response.json()
    
    async def get_user_info(self, access_token: str) -> dict:
        """Get user information from access token."""
        headers = {
            "Authorization": f"Bearer {access_token}"
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.API_ENDPOINT}/users/@me",
                headers=headers
            )
            
            if response.status_code != 200:
                raise HTTPException(status_code=400, detail="Failed to get user info")
            
            return response.json()
    
    async def get_user_guilds(self, access_token: str) -> list:
        """Get user's guilds from access token."""
        headers = {
            "Authorization": f"Bearer {access_token}"
        }
        
        async with httpx.AsyncClient() as client:
            # Try up to 3 times for rate limits
            for attempt in range(3):
                response = await client.get(
                    f"{self.API_ENDPOINT}/users/@me/guilds",
                    headers=headers
                )
                
                if response.status_code == 429:
                    try:
                        data = response.json()
                        retry_after = float(data.get("retry_after", 1.0))
                    except:
                        retry_after = 1.0
                        
                    print(f"Rate limited fetching guilds. Retrying in {retry_after}s...")
                    await asyncio.sleep(retry_after)
                    continue
                
                if response.status_code == 401:
                    raise HTTPException(status_code=401, detail="Unauthorized")
                    
                if response.status_code != 200:
                    print(f"Disord API Error: {response.status_code} - {response.text}")
                    raise HTTPException(status_code=400, detail=f"Failed to get guilds: {response.status_code} {response.text}")
                
                return response.json()
            
            # If we fall through here, we failed after retries
            raise HTTPException(status_code=429, detail="Rate limited. Please try again later.")
    
    def create_session_token(self, user_data: dict) -> str:
        """Create a session token."""
        return self.serializer.dumps(user_data)
    
    def verify_session_token(self, token: str, max_age: int = 86400) -> dict:
        """Verify and decode session token."""
        try:
            return self.serializer.loads(token, max_age=max_age)
        except:
            raise HTTPException(status_code=401, detail="Invalid or expired session")


# Create global OAuth instance
oauth = DiscordOAuth()

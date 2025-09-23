#!/usr/bin/env python3
"""
Strava Authentication Manager

This script handles automatic token refresh and OAuth flow for Strava API.
"""

import os
import json
import webbrowser
import click
import requests
from datetime import datetime, timedelta
from pathlib import Path

# Strava app credentials
CLIENT_ID = "172131"
CLIENT_SECRET = "YOUR_CLIENT_SECRET"  # You'll need to set this
REDIRECT_URI = "http://localhost:8080"


class StravaAuthManager:
    """Manages Strava authentication and token refresh."""

    def __init__(self, client_secret: str = None):
        self.client_secret = client_secret or os.getenv("STRAVA_CLIENT_SECRET")
        if not self.client_secret:
            raise ValueError(
                "Strava client secret is required. Set STRAVA_CLIENT_SECRET environment variable or pass it directly."
            )

        self.token_file = Path(".strava_tokens.json")
        self.load_tokens()

    def load_tokens(self):
        """Load tokens from file."""
        if self.token_file.exists():
            try:
                with open(self.token_file, "r") as f:
                    self.tokens = json.load(f)
            except (json.JSONDecodeError, FileNotFoundError):
                self.tokens = {}
        else:
            self.tokens = {}

    def save_tokens(self):
        """Save tokens to file."""
        with open(self.token_file, "w") as f:
            json.dump(self.tokens, f, indent=2)

    def is_token_valid(self) -> bool:
        """Check if current token is valid and not expired."""
        if not self.tokens.get("access_token"):
            return False

        expires_at = self.tokens.get("expires_at", 0)
        # Add 5 minute buffer to avoid edge cases
        return datetime.now().timestamp() < (expires_at - 300)

    def refresh_token(self) -> bool:
        """Refresh the access token using refresh token."""
        if not self.tokens.get("refresh_token"):
            return False

        try:
            response = requests.post(
                "https://www.strava.com/oauth/token",
                data={
                    "client_id": CLIENT_ID,
                    "client_secret": self.client_secret,
                    "refresh_token": self.tokens["refresh_token"],
                    "grant_type": "refresh_token",
                },
            )

            if response.status_code == 200:
                self.tokens.update(response.json())
                self.save_tokens()
                print("✅ Token refreshed successfully!")
                return True
            else:
                print(f"❌ Failed to refresh token: {response.status_code} - {response.text}")
                return False

        except Exception as e:
            print(f"❌ Error refreshing token: {e}")
            return False

    def get_valid_token(self) -> str:
        """Get a valid access token, refreshing if necessary."""
        if self.is_token_valid():
            return self.tokens["access_token"]

        print("🔄 Token expired, attempting to refresh...")
        if self.refresh_token():
            return self.tokens["access_token"]

        print("❌ Could not refresh token. Please re-authorize.")
        return None

    def start_oauth_flow(self) -> str:
        """Start the OAuth flow and return authorization URL."""
        auth_url = f"https://www.strava.com/oauth/authorize?client_id={CLIENT_ID}&redirect_uri={REDIRECT_URI}&response_type=code&scope=read,activity:read,activity:write"
        return auth_url

    def exchange_code_for_token(self, authorization_code: str) -> bool:
        """Exchange authorization code for access token."""
        try:
            response = requests.post(
                "https://www.strava.com/oauth/token",
                data={
                    "client_id": CLIENT_ID,
                    "client_secret": self.client_secret,
                    "code": authorization_code,
                    "grant_type": "authorization_code",
                },
            )

            if response.status_code == 200:
                self.tokens = response.json()
                self.save_tokens()
                print("✅ Successfully obtained new tokens!")
                return True
            else:
                print(
                    f"❌ Failed to exchange code for token: {response.status_code} - {response.text}"
                )
                return False

        except Exception as e:
            print(f"❌ Error exchanging code for token: {e}")
            return False

    def get_access_token(self) -> str:
        """Get a valid access token, handling refresh automatically."""
        token = self.get_valid_token()
        if token:
            return token

        # If we can't refresh, need to re-authorize
        print("🔑 Need to re-authorize. Starting OAuth flow...")
        auth_url = self.start_oauth_flow()
        print(f"Please visit: {auth_url}")
        print("After authorizing, you'll be redirected to a localhost URL.")
        print("Copy the 'code' parameter from that URL and run:")
        print("python strava_auth.py authorize --code YOUR_CODE")

        return None


@click.command()
@click.option("--client-secret", help="Strava app client secret")
@click.option("--authorize", is_flag=True, help="Start OAuth authorization flow")
@click.option("--code", help="Authorization code from OAuth flow")
@click.option("--refresh", is_flag=True, help="Refresh the current token")
@click.option("--status", is_flag=True, help="Check token status")
def main(client_secret, authorize, code, refresh, status):
    """Manage Strava authentication."""

    try:
        auth_manager = StravaAuthManager(client_secret)
    except ValueError as e:
        print(f"❌ {e}")
        print("Set STRAVA_CLIENT_SECRET environment variable or use --client-secret")
        return

    if status:
        if auth_manager.is_token_valid():
            expires_at = datetime.fromtimestamp(auth_manager.tokens.get("expires_at", 0))
            print(f"✅ Token is valid, expires at: {expires_at}")
        else:
            print("❌ Token is invalid or expired")
        return

    if refresh:
        if auth_manager.refresh_token():
            print("✅ Token refreshed successfully!")
        else:
            print("❌ Failed to refresh token")
        return

    if authorize:
        auth_url = auth_manager.start_oauth_flow()
        print(f"🔗 Opening authorization URL: {auth_url}")
        webbrowser.open(auth_url)
        print("\nAfter authorizing, run:")
        print("python strava_auth.py --code YOUR_AUTHORIZATION_CODE")
        return

    if code:
        if auth_manager.exchange_code_for_token(code):
            print("✅ Authorization successful!")
            print("Your tokens have been saved to .strava_tokens.json")
            print("You can now use the sync tool with automatic token management.")
        else:
            print("❌ Authorization failed")
        return

    # Default: try to get a valid token
    token = auth_manager.get_access_token()
    if token:
        print(f"✅ Valid token: {token[:20]}...")
    else:
        print("❌ No valid token available")


if __name__ == "__main__":
    main()

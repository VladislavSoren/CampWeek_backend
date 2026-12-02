"""Получение профиля VK через асинхронный клиент с таймаутом."""

import httpx
from fastapi import HTTPException


async def fetch_profile(
    token_url: str,
    user_url: str,
    code: str,
    redirect_uri: str,
    *,
    client: httpx.AsyncClient | None = None,
) -> dict:
    async def fetch(http: httpx.AsyncClient) -> dict:
        try:
            token_endpoint = httpx.URL(token_url).copy_merge_params(
                {
                    "redirect_uri": redirect_uri,
                    "code": code,
                    "scope": "offline",
                }
            )
            response = await http.get(token_endpoint, timeout=10)
            response.raise_for_status()
            token = response.json()["access_token"]
            endpoint = httpx.URL(user_url).copy_merge_params(
                {
                    "access_token": token,
                    "fields": "sex,city,bdate",
                }
            )
            response = await http.get(endpoint, timeout=10)
            response.raise_for_status()
            profiles = response.json()["response"]
            if (
                not isinstance(profiles, list)
                or not profiles
                or not isinstance(profiles[0], dict)
            ):
                raise ValueError("Profile missing")
            return profiles[0]
        except (httpx.HTTPError, ValueError, KeyError, TypeError) as error:
            raise HTTPException(
                status_code=502, detail="VK API temporarily unavailable"
            ) from error

    if client is not None:
        return await fetch(client)
    async with httpx.AsyncClient() as http:
        return await fetch(http)

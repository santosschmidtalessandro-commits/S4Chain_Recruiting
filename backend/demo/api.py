"""Thin client for the REST API. The demo never touches the database directly."""

import os
from typing import Any

import httpx
import streamlit as st

BASE_URL = os.environ.get("APP_API_URL", "http://127.0.0.1:8000")


class ApiError(Exception):
    pass


@st.cache_resource
def _client() -> httpx.Client:
    return httpx.Client(base_url=BASE_URL, timeout=15)


def _message(response: httpx.Response) -> str:
    try:
        detail = response.json().get("detail")
    except ValueError:
        return f"The API answered {response.status_code}."
    if isinstance(detail, list):
        return "; ".join(f"{'.'.join(str(p) for p in d.get('loc', [])[1:])}: {d.get('msg')}" for d in detail)
    return str(detail)


def call(method: str, path: str, **kwargs: Any) -> Any:
    try:
        response = _client().request(method, f"/api/v1{path}", **kwargs)
    except httpx.TransportError as error:
        raise ApiError(f"The API does not answer at {BASE_URL}. Start it with: python run.py") from error
    if response.is_error:
        raise ApiError(_message(response))
    return response.json() if response.content else None


def get(path: str, **params: Any) -> Any:
    return call("GET", path, params={k: v for k, v in params.items() if v not in (None, "")})


def post(path: str, body: Any = None) -> Any:
    return call("POST", path, json=body)


def patch(path: str, body: dict) -> Any:
    return call("PATCH", path, json=body)


def delete(path: str) -> None:
    call("DELETE", path)

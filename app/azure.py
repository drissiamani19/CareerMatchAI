"""Small Azure OpenAI v1 adapter. No credentials or CV contents in exceptions."""
import os
import re

import httpx
import numpy as np


class ServiceError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


def embeddings(texts: list[str]) -> np.ndarray:
    endpoint = os.getenv("AZURE_OPENAI_ENDPOINT", "").strip().rstrip("/")
    deployment = os.getenv("AZURE_OPENAI_EMBEDDING_DEPLOYMENT", "").strip()
    key = os.getenv("AZURE_OPENAI_API_KEY", "").strip()
    allowed = r"https://[a-zA-Z0-9-]+\.(openai\.azure\.com|services\.ai\.azure\.com)"
    if not (re.fullmatch(allowed, endpoint) and deployment and key and key.isascii() and key.isprintable()):
        raise ServiceError(503, "Check Azure endpoint, embedding deployment and key.")
    try:
        response = httpx.post(
            endpoint + "/openai/v1/embeddings",
            json={"model": deployment, "input": texts, "encoding_format": "float"},
            headers={"api-key": key},
            timeout=25.0,
            follow_redirects=False,
        )
        if response.status_code == 429:
            raise ServiceError(503, "Azure quota or rate limit reached. Try again later.")
        response.raise_for_status()
        rows = sorted(response.json()["data"], key=lambda row: row["index"])
        if [row["index"] for row in rows] != list(range(len(texts))):
            raise ValueError
        vectors = np.asarray([row["embedding"] for row in rows], dtype=float)
        if (vectors.ndim != 2 or not np.isfinite(vectors).all()
                or not np.all(np.linalg.norm(vectors, axis=1) > 0)):
            raise ValueError
        return vectors
    except httpx.TimeoutException:
        raise ServiceError(504, "Azure embedding request timed out.") from None
    except (httpx.HTTPError, KeyError, TypeError, ValueError, OverflowError):
        raise ServiceError(502, "Azure embedding request failed. Check deployment and access.") from None

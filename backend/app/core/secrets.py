"""Secret Manager reference resolver.

Values in configuration that look like `sm://projects/<proj>/secrets/<name>/versions/<v>`
are resolved at startup and the resolved material never touches logs.
"""
from __future__ import annotations

from typing import Any


def is_secret_ref(value: str) -> bool:
    return isinstance(value, str) and value.startswith("sm://")


async def resolve_secret(ref: str) -> str:
    """Resolve a Secret Manager URI to its payload string."""
    if not is_secret_ref(ref):
        return ref
    resource = ref[len("sm://") :]

    # Lazy import to keep test environments hermetic.
    from google.cloud.secretmanager import SecretManagerServiceAsyncClient  # type: ignore

    client = SecretManagerServiceAsyncClient()
    resp: Any = await client.access_secret_version(request={"name": resource})
    return resp.payload.data.decode("utf-8")

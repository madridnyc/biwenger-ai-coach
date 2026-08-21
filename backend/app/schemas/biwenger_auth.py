from typing import Any

from pydantic import BaseModel


class BiwengerLoginResponse(BaseModel):
    authenticated: bool
    account: dict[str, Any]
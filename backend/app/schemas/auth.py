from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    token: str = Field(min_length=1, max_length=512)


class SessionStatus(BaseModel):
    authenticated: bool

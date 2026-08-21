from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RegisterRequest(BaseModel):
    username: str = Field(
        min_length=3,
        max_length=100,
        examples=["david"],
    )

    email: EmailStr

    password: str = Field(
        min_length=8,
        max_length=128,
        examples=["Password123!"],
    )


class LoginRequest(BaseModel):
    email: EmailStr

    password: str = Field(
        min_length=8,
        max_length=128,
    )


class LeagueMembershipSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    league_id: int
    external_id: int | None
    team_name: str | None


class UserResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int
    username: str
    email: EmailStr
    is_active: bool
    is_superuser: bool
    league_memberships: list[LeagueMembershipSummary] = Field(
        default_factory=list
    )


class RegisterResponse(BaseModel):
    message: str
    user: UserResponse


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

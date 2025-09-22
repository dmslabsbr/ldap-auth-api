from typing import List, Optional
from pydantic import BaseModel


class AuthRequest(BaseModel):
    username: str
    password: str


class AdInfo(BaseModel):
    dn: Optional[str] = None
    cn: Optional[str] = None
    sn: Optional[str] = None
    displayName: Optional[str] = None
    name: Optional[str] = None
    employeeID: Optional[str] = None
    sAMAccountName: Optional[str] = None
    mail: Optional[str] = None
    title: Optional[str] = None
    userPrincipalName: Optional[str] = None
    memberOf: Optional[List[str]] = None


class AuthResponse(BaseModel):
    authenticated: bool
    info: Optional[AdInfo] = None

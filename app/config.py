from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    app_name: str = Field(default="LDAP Auth API")

    # LDAP configuration
    ldap_server_uri: str = Field(default="ldaps://ldap.example.com:636")
    ldap_use_ssl: bool = Field(default=True)
    ldap_timeout_seconds: int = Field(default=10)
    ldap_bind_dn: str = Field(default="cn=service,dc=example,dc=com")
    ldap_bind_password: str = Field(default="change-me")
    ldap_user_base_dn: str = Field(default="ou=people,dc=example,dc=com")
    ldap_search_attribute: str = Field(default="uid")  # e.g., uid or sAMAccountName
    ldap_domain: str = Field(default="")  # Optional AD domain for direct binds

    # Rate limiting (fixed window)
    rate_limit_ip_count: int = Field(default=20)
    rate_limit_ip_window_seconds: int = Field(default=60)
    rate_limit_user_ip_count: int = Field(default=10)
    rate_limit_user_ip_window_seconds: int = Field(default=60)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

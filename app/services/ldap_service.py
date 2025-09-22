from typing import Optional, Tuple, Dict, Any, List
import logging
import os

from ldap3 import ALL, Connection, Server, SUBTREE

from app.config import Settings


logger = logging.getLogger(__name__)


class LdapService:
    """Service to authenticate users against an LDAP directory."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def _build_server(self) -> Server:
        return Server(
            self._settings.ldap_server_uri,
            use_ssl=self._settings.ldap_use_ssl,
            get_info=ALL,
            connect_timeout=self._settings.ldap_timeout_seconds,
        )

    def _extract_attributes(self, conn: Connection, dn: str) -> Dict[str, Any]:
        attrs = [
            "dn",
            "cn",
            "sn",
            "displayName",
            "name",
            "employeeID",
            "sAMAccountName",
            "mail",
            "title",
            "userPrincipalName",
            "memberOf",
        ]
        try:
            if conn.search(search_base=dn, search_filter="(objectClass=*)", search_scope=SUBTREE, attributes=attrs, size_limit=1):
                if conn.entries:
                    entry = conn.entries[0]
                    result: Dict[str, Any] = {"dn": dn}
                    for a in attrs:
                        if a == "dn":
                            continue
                        try:
                            val = entry[a].value
                            if isinstance(val, (list, tuple)):
                                val = list(val)
                            result[a] = val
                        except Exception:
                            pass
                    return result
        except Exception:
            return {"dn": dn}
        return {"dn": dn}

    def _discover_search_bases(self, conn: Connection) -> List[str]:
        bases: List[str] = []
        # Prefer configured base if set
        if self._settings.ldap_user_base_dn:
            bases.append(self._settings.ldap_user_base_dn)
        # Try server info naming contexts and RootDSE
        try:
            # From server info (may be populated)
            naming_contexts = []
            try:
                naming_contexts = list(getattr(conn.server.info, "naming_contexts", []) or [])
            except Exception:
                naming_contexts = []
            for nc in naming_contexts:
                if nc and nc not in bases:
                    bases.append(nc)
            # RootDSE query
            if conn.search("", "(objectClass=*)", search_scope="BASE", attributes=[
                "defaultNamingContext",
                "rootDomainNamingContext",
                "namingContexts",
            ]):
                if conn.entries:
                    e = conn.entries[0]
                    for attr in ["defaultNamingContext", "rootDomainNamingContext", "namingContexts"]:
                        try:
                            val = e[attr].value
                            if isinstance(val, (list, tuple)):
                                for v in val:
                                    if v and v not in bases:
                                        bases.append(v)
                            else:
                                if val and val not in bases:
                                    bases.append(val)
                        except Exception:
                            continue
        except Exception:
            pass
        return bases

    def authenticate(self, username: str, password: str) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        """Return (ok, reason, attributes). Does not raise on invalid creds."""
        server = self._build_server()

        if not password:
            return False, "missing_password", None

        service_bind_configured = bool(
            self._settings.ldap_bind_dn
            and self._settings.ldap_bind_password
            and self._settings.ldap_bind_password.lower() != "change-me"
        )

        try:
            if service_bind_configured:
                # 1) Service bind
                with Connection(
                    server,
                    user=self._settings.ldap_bind_dn,
                    password=self._settings.ldap_bind_password,
                    auto_bind=True,
                ) as conn:
                    # 2) Search user DN using configured and discovered bases
                    search_filter = f"({self._settings.ldap_search_attribute}={username})"
                    user_dn = None
                    for base in self._discover_search_bases(conn):
                        try:
                            if conn.search(
                                search_base=base,
                                search_filter=search_filter,
                                search_scope=SUBTREE,
                                attributes=["cn"],
                                size_limit=1,
                            ) and conn.entries:
                                user_dn = conn.entries[0].entry_dn  # type: ignore[assignment]
                                break
                        except Exception:
                            continue
                    if not user_dn:
                        return False, "user_not_found", None

                # 3) Try user bind using DN and fetch attributes
                try:
                    with Connection(server, user=user_dn, password=password, auto_bind=True) as user_conn:
                        info = self._extract_attributes(user_conn, user_dn)
                        return True, "ok", info
                except Exception:
                    return False, "invalid_credentials", None
            else:
                # Direct bind path using multiple candidate identities
                domain = os.getenv("LDAP_DOMAIN", "").strip()
                candidates = [username]
                if domain:
                    candidates.append(f"{username}@{domain}")
                    candidates.append(f"{domain}\\{username}")
                # Deduplicate
                seen = set()
                unique_candidates = []
                for ident in candidates:
                    if ident not in seen:
                        unique_candidates.append(ident)
                        seen.add(ident)

                for ident in unique_candidates:
                    try:
                        with Connection(server, user=ident, password=password, auto_bind=True) as user_conn:
                            # Discover bases and try to resolve DN
                            bases = self._discover_search_bases(user_conn)
                            upn = ident if "@" in ident else (f"{username}@{domain}" if domain else username)
                            short = username.split("@")[0]
                            filters = [
                                f"(userPrincipalName={upn})",
                                f"(sAMAccountName={short})",
                                f"({self._settings.ldap_search_attribute}={short})",
                                f"(mail={upn})",
                            ]
                            or_filter = f"(|{''.join(filters)})"

                            user_dn = None
                            for base in bases:
                                try:
                                    if user_conn.search(
                                        search_base=base,
                                        search_filter=or_filter,
                                        search_scope=SUBTREE,
                                        attributes=["cn"],
                                        size_limit=1,
                                    ) and user_conn.entries:
                                        user_dn = user_conn.entries[0].entry_dn  # type: ignore[assignment]
                                        break
                                except Exception:
                                    continue

                            if user_dn:
                                try:
                                    info = self._extract_attributes(user_conn, user_dn)
                                except Exception:
                                    info = {"dn": user_dn}
                            else:
                                info = {"dn": ident}
                            return True, "ok", info
                    except Exception:
                        continue
                return False, "invalid_credentials", None
        except Exception as exc:  # network, timeout, misconfig, etc.
            logger.exception("LDAP error during authentication: %s", type(exc).__name__)
            return False, "ldap_error", None

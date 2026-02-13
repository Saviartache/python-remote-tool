"""Active Directory integration via ldap3.

Implements the IActiveDirectoryService protocol and provides helper
functions for OU browsing used by the AD path picker widget.
"""

import os
from typing import Callable, List, Optional

from ldap3 import ALL, Connection, LEVEL, NTLM, Server, SUBTREE

from src.domain.protocols import ConsoleLogger, ILogger


# ── Helpers ──────────────────────────────────────────────────────────────────


def _domain_to_base_dn(domain: str) -> str:
    parts = [p for p in domain.split(".") if p]
    return ",".join(f"DC={p}" for p in parts)


def _get_domain_name() -> Optional[str]:
    return os.environ.get("USERDNSDOMAIN") or os.environ.get("USERDOMAIN")


def _bind_connection(
    server: Server,
    username: Optional[str],
    password: Optional[str],
    domain: Optional[str],
    use_ntlm: bool,
) -> Connection:
    if not username or not password:
        raise ValueError("Для подключения к AD укажите пользователя и пароль")

    user_value = username.strip()
    if "\\" in user_value or "@" in user_value:
        user_name = user_value
    else:
        domain_value = (domain or "").strip()
        if not domain_value:
            raise ValueError("Укажите домен для входа в AD")
        user_name = f"{user_value}@{domain_value}"

    if use_ntlm:
        if "\\" not in user_name:
            user_name = user_name.replace("@", "\\", 1)
        return Connection(
            server, user=user_name, password=password,
            authentication=NTLM, auto_bind=True,
        )

    return Connection(
        server,
        user=user_name.replace("\\", "@", 1),
        password=password,
        auto_bind=True,
    )


# ── Public functions (used by AD picker widget) ─────────────────────────────


def open_ad_connection(
    domain: str,
    username: str,
    password: str,
    use_ntlm: bool = False,
) -> Connection:
    if not domain:
        raise ValueError("Укажите домен для подключения к AD")
    server = Server(domain, get_info=None, connect_timeout=5)
    return _bind_connection(server, username, password, domain, use_ntlm)


def list_child_ous(conn: Connection, base_dn: str) -> List[str]:
    if not base_dn:
        return []
    conn.search(
        search_base=base_dn,
        search_filter="(objectClass=organizationalUnit)",
        search_scope=LEVEL,
        attributes=["distinguishedName", "ou"],
    )
    return [str(e.entry_dn) for e in conn.entries if str(e.entry_dn)]


def build_base_dn_from_selected(base_dn: str, selected_dns: List[str]) -> str:
    base = base_dn.strip()
    if not selected_dns:
        return base
    return ";".join(sorted(set(selected_dns)))


# ── Search helpers ───────────────────────────────────────────────────────────


def _search_computers(conn: Connection, base_dn: str) -> List[dict]:
    conn.search(
        search_base=base_dn,
        search_filter="(objectClass=computer)",
        search_scope=SUBTREE,
        attributes=["name", "cn", "managedBy"],
    )
    computers: List[dict] = []
    for entry in conn.entries:
        name = ""
        try:
            name = str(entry.name.value or "")
        except Exception:
            pass
        if not name:
            try:
                name = str(entry.cn.value or "")
            except Exception:
                pass
        if name.endswith("$"):
            name = name[:-1]

        manager = ""
        try:
            managed_by = str(entry.managedBy.value or "")
            if managed_by:
                for part in managed_by.split(","):
                    if part.strip().upper().startswith("CN="):
                        manager = part.strip()[3:]
                        break
        except Exception:
            pass

        if name:
            computers.append({"name": name, "manager": manager})
    return computers


# ── Service class ────────────────────────────────────────────────────────────


class ActiveDirectoryService:
    """Concrete IActiveDirectoryService implementation."""

    def fetch_workstations(
        self,
        username: Optional[str] = None,
        password: Optional[str] = None,
        domain: Optional[str] = None,
        base_dn: Optional[str] = None,
        use_ntlm: bool = False,
        logger: Optional[ILogger] = None,
    ) -> List[dict]:
        _log = logger or ConsoleLogger()

        domain_value = (domain or "").strip() or _get_domain_name()
        if not domain_value:
            raise ValueError("Укажите домен для подключения к AD")

        base_dn_value = (base_dn or "").strip()
        if not base_dn_value:
            base_dn_value = _domain_to_base_dn(domain_value)

        _log.log(f"[1/4] Подключение к серверу AD: {domain_value}", "grey")
        _log.log(f"[1/4] Базовый DN: {base_dn_value}", "grey")

        conn = open_ad_connection(
            domain=domain_value,
            username=username or "",
            password=password or "",
            use_ntlm=use_ntlm,
        )

        search_bases = [b.strip() for b in base_dn_value.split(";") if b.strip()]
        _log.log(f"[2/4] Базовых DN: {len(search_bases)}", "grey")

        target_ous = search_bases
        if not target_ous:
            raise ValueError("Не найдены OU для поиска")

        _log.log(f"[3/4] OU для поиска: {len(target_ous)}", "grey")
        computers: List[dict] = []
        for idx, ou_dn in enumerate(target_ous, start=1):
            _log.log(f"[3/4] Поиск ПК в OU {idx}/{len(target_ous)}", "grey")
            computers.extend(_search_computers(conn, ou_dn))

        unique_dict: dict = {}
        for comp in computers:
            if comp["name"] not in unique_dict:
                unique_dict[comp["name"]] = comp

        unique = sorted(
            unique_dict.values(),
            key=lambda x: (
                x["manager"].lower() if x["manager"] else "zzz",
                x["name"].lower(),
            ),
        )
        _log.log(f"[4/4] Найдено компьютеров: {len(unique)}", "grey")
        return unique

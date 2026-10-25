# -*- coding: utf-8 -*-
"""
ByteDance / Douyin User Authentication & Session Credential Manager (v40.5.0)
=============================================================================
Manages user authentication credentials, session persistence, and login tokens:
- sessionid (ByteDance core account session cookie)
- uid / sec_user_id (User identity tokens)
- passport_csrf_token (Cross-site request forgery defense token)
- sid_guard / sid_tt (Secondary security tokens)
- Extensible custom cookie and header attributes
"""

from dataclasses import dataclass, field
from typing import Dict, Optional


@dataclass
class UserSession:
    """
    Industrial container for Douyin user login authentication credentials.
    Can be dynamically attached to the UnifiedDispatcher to execute authenticated requests.
    """
    session_id: Optional[str] = None
    uid: Optional[str] = None
    sec_uid: Optional[str] = None
    passport_csrf_token: Optional[str] = None
    sid_guard: Optional[str] = None
    sid_tt: Optional[str] = None
    custom_cookies: Dict[str, str] = field(default_factory=dict)

    def is_authenticated(self) -> bool:
        """Returns True if a valid session ID is present."""
        return bool(self.session_id and len(self.session_id) > 10)

    def to_cookie_dict(self) -> Dict[str, str]:
        """Assembles user session authentication cookies into a dictionary."""
        cookies: Dict[str, str] = {}
        if self.session_id:
            cookies["sessionid"] = self.session_id
            cookies["sessionid_ss"] = self.session_id
        if self.uid:
            cookies["uid_tt"] = self.uid
            cookies["uid_tt_ss"] = self.uid
        if self.passport_csrf_token:
            cookies["passport_csrf_token"] = self.passport_csrf_token
            cookies["passport_csrf_token_default"] = self.passport_csrf_token
        if self.sid_guard:
            cookies["sid_guard"] = self.sid_guard
        if self.sid_tt:
            cookies["sid_tt"] = self.sid_tt
        if self.custom_cookies:
            cookies.update(self.custom_cookies)
        return cookies

    def to_cookie_header(self) -> str:
        """Assembles user cookies into standard HTTP 'Cookie' header string."""
        cookie_dict = self.to_cookie_dict()
        return "; ".join(f"{k}={v}" for k, v in cookie_dict.items())

    def update_from_headers(self, headers: Dict[str, str]) -> None:
        """Parses response 'Set-Cookie' headers to refresh session credentials automatically."""
        set_cookie = headers.get("set-cookie") or headers.get("Set-Cookie")
        if not set_cookie:
            return

        for chunk in set_cookie.split(";"):
            part = chunk.strip()
            if "=" not in part:
                continue
            key, val = part.split("=", 1)
            key = key.strip()
            val = val.strip()

            if key in ("sessionid", "sessionid_ss"):
                self.session_id = val
            elif key in ("uid_tt", "uid_tt_ss"):
                self.uid = val
            elif key in ("passport_csrf_token", "passport_csrf_token_default"):
                self.passport_csrf_token = val
            elif key == "sid_guard":
                self.sid_guard = val
            elif key == "sid_tt":
                self.sid_tt = val
            else:
                if not any(k in key.lower() for k in ("path", "domain", "expires", "max-age", "samesite", "httponly", "secure")):
                    self.custom_cookies[key] = val


if __name__ == "__main__":
    session = UserSession(session_id="abc123xyz890", uid="10086", passport_csrf_token="csrf_token_123")
    print(f"[+] User Authenticated: {session.is_authenticated()}")
    print(f"[+] Formatted Cookie Header: {session.to_cookie_header()}")
    assert "sessionid=abc123xyz890" in session.to_cookie_header()
    print("[+] UserSession Self-Test PASSED!")

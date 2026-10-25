# -*- coding: utf-8 -*-
"""
ByteDance / Douyin High-Level Industrial Client (v40.5.0)
========================================================
Provides high-level, business-oriented Python APIs for upstream applications:
- get_aweme_detail(): Video detail parsing (author, statistics, play URL)
- get_hot_search(): Real-time trending searches leaderboard
- search_suggest(): Instant search autocomplete suggestions
- search_general(): General keyword search
- get_comments(): Video comments pagination
- set_user_session(): Dynamic user authentication injection
- switch_device(): Instant hardware fingerprint switching
- register_device(): Fresh device provisioning
"""

from typing import Any, Dict, List, Optional

try:
    from ..core import UnifiedDispatcher, UserSession, get_logger
except ImportError:
    from core import UnifiedDispatcher, UserSession, get_logger

logger = get_logger("DouyinClient")


class DouyinClient:
    """
    High-level, production-grade Douyin API Client.
    """

    def __init__(
        self,
        device_name: str = "default",
        user_session: Optional[UserSession] = None,
        proxy: Optional[str] = None,
        timeout: int = 10
    ):
        """
        Initializes the Douyin Client.

        Args:
            device_name: Saved device identity name in fingerprints/devices/ (e.g. 'huawei_mate60', 'default').
            user_session: Optional authenticated UserSession.
            proxy: Optional HTTP/HTTPS network proxy.
            timeout: Network request timeout in seconds.
        """
        self.dispatcher = UnifiedDispatcher(
            device_name=device_name,
            user_session=user_session,
            proxy=proxy,
            timeout=timeout
        )

    # --------------------------------------------------------------------------
    # Device & Authentication Management
    # --------------------------------------------------------------------------

    def switch_device(self, device_name: str) -> bool:
        """
        Switches the client's active device hardware profile.

        Args:
            device_name: Device name (stem of .json file in fingerprints/devices/).
        """
        return self.dispatcher.switch_device(device_name)

    def set_user_session(
        self,
        session_id: str,
        uid: Optional[str] = None,
        sec_uid: Optional[str] = None,
        passport_csrf_token: Optional[str] = None
    ) -> None:
        """
        Injects or updates user login credentials.
        """
        self.dispatcher.set_user_session(
            session_id=session_id,
            uid=uid,
            sec_uid=sec_uid,
            passport_csrf_token=passport_csrf_token
        )

    def register_device(
        self,
        model_name: str = "huawei_mate60",
        app_version: str = "douyin_v40",
        save_name: Optional[str] = None,
        random_suffix: bool = False
    ) -> Dict[str, Any]:
        """
        Provisions and registers a fresh mobile device identity.

        Args:
            model_name: Hardware model template (e.g. 'huawei_mate60', 'xiaomi_14', 'pixel_4').
            app_version: Application version preset (default: 'douyin_v40').
            save_name: Optional custom filename stem in fingerprints/devices/.
            random_suffix: If True, appends a random 4-char hex suffix (e.g. 'xiaomi_14_a8f1')
                           to distinguish multiple instances of the same brand/model and avoid overwriting.

        Returns:
            Dictionary containing the registered device profile (DID, IID, device_token, odin_tt, etc.).
        """
        return self.dispatcher.register_new_device(
            model_name=model_name,
            app_version=app_version,
            save_name=save_name,
            random_suffix=random_suffix
        )

    # --------------------------------------------------------------------------
    # Business API Endpoints
    # --------------------------------------------------------------------------

    def get_aweme_detail(self, aweme_id: str) -> Optional[Dict[str, Any]]:
        """
        Fetches comprehensive video detail including author, metrics, and direct CDN play URLs.

        Endpoint: /aweme/v1/aweme/detail/
        """
        endpoint = "https://aweme.snssdk.com/aweme/v1/aweme/detail/"
        params = {"aweme_id": str(aweme_id)}
        try:
            resp = self.dispatcher.dispatch("GET", endpoint, params=params)
            if resp.status_code == 200:
                if not resp.text.strip():
                    logger.warning(f"get_aweme_detail returned empty response for {aweme_id}")
                    return None
                data = resp.json()
                aweme_detail = data.get("aweme_detail", {})
                desc = aweme_detail.get("desc", "")
                author = aweme_detail.get("author", {}).get("nickname", "")
                logger.info(f"Resolved aweme {aweme_id} detail: '{desc[:30]}...' by {author}")
                return data
            else:
                logger.warning(f"get_aweme_detail returned HTTP {resp.status_code}")
                return None
        except Exception as e:
            logger.error(f"Error fetching aweme detail ({aweme_id}): {e}")
            return None

    def get_hot_search(self) -> Optional[Dict[str, Any]]:
        """
        Fetches the official real-time trending search leaderboard.

        Endpoint: /aweme/v1/hot/search/list/
        """
        endpoint = "https://aweme.snssdk.com/aweme/v1/hot/search/list/"
        params = {"detail_list": "1"}
        try:
            resp = self.dispatcher.dispatch("GET", endpoint, params=params)
            if resp.status_code == 200:
                if not resp.text.strip():
                    logger.warning("get_hot_search returned empty response")
                    return None
                data = resp.json()
                count = len(data.get("data", {}).get("word_list", []))
                logger.info(f"Retrieved {count} real-time trending search keywords")
                return data
            else:
                logger.warning(f"get_hot_search returned HTTP {resp.status_code}")
                return None
        except Exception as e:
            logger.error(f"Error fetching hot search: {e}")
            return None

    def search_suggest(self, keyword: str) -> Optional[Dict[str, Any]]:
        """
        Fetches real-time search suggestion keywords for given query.

        Endpoint: /aweme/v1/search/sug/
        """
        endpoint = "https://aweme.snssdk.com/aweme/v1/search/sug/"
        params = {
            "keyword": str(keyword),
            "source": "search_history",
            "is_from_history": "0",
            "search_position": "general",
        }
        try:
            resp = self.dispatcher.dispatch("GET", endpoint, params=params)
            if resp.status_code == 200:
                if not resp.text.strip():
                    logger.warning(f"search_suggest returned empty response for query '{keyword}'")
                    return None
                data = resp.json()
                sug_list = data.get("sug_list", [])
                logger.info(f"Retrieved {len(sug_list)} suggestion keywords for query '{keyword}'")
                return data
            else:
                logger.warning(f"search_suggest returned HTTP {resp.status_code}")
                return None
        except Exception as e:
            logger.error(f"Error fetching search suggest ({keyword}): {e}")
            return None

    def get_comments(
        self,
        aweme_id: str,
        cursor: int = 0,
        count: int = 20
    ) -> Optional[Dict[str, Any]]:
        """
        Fetches video comment list with pagination.

        Endpoint: /aweme/v1/comment/list/
        """
        endpoint = "https://aweme.snssdk.com/aweme/v1/comment/list/"
        params = {
            "aweme_id": str(aweme_id),
            "cursor": str(cursor),
            "count": str(count),
            "insert_ids": "",
            "comment_style": "2",
        }
        try:
            resp = self.dispatcher.dispatch("GET", endpoint, params=params)
            if resp.status_code == 200:
                if not resp.text.strip():
                    logger.info(f"Comments endpoint returned HTTP 200 with empty body for aweme {aweme_id}")
                    return {"status_code": 0, "comments": [], "total": 0, "has_more": 0}
                data = resp.json()
                data["comments"] = data.get("comments") or []
                comments = data["comments"]
                total = data.get("total", 0)
                logger.info(f"Retrieved {len(comments)} comments for aweme {aweme_id} (Total recorded: {total})")
                return data
            else:
                logger.warning(f"get_comments returned HTTP {resp.status_code}")
                return None
        except Exception as e:
            logger.error(f"Error fetching comments ({aweme_id}): {e}")
            return None


if __name__ == "__main__":
    client = DouyinClient()
    hot = client.get_hot_search()
    assert hot is not None
    print("[+] DouyinClient Self-Test PASSED!")

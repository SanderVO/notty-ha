"""Thin async client for api.nottycat.com.

Headers and payloads mirror what the Android app sends (recovered from the
Dart snapshot), because the backend is picky about them.
"""
from __future__ import annotations

from typing import Any

import aiohttp

from .const import (
    API_BASE,
    BAG_CYCLE_RANGE,
    LITTER_CYCLE_RANGE,
    ONE_KEY_ACTIONS,
    APP_USER_AGENT,
    APP_VERSION_NUMBER,
    CLIENT_ID,
    CODE_TYPE_ID_LOGIN,
    DEFAULT_REGION,
    FEEDER,
    LITTER,
    LOGIN_DEVICE_ID,
    REMINDER_DISABLE,
    REMINDER_ENABLE,
    REMINDER_UPDATE,
    WATER,
)


class NottyError(Exception):
    """Base error."""


class NottyAuthError(NottyError):
    """Token rejected or expired."""


class NottyApi:
    def __init__(
        self,
        session: aiohttp.ClientSession,
        token: str = "",
        region: str = DEFAULT_REGION,
        user_id: str | int | None = None,
    ) -> None:
        self._session = session
        self.token = token
        self.region = region or DEFAULT_REGION
        self.user_id = user_id

    # ------------------------------------------------------------ transport
    def _anon_headers(self) -> dict[str, str]:
        """Headers for login/code requests: no Authorization at all."""
        return {
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "en",
            "Content-Type": "application/json",
            "User-Agent": APP_USER_AGENT,
            "User-Aagent": APP_USER_AGENT,
            "HZUID": "2",
            "XJiang-Language": "en",
            "xjiang_region_id": self.region,
        }

    def _headers(self) -> dict[str, str]:
        headers = self._anon_headers()
        headers["HZUID"] = str(self.user_id or "2")
        if self.token:
            raw = self.token.removeprefix("Bearer ").removeprefix("bearer ")
            headers["Authorization"] = raw
            headers["access_token"] = raw
        return headers

    async def _request(
        self, method: str, path: str, body: dict | None = None, authenticated: bool = True
    ) -> Any:
        url = path if path.startswith("http") else API_BASE + path
        headers = self._headers() if authenticated else self._anon_headers()
        try:
            async with self._session.request(
                method, url, headers=headers, json=body,
                timeout=aiohttp.ClientTimeout(total=25),
            ) as resp:
                text = await resp.text()
                if resp.status >= 500:
                    raise NottyError(f"server error {resp.status}")
                try:
                    payload = await resp.json(content_type=None)
                except ValueError:
                    raise NottyError(f"non-JSON response: {text[:120]}")
        except aiohttp.ClientError as exc:
            raise NottyError(str(exc)) from exc

        if isinstance(payload, dict):
            code = payload.get("code")
            if code == 403:
                raise NottyAuthError(payload.get("message", "not authorised"))
            if code not in (None, 0, 200) and "data" not in payload:
                raise NottyError(payload.get("message", f"code {code}"))
        return payload

    # ------------------------------------------------------------ auth
    @staticmethod
    async def request_email_code(
        session: aiohttp.ClientSession, email: str, region: str = DEFAULT_REGION
    ) -> Any:
        api = NottyApi(session, "", region=region)
        return await api._request(
            "POST",
            "/account/get_email_code",
            {"email": email, "code_type_id": CODE_TYPE_ID_LOGIN, "client_id": CLIENT_ID},
            authenticated=False,
        )

    @staticmethod
    async def login_with_code(
        session: aiohttp.ClientSession, email: str, code: str, region: str = DEFAULT_REGION
    ) -> dict:
        """Exchange an emailed code. Returns token, refresh token and user id."""
        api = NottyApi(session, "", region=region)
        payload = await api._request(
            "POST",
            "/account/login_by_email",
            {
                "email": email,
                "code": code,
                "device_id": LOGIN_DEVICE_ID,
                "version_number": APP_VERSION_NUMBER,
            },
            authenticated=False,
        )
        data = payload.get("data") if isinstance(payload, dict) else None
        if not isinstance(data, dict):
            raise NottyAuthError(str(payload.get("message", "invalid code")))
        token = _first_value(data, ("access_token", "accessToken", "token"))
        refresh = _first_value(data, ("refresh_token", "refreshToken"))
        user_id = _first_value(data, ("user_id", "userId", "uid"))
        if not token:
            raise NottyAuthError(str(payload.get("message", "no access token in response")))
        return {"access_token": token, "refresh_token": refresh, "user_id": user_id}

    async def verify(self) -> dict:
        payload = await self._request("GET", "/user/info")
        if not payload.get("data"):
            raise NottyAuthError("token rejected")
        return payload["data"]

    # ------------------------------------------------------------ data
    async def get_devices(self) -> list[dict]:
        payload = await self._request("GET", "/device/get_user_devices/1")
        return payload.get("data") or []

    async def get_device_state(self, kind: str, user_device_id: int) -> dict:
        payload = await self._request("GET", f"/device/{kind}/get_info/{user_device_id}")
        return payload.get("data") or {}

    async def get_litter_box(self, user_device_id: int) -> dict:
        return await self.get_device_state(LITTER, user_device_id)

    async def get_feeder(self, user_device_id: int) -> dict:
        return await self.get_device_state(FEEDER, user_device_id)

    async def get_water_dispenser(self, user_device_id: int) -> dict:
        return await self.get_device_state(WATER, user_device_id)

    async def get_pets(self) -> list[dict]:
        payload = await self._request("GET", "/pet/list")
        return payload.get("data") or []

    async def get_messages(self, page: int = 1, size: int = 10) -> list[dict]:
        payload = await self._request(
            "GET", f"/message/get_list?page_index={page}&page_size={size}"
        )
        data = payload.get("data")
        if isinstance(data, dict):
            return data.get("list") or []
        return data or []

    async def get_unread_count(self) -> int:
        payload = await self._request("GET", "/message/get_unread_count")
        data = payload.get("data")
        return int(data) if isinstance(data, (int, str)) else 0

    @staticmethod
    async def get_countries(session: aiohttp.ClientSession) -> list[dict]:
        api = NottyApi(session)
        payload = await api._request("GET", "/entity/get_countries", authenticated=False)
        data = payload.get("data") if isinstance(payload, dict) else None
        return data if isinstance(data, list) else []

    async def get_breeds(self) -> list[dict]:
        payload = await self._request("GET", "/pet/breeds")
        return payload.get("data") or []

    async def get_plans(self, kind: str, user_device_id: int) -> list[dict]:
        payload = await self._request("GET", f"/device/{kind}/plans/{user_device_id}")
        return payload.get("data") or []

    async def get_associated_users(self, user_device_id: int) -> dict:
        payload = await self._request("GET", f"/device/get_associated_users/{user_device_id}")
        data = payload.get("data")
        return data if isinstance(data, dict) else {}

    async def get_daily_event_counts(self, user_device_id: int) -> list[dict]:
        payload = await self._request(
            "GET", f"/device/get_daily_event_counts/{user_device_id}"
        )
        data = payload.get("data")
        return data if isinstance(data, list) else []

    async def check_firmware(self, user_device_id: int) -> dict:
        payload = await self._request("GET", f"/device/check_upgrade/{user_device_id}")
        return payload.get("data") or {}

    # ------------------------------------------------------------ actions
    async def device_action(self, kind: str, endpoint: str, user_device_id: int, **fields: Any) -> Any:
        return await self._request(
            "POST", f"/device/{kind}/{endpoint}",
            {"user_device_id": user_device_id, **fields},
        )

    # litter box
    async def one_key(self, udid: int, action: int | str) -> Any:
        """Run a physical action: clean=1, empty=2, level=3."""
        code = ONE_KEY_ACTIONS.get(action, action) if isinstance(action, str) else action
        return await self.device_action(LITTER, "one_key", udid, one_key=code)

    async def clean(self, udid: int) -> Any:
        return await self.one_key(udid, "clean")

    async def empty(self, udid: int) -> Any:
        return await self.one_key(udid, "empty")

    async def level_litter(self, udid: int) -> Any:
        return await self.one_key(udid, "level")

    async def set_mode(self, udid: int, mode: int) -> Any:
        return await self.device_action(LITTER, "set_mode", udid, mode=mode)

    async def set_auto_delay(self, udid: int, minutes: int) -> Any:
        # verified against the API: the field is `delay`, not `auto_delay`
        return await self.device_action(LITTER, "set_auto_delay", udid, delay=minutes)

    async def set_dnd(self, udid: int, enabled: bool, begin: str, end: str) -> Any:
        return await self.device_action(
            LITTER, "set_dnd", udid,
            switch_dnd=int(enabled), dnd_begin_time=begin, dnd_end_time=end,
        )

    async def set_key_lock(self, udid: int, enabled: bool) -> Any:
        # verified: the field is `switch`
        return await self.device_action(LITTER, "set_key", udid, switch=int(enabled))

    @staticmethod
    def _check_cycle(days: int, bounds: tuple[int, int]) -> int:
        low, high = bounds
        if not isinstance(days, int) or not low <= days <= high:
            raise NottyError(f"cycle_time must be {low}-{high} days")
        return days

    async def set_litter_reminder(self, udid: int, enabled: bool, days: int = 20) -> Any:
        """Enable (action 1) or disable (action 2) the litter reminder."""
        cycle = self._check_cycle(int(days), LITTER_CYCLE_RANGE)
        return await self.device_action(
            LITTER, "set_litter_remind", udid,
            action=REMINDER_ENABLE if enabled else REMINDER_DISABLE, cycle_time=cycle,
        )

    async def set_bag_reminder(self, udid: int, enabled: bool, days: int = 7) -> Any:
        cycle = self._check_cycle(int(days), BAG_CYCLE_RANGE)
        return await self.device_action(
            LITTER, "set_garbage_bag_remind", udid,
            action=REMINDER_ENABLE if enabled else REMINDER_DISABLE, cycle_time=cycle,
        )

    async def set_litter_cycle(self, udid: int, days: int) -> Any:
        """Change the litter lifespan (action 3 = update)."""
        cycle = self._check_cycle(int(days), LITTER_CYCLE_RANGE)
        return await self.device_action(
            LITTER, "set_litter_remind", udid, action=REMINDER_UPDATE, cycle_time=cycle,
        )

    async def set_bag_cycle(self, udid: int, days: int) -> Any:
        cycle = self._check_cycle(int(days), BAG_CYCLE_RANGE)
        return await self.device_action(
            LITTER, "set_garbage_bag_remind", udid, action=REMINDER_UPDATE, cycle_time=cycle,
        )

    async def reset_litter_reminder(self, udid: int, days: int = 20) -> Any:
        return await self.set_litter_cycle(udid, days)

    async def reset_bag_reminder(self, udid: int, days: int = 7) -> Any:
        return await self.set_bag_cycle(udid, days)

    async def reset_weight(self, udid: int) -> Any:
        return await self.device_action(LITTER, "reset_device_weight", udid)

    async def horizontal_calibration(self, udid: int) -> Any:
        return await self.device_action(LITTER, "horizontal_calibration", udid)

    # feeder
    async def feed(self, udid: int, portions: int) -> Any:
        return await self.device_action(FEEDER, "one_key", udid, qty=portions)

    async def feeder_set_lock(self, udid: int, enabled: bool) -> Any:
        return await self.device_action(FEEDER, "set_lock", udid, lock=int(enabled))

    async def feeder_set_led(self, udid: int, enabled: bool, begin: str, end: str) -> Any:
        return await self.device_action(
            FEEDER, "set_led", udid,
            switch=int(enabled), dnd_begin_time=begin, dnd_end_time=end,
        )

    async def feeder_set_desiccant(self, udid: int, enabled: bool, days: int = 30) -> Any:
        return await self.device_action(
            FEEDER, "set_desiccant", udid,
            open_filter_remind=enabled, remaining_days=days,
        )

    # water dispenser
    async def set_water_mode(self, udid: int, mode: int) -> Any:
        return await self.device_action(WATER, "change_mode", udid, mode=mode)

    async def sterilize(self, udid: int) -> Any:
        return await self.device_action(WATER, "sterilize", udid)

    async def set_uvc(self, udid: int, enabled: bool) -> Any:
        return await self.device_action(WATER, "uvc", udid, uvc_switch=int(enabled))

    async def set_filter_remind(self, udid: int, enabled: bool, days: int = 30) -> Any:
        return await self.device_action(
            WATER, "set_filter", udid,
            open_filter_remind=enabled, remaining_days=days,
        )

    async def water_set_led(self, udid: int, enabled: bool, begin: str, end: str) -> Any:
        return await self.device_action(
            WATER, "set_led", udid,
            switch=int(enabled), dnd_begin_time=begin, dnd_end_time=end,
        )

    # plans (feeder + litter box)
    async def add_plan(self, kind: str, udid: int, time: str, quantity: int) -> Any:
        return await self.device_action(kind, "add_plan", udid, time=time, quantity=quantity)

    async def edit_plan(self, kind: str, udid: int, plan_id: int, time: str, quantity: int) -> Any:
        return await self.device_action(
            kind, "edit_plan", udid, plan_id=plan_id, time=time, quantity=quantity
        )

    async def delete_plan(self, kind: str, udid: int, plan_id: int) -> Any:
        return await self.device_action(kind, "delete_plan", udid, plan_id=plan_id)

    async def open_plan(self, kind: str, udid: int, plan_id: int, enabled: bool) -> Any:
        # verified: the field is `open`
        return await self.device_action(
            kind, "open_plan", udid, plan_id=plan_id, open=int(enabled)
        )

    # device admin
    async def set_alias(self, udid: int, alias: str) -> Any:
        return await self._request("POST", "/device/set_alias", {"user_device_id": udid, "alias": alias})

    async def change_time_zone(self, udid: int, time_zone: str) -> Any:
        return await self._request(
            "POST", "/device/change_time_zone",
            {"user_device_id": udid, "time_zone_iana": time_zone},
        )

    async def confirm_upgrade(self, udid: int) -> Any:
        return await self._request("POST", "/device/confirm_upgrade", {"user_device_id": udid})

    # pets
    async def save_pet(self, payload: dict) -> Any:
        return await self._request("POST", "/pet/save", payload)

    async def delete_pet(self, pet_id: int) -> Any:
        return await self._request("POST", "/pet/delete", {"pet_id": pet_id})

    async def associate_pet(self, user_device_id: int, pet_id: int) -> Any:
        return await self._request(
            "POST", "/device/associate_pet",
            {"user_device_id": user_device_id, "pet_id": pet_id},
        )

    async def set_default_pet(self, pet_id: int) -> Any:
        return await self._request("POST", "/pet/set_default", {"pet_id": pet_id})

    async def get_pet_memos(self, pet_id: int) -> list[dict]:
        try:
            payload = await self._request(
                "GET", f"/pet/memos/{pet_id}?page_index=1&page_size=20"
            )
        except NottyError:
            return []
        data = payload.get("data")
        if isinstance(data, dict):
            return data.get("list") or []
        return data if isinstance(data, list) else []

    async def pet_stats(self, pet_id: int) -> dict:
        payload = await self._request("POST", "/pet/pet_wc_data_statistics", {"pet_id": pet_id})
        return payload.get("data") or {}

    # messages
    async def mark_message_read(self, message_id: int) -> Any:
        return await self._request("POST", f"/message/read/{message_id}")

    async def clear_messages(self) -> Any:
        return await self._request("POST", "/message/clear_all")

    async def delete_message(self, message_id: int) -> Any:
        return await self._request("POST", f"/message/delete/{message_id}")


def _first_value(payload: Any, keys: tuple[str, ...]) -> str | None:
    if not isinstance(payload, dict):
        return None
    for key in keys:
        value = payload.get(key)
        if isinstance(value, str) and value:
            return value
        if isinstance(value, (int, float)):
            return str(value)
    return None


async def test_connection(session: aiohttp.ClientSession, token: str) -> dict:
    return await NottyApi(session, token).verify()

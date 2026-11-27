"""Services: pets, devices, plans, messages."""
from __future__ import annotations

import logging

import voluptuous as vol

from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import config_validation as cv

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

SERVICE_ADD_PET = "add_pet"
SERVICE_UPDATE_PET = "update_pet"
SERVICE_DELETE_PET = "delete_pet"
SERVICE_SET_DEFAULT_PET = "set_default_pet"
SERVICE_ASSOCIATE_PET = "associate_pet"
SERVICE_SET_MODE = "set_mode"
SERVICE_ONE_KEY = "one_key"
SERVICE_RESET_WEIGHT = "reset_weight"
SERVICE_FEED = "feed"
SERVICE_SET_WATER_MODE = "set_water_mode"
SERVICE_STERILIZE = "sterilize"
SERVICE_SET_UVC = "set_uvc"
SERVICE_SET_LOCK = "set_lock"
SERVICE_ADD_PLAN = "add_plan"
SERVICE_DELETE_PLAN = "delete_plan"
SERVICE_SET_ALIAS = "set_alias"
SERVICE_CHECK_FIRMWARE = "check_firmware"
SERVICE_CLEAR_MESSAGES = "clear_messages"

SEX_MAP = {"male": 1, "female": 2}

PET_FIELDS = {
    vol.Optional("name"): cv.string,
    vol.Optional("sex"): vol.Any(cv.string, vol.Coerce(int)),
    vol.Optional("birthday"): cv.string,
    vol.Optional("weight"): vol.Coerce(float),
    vol.Optional("image_path"): cv.string,
    vol.Optional("is_default"): cv.boolean,
}


def _normalise_pet(data: dict, breeds: dict[str, int]) -> dict:
    """Translate friendly values (male, breed name) into API values."""
    out = dict(data)
    sex = out.get("sex")
    if isinstance(sex, str):
        out["sex"] = SEX_MAP.get(sex.lower(), 1)
    breed = out.pop("breed", None)
    if breed and "breed_id" not in out:
        breed_id = breeds.get(breed)
        if breed_id is None:
            raise ValueError(f"unknown breed: {breed}")
        out["breed_id"] = breed_id
    return out


def _first_api(hass: HomeAssistant):
    entries = hass.data.get(DOMAIN) or {}
    if not entries:
        raise ValueError("Notty integration is not set up")
    return next(iter(entries.values()))["api"]


async def _refresh_all(hass: HomeAssistant) -> None:
    for entry in (hass.data.get(DOMAIN) or {}).values():
        await entry["coordinator"].async_request_refresh()


async def async_register_services(hass: HomeAssistant) -> None:
    if hass.services.has_service(DOMAIN, SERVICE_ADD_PET):
        return

    # Breed dropdown: names -> ids, fetched once at setup.
    breeds: dict[str, int] = {}
    try:
        for item in await _first_api(hass).get_breeds():
            name = item.get("breed_name") or item.get("name")
            ident = item.get("breed_id") or item.get("id")
            if name and ident is not None:
                breeds[name] = int(ident)
    except Exception:  # noqa: BLE001 - token may be expired at setup
        _LOGGER.debug("could not load breed list; breed_id must be numeric")

    breed_selector = (
        {vol.Optional("breed"): vol.In(sorted(breeds))} if breeds
        else {vol.Optional("breed_id"): vol.Coerce(int)}
    )

    async def add_pet(call: ServiceCall) -> None:
        await _first_api(hass).save_pet(_normalise_pet(dict(call.data), breeds))
        await _refresh_all(hass)

    async def update_pet(call: ServiceCall) -> None:
        await _first_api(hass).save_pet(_normalise_pet(dict(call.data), breeds))
        await _refresh_all(hass)

    async def delete_pet(call: ServiceCall) -> None:
        await _first_api(hass).delete_pet(int(call.data["pet_id"]))
        await _refresh_all(hass)

    async def set_default_pet(call: ServiceCall) -> None:
        await _first_api(hass).set_default_pet(int(call.data["pet_id"]))
        await _refresh_all(hass)

    async def associate_pet(call: ServiceCall) -> None:
        pet_id = call.data.get("pet_id")
        if pet_id is None:
            wanted = str(call.data.get("pet_name", "")).strip().lower()
            for entry in (hass.data.get(DOMAIN) or {}).values():
                for pet in entry["coordinator"].data.get("pets", []):
                    if str(pet.get("name", "")).lower() == wanted:
                        pet_id = pet.get("pet_id")
                        break
        if pet_id is None:
            raise ValueError("provide pet_id or pet_name")
        await _first_api(hass).associate_pet(int(call.data["user_device_id"]), int(pet_id))
        await _refresh_all(hass)

    async def set_mode(call: ServiceCall) -> None:
        await _first_api(hass).set_mode(
            int(call.data["user_device_id"]), int(call.data["mode"])
        )
        await _refresh_all(hass)

    async def one_key(call: ServiceCall) -> None:
        _LOGGER.warning("one_key triggers the sterilize (UV) cycle, not cleaning")
        await _first_api(hass).one_key(
            int(call.data["user_device_id"]), int(call.data["action"])
        )
        await _refresh_all(hass)

    async def reset_weight(call: ServiceCall) -> None:
        await _first_api(hass).reset_weight(int(call.data["user_device_id"]))
        await _refresh_all(hass)

    async def feed(call: ServiceCall) -> None:
        await _first_api(hass).feed(
            int(call.data["user_device_id"]), int(call.data["portions"])
        )
        await _refresh_all(hass)

    async def set_water_mode(call: ServiceCall) -> None:
        await _first_api(hass).set_water_mode(
            int(call.data["user_device_id"]), int(call.data["mode"])
        )
        await _refresh_all(hass)

    async def sterilize(call: ServiceCall) -> None:
        await _first_api(hass).sterilize(int(call.data["user_device_id"]))
        await _refresh_all(hass)

    async def set_uvc(call: ServiceCall) -> None:
        await _first_api(hass).set_uvc(
            int(call.data["user_device_id"]), bool(call.data["enabled"])
        )
        await _refresh_all(hass)

    async def set_lock(call: ServiceCall) -> None:
        await _first_api(hass).feeder_set_lock(
            int(call.data["user_device_id"]), bool(call.data["enabled"])
        )
        await _refresh_all(hass)

    async def add_plan(call: ServiceCall) -> None:
        await _first_api(hass).add_plan(
            str(call.data["kind"]), int(call.data["user_device_id"]),
            str(call.data["time"]), int(call.data["quantity"]),
        )
        await _refresh_all(hass)

    async def delete_plan(call: ServiceCall) -> None:
        await _first_api(hass).delete_plan(
            str(call.data["kind"]), int(call.data["user_device_id"]),
            int(call.data["plan_id"]),
        )
        await _refresh_all(hass)

    async def set_alias(call: ServiceCall) -> None:
        await _first_api(hass).set_alias(
            int(call.data["user_device_id"]), str(call.data["alias"])
        )
        await _refresh_all(hass)

    async def check_firmware(call: ServiceCall) -> None:
        info = await _first_api(hass).check_firmware(int(call.data["user_device_id"]))
        _LOGGER.info("firmware info: %s", info)

    async def clear_messages(call: ServiceCall) -> None:
        await _first_api(hass).clear_messages()
        await _refresh_all(hass)

    hass.services.async_register(
        DOMAIN, SERVICE_ADD_PET, add_pet,
        schema=vol.Schema({
            vol.Required("name"): cv.string,
            vol.Optional("sex", default="male"): vol.Any(vol.In(["male", "female"]), vol.Coerce(int)),
            **breed_selector,
            **{k: v for k, v in PET_FIELDS.items() if k not in ("sex",)},
        }),
    )
    hass.services.async_register(
        DOMAIN, SERVICE_UPDATE_PET, update_pet,
        schema=vol.Schema({vol.Required("pet_id"): vol.Coerce(int), **PET_FIELDS}),
    )
    hass.services.async_register(
        DOMAIN, SERVICE_DELETE_PET, delete_pet,
        schema=vol.Schema({vol.Required("pet_id"): vol.Coerce(int)}),
    )
    hass.services.async_register(
        DOMAIN, SERVICE_SET_DEFAULT_PET, set_default_pet,
        schema=vol.Schema({vol.Required("pet_id"): vol.Coerce(int)}),
    )
    hass.services.async_register(
        DOMAIN, SERVICE_ASSOCIATE_PET, associate_pet,
        schema=vol.Schema({
            vol.Required("user_device_id"): vol.Coerce(int),
            vol.Optional("pet_id"): vol.Coerce(int),
            vol.Optional("pet_name"): cv.string,
        }),
    )
    hass.services.async_register(
        DOMAIN, SERVICE_SET_MODE, set_mode,
        schema=vol.Schema({
            vol.Required("user_device_id"): vol.Coerce(int),
            vol.Required("mode"): vol.Coerce(int),
        }),
    )
    hass.services.async_register(
        DOMAIN, SERVICE_ONE_KEY, one_key,
        schema=vol.Schema({
            vol.Required("user_device_id"): vol.Coerce(int),
            vol.Required("action"): vol.Coerce(int),
        }),
    )
    hass.services.async_register(
        DOMAIN, SERVICE_RESET_WEIGHT, reset_weight,
        schema=vol.Schema({vol.Required("user_device_id"): vol.Coerce(int)}),
    )
    hass.services.async_register(
        DOMAIN, SERVICE_FEED, feed,
        schema=vol.Schema({
            vol.Required("user_device_id"): vol.Coerce(int),
            vol.Required("portions"): vol.Coerce(int),
        }),
    )
    hass.services.async_register(
        DOMAIN, SERVICE_SET_WATER_MODE, set_water_mode,
        schema=vol.Schema({
            vol.Required("user_device_id"): vol.Coerce(int),
            vol.Required("mode"): vol.Coerce(int),
        }),
    )
    hass.services.async_register(
        DOMAIN, SERVICE_STERILIZE, sterilize,
        schema=vol.Schema({vol.Required("user_device_id"): vol.Coerce(int)}),
    )
    hass.services.async_register(
        DOMAIN, SERVICE_SET_UVC, set_uvc,
        schema=vol.Schema({
            vol.Required("user_device_id"): vol.Coerce(int),
            vol.Required("enabled"): cv.boolean,
        }),
    )
    hass.services.async_register(
        DOMAIN, SERVICE_SET_LOCK, set_lock,
        schema=vol.Schema({
            vol.Required("user_device_id"): vol.Coerce(int),
            vol.Required("enabled"): cv.boolean,
        }),
    )
    hass.services.async_register(
        DOMAIN, SERVICE_ADD_PLAN, add_plan,
        schema=vol.Schema({
            vol.Required("kind"): vol.In(["feeder", "litter_box"]),
            vol.Required("user_device_id"): vol.Coerce(int),
            vol.Required("time"): cv.string,
            vol.Required("quantity"): vol.Coerce(int),
        }),
    )
    hass.services.async_register(
        DOMAIN, SERVICE_DELETE_PLAN, delete_plan,
        schema=vol.Schema({
            vol.Required("kind"): vol.In(["feeder", "litter_box"]),
            vol.Required("user_device_id"): vol.Coerce(int),
            vol.Required("plan_id"): vol.Coerce(int),
        }),
    )
    hass.services.async_register(
        DOMAIN, SERVICE_SET_ALIAS, set_alias,
        schema=vol.Schema({
            vol.Required("user_device_id"): vol.Coerce(int),
            vol.Required("alias"): cv.string,
        }),
    )
    hass.services.async_register(
        DOMAIN, SERVICE_CHECK_FIRMWARE, check_firmware,
        schema=vol.Schema({vol.Required("user_device_id"): vol.Coerce(int)}),
    )
    hass.services.async_register(DOMAIN, SERVICE_CLEAR_MESSAGES, clear_messages)

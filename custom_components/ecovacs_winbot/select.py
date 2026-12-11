"""Selects for Ecovacs Winbot: starting direction, voice language (experimental)."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity, SelectEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN
from .coordinator import WinbotConfigEntry, WinbotCoordinator
from .winbot import WinbotError
from .entity import WinbotEntity

PARALLEL_UPDATES = 1

async def async_setup_entry(
    hass: HomeAssistant,
    entry: WinbotConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the selects."""
    coordinator = entry.runtime_data
    async_add_entities(
        [WinbotDirectionSelect(coordinator), WinbotVoiceLanguageSelect(coordinator)]
    )


# Directions the app sends with start (docs/protocol.md: normal, left, right).
DIRECTIONS = ["normal", "left", "right"]

# Languages a Mini 2 reported in getVoice.support; the robot's own list is used when known.
LANGUAGES = ["fr", "en", "de", "it", "es", "pl", "ru", "tr", "he", "zh", "hk", "ko", "ja"]


class WinbotDirectionSelect(WinbotEntity, SelectEntity):
    """Starting direction sent with the next start (kept by HA, the robot doesn't store it)."""

    def __init__(self, coordinator: WinbotCoordinator) -> None:
        """Initialize."""
        super().__init__(
            coordinator,
            SelectEntityDescription(
                key="start_direction", translation_key="start_direction", entity_category=EntityCategory.CONFIG
            ),
        )
        self._attr_options = DIRECTIONS

    @property
    def available(self) -> bool:
        """Always settable: it only changes what the next start sends."""
        return True

    @property
    def current_option(self) -> str | None:
        """Return the direction."""
        return getattr(self.coordinator, "start_direction", "normal")

    async def async_select_option(self, option: str) -> None:
        """Store the direction for the next start."""
        self.coordinator.start_direction = option
        self.coordinator.async_update_listeners()


class WinbotVoiceLanguageSelect(WinbotEntity, SelectEntity):
    """Voice language (experimental: the app's command for it hasn't been captured)."""

    def __init__(self, coordinator: WinbotCoordinator) -> None:
        """Initialize."""
        super().__init__(
            coordinator,
            SelectEntityDescription(
                key="voice_language", translation_key="voice_language", entity_category=EntityCategory.CONFIG
            ),
        )

    @property
    def available(self) -> bool:
        """Needs the robot on and HA allowed to connect."""
        return super().available and not self.coordinator.paused

    @property
    def options(self) -> list[str]:
        """Languages the robot says it supports."""
        supported = self.coordinator.data.voice_languages
        return [lang for lang in LANGUAGES if not supported or lang in supported]

    @property
    def current_option(self) -> str | None:
        """Return the language in use."""
        return self.coordinator.data.voice_language

    async def async_select_option(self, option: str) -> None:
        """Ask the robot to switch language, and check that it did."""
        try:
            await self.coordinator.async_run_command("set_voice_language", option)
        except WinbotError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="command_failed",
                translation_placeholders={"error": str(err)},
            ) from err
        if self.coordinator.data.voice_language != option:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="language_not_changed",
                translation_placeholders={"language": str(self.coordinator.data.voice_language)},
            )

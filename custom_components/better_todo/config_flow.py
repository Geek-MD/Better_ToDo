"""Config flow for Better To-do integration."""
from __future__ import annotations

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.util import slugify

from .const import (
    CONF_COMPLETED_CLEANUP_ENABLED,
    CONF_COMPLETED_RETENTION_MONTHS,
    CONF_STORAGE_KEY,
    CONF_TODO_LIST_NAME,
    DEFAULT_COMPLETED_RETENTION_MONTHS,
    DOMAIN,
)
from .external_lists import (
    ALEXA_DEVICES,
    ALEXA_DIRECT,
    ALEXA_REQUIREMENTS,
    CONF_ALEXA_EMAIL,
    CONF_ALEXA_SESSION,
)


from .native_sidebar import (
    CONF_SHOW_NATIVE_TODO,
    async_native_todo_visible,
    async_set_native_todo_visible,
)


class BetterTodoConfigFlow(ConfigFlow, domain=DOMAIN):  # type: ignore[call-arg]
    """Handle the config flow for Better To-do."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> BetterTodoOptionsFlow:
        """Open the options for an existing list."""
        return BetterTodoOptionsFlow()

    async def async_step_user(self, user_input: dict | None = None) -> ConfigFlowResult:
        """Choose between a local list and a lists-only Alexa connection."""
        if self.hass.config_entries.async_entries(ALEXA_DEVICES) or any(
            entry.unique_id == ALEXA_DIRECT for entry in self._async_current_entries()
        ):
            return await self.async_step_task_list()
        return self.async_show_menu(step_id="user", menu_options=["task_list", "alexa"])

    async def async_step_task_list(self, user_input: dict | None = None) -> ConfigFlowResult:
        """Create a local Better To-do list."""
        if user_input is not None:
            name = user_input[CONF_TODO_LIST_NAME]
            key = slugify(name)
            self._async_abort_entries_match({CONF_STORAGE_KEY: key})
            await self._async_save_sidebar_choice(user_input)
            return self.async_create_entry(
                title=name,
                data={CONF_TODO_LIST_NAME: name, CONF_STORAGE_KEY: key},
            )

        return self.async_show_form(step_id="task_list", data_schema=vol.Schema({
            vol.Required(CONF_TODO_LIST_NAME): str,
            self._sidebar_field(): bool,
        }))

    def _sidebar_field(self) -> vol.Optional:
        return vol.Optional(CONF_SHOW_NATIVE_TODO, default=async_native_todo_visible(self.hass))

    async def _async_save_sidebar_choice(self, user_input: dict) -> None:
        if CONF_SHOW_NATIVE_TODO in user_input:
            visible = user_input[CONF_SHOW_NATIVE_TODO]
            if visible != async_native_todo_visible(self.hass):
                await async_set_native_todo_visible(self.hass, visible)

    async def async_step_reconfigure(self, user_input: dict | None = None) -> ConfigFlowResult:
        """Edit the Home Assistant sidebar preference from an existing entry."""
        if user_input is not None:
            await self._async_save_sidebar_choice(user_input)
            return self.async_abort(reason="reconfigure_successful")
        return self.async_show_form(step_id="reconfigure", data_schema=vol.Schema({
            self._sidebar_field(): bool,
        }))

    async def async_step_reauth(self, entry_data: dict) -> ConfigFlowResult:
        """Restart Amazon sign-in after the saved session expires."""
        return await self.async_step_alexa()

    async def async_step_alexa(self, user_input: dict | None = None) -> ConfigFlowResult:
        """Sign into Amazon and retain only the resulting session."""
        from homeassistant.helpers.selector import TextSelector, TextSelectorConfig, TextSelectorType

        if self.hass.config_entries.async_entries(ALEXA_DEVICES):
            return self.async_abort(reason="alexa_devices_configured")

        reauth = self.context.get("source") == "reauth"
        entry = self._get_reauth_entry() if reauth else None
        if not reauth:
            if any(existing.unique_id == ALEXA_DIRECT for existing in self._async_current_entries()):
                return self.async_abort(reason="already_configured")
            await self.async_set_unique_id(ALEXA_DIRECT)
            self._abort_if_unique_id_configured()

        errors: dict[str, str] = {}
        if user_input is not None:
            from homeassistant.helpers.importlib import async_import_module
            from homeassistant.requirements import RequirementsNotFound, async_process_requirements

            try:
                await async_process_requirements(self.hass, DOMAIN, ALEXA_REQUIREMENTS)
            except RequirementsNotFound:
                return self.async_abort(reason="alexa_dependency")

            alexa = await async_import_module(self.hass, f"{__package__}.alexa")
            email = entry.data[CONF_ALEXA_EMAIL] if entry else user_input[CONF_ALEXA_EMAIL].strip()
            client = alexa.AlexaListsClient(self.hass, email, password=user_input["password"])
            try:
                session = await client.login.login_mode_interactive(user_input["otp"].strip())
                await client.lists.update_lists()
                customer_id = session["customer_info"]["user_id"]
            except alexa.CannotAuthenticate:
                errors["base"] = "alexa_invalid_auth"
            except alexa.AMAZON_ERRORS:
                errors["base"] = "alexa_cannot_connect"
            else:
                if not any(item.list_type in alexa.BUILT_IN_TYPES for item in client.lists.lists):
                    return self.async_abort(reason="alexa_no_lists")
                if self.hass.config_entries.async_entries(ALEXA_DEVICES):
                    return self.async_abort(reason="alexa_devices_configured")
                data = {CONF_ALEXA_EMAIL: email, CONF_ALEXA_SESSION: session}
                if entry:
                    if customer_id != entry.data[CONF_ALEXA_SESSION]["customer_info"]["user_id"]:
                        return self.async_abort(reason="alexa_wrong_account")
                    return self.async_update_reload_and_abort(entry, data_updates=data)
                return self.async_create_entry(title="Amazon Alexa", data=data)
            finally:
                client.session.detach()

        fields = {
            vol.Required("password"): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD)),
            vol.Required("otp"): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD)),
        }
        if not reauth:
            fields = {
                vol.Required(CONF_ALEXA_EMAIL): TextSelector(TextSelectorConfig(type=TextSelectorType.EMAIL)),
                **fields,
            }
        return self.async_show_form(step_id="alexa", data_schema=vol.Schema(fields), errors=errors)


class BetterTodoOptionsFlow(OptionsFlow):
    """Configure completed-task retention."""

    async def async_step_init(self, user_input: dict | None = None) -> ConfigFlowResult:
        """Enable or disable automatic cleanup."""
        if getattr(self.config_entry, "unique_id", None) == ALEXA_DIRECT:
            return self.async_abort(reason="alexa_list_settings")

        if user_input is not None:
            if not user_input[CONF_COMPLETED_CLEANUP_ENABLED]:
                return self.async_create_entry(title="", data={
                    **self.config_entry.options,
                    CONF_COMPLETED_CLEANUP_ENABLED: False,
                })
            return self.async_show_menu(
                step_id="retention",
                menu_options=["default_retention", "custom_retention"],
            )

        enabled = self.config_entry.options.get(CONF_COMPLETED_CLEANUP_ENABLED, True)
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema({
                vol.Required(CONF_COMPLETED_CLEANUP_ENABLED, default=enabled): bool,
            }),
        )

    async def async_step_default_retention(self, user_input: dict | None = None) -> ConfigFlowResult:
        """Enable cleanup with the default retention period."""
        return self._save_retention(DEFAULT_COMPLETED_RETENTION_MONTHS)

    async def async_step_custom_retention(self, user_input: dict | None = None) -> ConfigFlowResult:
        """Enable cleanup with the chosen number of calendar months."""
        if user_input is not None:
            return self._save_retention(user_input[CONF_COMPLETED_RETENTION_MONTHS])

        retention = self.config_entry.options.get(
            CONF_COMPLETED_RETENTION_MONTHS, DEFAULT_COMPLETED_RETENTION_MONTHS
        )
        return self.async_show_form(
            step_id="custom_retention",
            data_schema=vol.Schema({
                vol.Required(CONF_COMPLETED_RETENTION_MONTHS, default=retention): vol.All(
                    int, vol.Range(min=1)
                ),
            }),
        )

    def _save_retention(self, months: int) -> ConfigFlowResult:
        """Save the enabled state and retention together."""
        return self.async_create_entry(title="", data={
            **self.config_entry.options,
            CONF_COMPLETED_CLEANUP_ENABLED: True,
            CONF_COMPLETED_RETENTION_MONTHS: months,
        })

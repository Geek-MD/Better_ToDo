# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.7.10] - 2027-01-01

### Added

- Automatically normalize new products received from any compatible external shopping list using a clear match in purchase history. Exact normalized names take priority; unique partial names and close spelling variations can match too. Ambiguous or weak matches are not applied.
- Fill missing quantities and units from the matched product's habitual amount, requiring two recorded purchases with that amount. For example, imported `queso` can display as `Queso (500) g`. Preserve explicit external amounts, manual categories, notes, and the external UID; imports and retries do not create duplicates.
- Keep existing accept/dismiss amount suggestions for explicit amounts that differ from the history. Automatically enriched imports need no suggestion acceptance.
- Normalize Spanish and English spoken amounts on import, including `dos leches`, `quinientos gramos de queso`, `medio kilo`, `two milks`, `five hundred grams of cheese`, and `one and a half kilos`. Support decimal phrases, fractions, hyphenated English numbers, US/UK unit spellings, and English dozens. Preserve the stated amount when matching the product name against history, and retain optional amount suggestions when it differs from the habitual amount. Protect exact historical product names and expressions such as `Uno al día` and `One A Day` from being interpreted as counts.
- Recognize and select imperial/customary weight, volume, and length units: `oz`, `lb`, `st`, `fl oz`, `pt`, `qt`, `gal`, `in`, `ft`, and `yd`. Keep fluid ounces separate from weight ounces and preserve explicit `US` versus `imp` volume qualifiers without conversion. Support numeric fractions and mixed quantities such as `milk 1 1/2 gal` in quick entry.

## [1.7.9] - 2026-12-30

### Added

- Choose a custom completed-item retention in weeks from List settings. Custom periods start with weeks, while the default remains one calendar month. Existing month-based settings remain supported without conversion.
- Apply weekly retention to both tasks and shopping items, preserving the shared cleanup configuration. Daily cleanup removes expired items and refreshes the list totals used by progress.

## [1.7.8] - 2026-12-30

### Changed

- Start replenishment suggestions after two completed purchases on distinct dates instead of three.
- Adjust the estimated interval with each new purchase using exponential smoothing: the latest interval and the previous estimate each contribute 50%. All distinct purchase dates in the retained one-year history contribute, with recent intervals carrying more weight.
- Preserve calendar-month and month-end predictions, pending-product suppression, and dismissal behavior.

## [1.7.7] - 2026-12-30

### Added

- Offer habitual quantity/unit edits for new products received from any compatible shopping-list import or two-way sync provider. Two completed purchases with the same quantity/unit in the retained one-year history are sufficient. Prefer the most frequent amount and resolve ties using the most recently purchased amount.
- Show the current and proposed amounts under **Usual purchase amounts**, with accept and dismiss actions. Accepting updates the existing product without duplicating it; dismissing keeps its amount. Both choices survive restart and import retries.
- Preserve the product name, notes, category, and external link. Hide stale proposals when the imported amount/name changes or the product is completed or removed. Existing replenishment suggestions remain separate.

## [1.7.6] - 2026-12-24

### Added

- Assign shopping categories with quick tags such as `@conservas` or `@frutas-y-verduras`. Autocomplete inserts lowercase, accent-free names with hyphens, resolving them to the original category internally. Translated names, category IDs, renamed labels, and custom categories are supported; unknown or ambiguous categories report an error.
- Autocomplete category tags in shopping quick entry and the creation form. Suggestions filter without case or accent differences and support click, arrow keys, Enter, and Escape.
- Explain category tags and autocomplete in shopping contextual help in all five panel languages.

## [1.7.5] - 2026-12-16

### Added

- Parse natural shopping amounts such as `aceitunas 250 g`, storing `250` and `g` separately while keeping the clean product name.
- Understand natural one-time deadlines such as `mañana`, `hoy a las 21:00`, weekdays, explicit dates, and relative phrases such as `en 2 días`.
- Understand natural weekly schedules such as `todos los lunes a las 12:00` and `lunes miércoles y viernes`, plus ordinal monthly schedules such as `el primer viernes de cada mes`.

### Changed

- Start newly created task and shopping-item names with an uppercase letter.

## [1.7.4] - 2026-12-16

### Changed

- Sort tasks by priority and then alphabetically within each section.
- Use `+` for assignment, `*` for due dates, and `**` for recurrence. Assignment accepts a username, display name, or unambiguous partial name.

### Added

- Use `@` for a task's context or location and `//` for notes on tasks and shopping items.
- Add tasks and shopping items with quick tags by pressing Enter in the field below list progress. The button beside the field opens the full creation form.
- Open examples for quick tags from the **?** icon in the quick-entry field and creation forms.

## [1.7.3] - 2026-12-15

### Added

- Keep recently completed Better ToDo tasks and shopping items visible for 10 minutes by default when **Hide completed** is active. Configure the delay or turn it off in Better ToDo **Settings**.

### Changed

- Store panel appearance, external list visibility, and completed-item preferences in Home Assistant for each user. Existing browser preferences fill in missing settings on first use.

### Fixed

- Unchecking the latest completed occurrence restores its original due date when the recurring task is still scheduled for the next occurrence.

## [1.7.2] - 2026-12-12

### Changed

- Scroll the list area independently on wider screens so list navigation and Settings stay in view.
- Pack shopping categories into a masonry layout of up to four columns. The compact layout keeps one column and scrolls as a page.

## [1.7.1] - 2026-12-10

### Changed

- Show or hide Home Assistant’s native To-do panel from Better ToDo **Settings**.
- Configure completed-item cleanup and retention from each list’s **List settings**. Existing cleanup and retention preferences carry over.

## [1.7.0] - 2026-12-10

### Added

- Offer a choice between Alexa Devices and a direct Amazon connection when Alexa Devices is absent.
- Sync the built-in Alexa Shopping and To-do lists in both directions through the same per-list settings and deletion handling as Alexa Devices.

### Changed

- Manage optional external sync from **Settings → External lists**. Expand the sections for configured, detected, and available integrations to add or remove list links. Existing links are preserved.
- Choose in setup or reconfiguration whether the native Home Assistant To-do panel appears in the sidebar.

## [1.6.0] - 2026-12-09

### Added

- Show recurring purchase suggestions below Shopping List progress. Accept a suggestion to create a regular product in its category, or dismiss it for the current purchase cycle.
- Preserve purchase history across restarts and completed-item cleanup. Suggestions only appear in the Better ToDo Shopping List and sync externally only after acceptance.

## [1.5.6] - 2026-12-07

### Changed

- Keep general External lists settings focused on visibility and manage purchase imports from the Shopping List settings.
- Hide a bidirectional destination from the purchase-import choices while it is selected for two-way sync.
- Show the Better ToDo logo in the Home Assistant sidebar with the current theme’s icon colors.

## [1.5.5] - 2026-12-07

### Fixed

- Propagate explicit Better ToDo deletions to linked Alexa items and retry failed removals after a restart.
- Let the Alexa To-do List move from a legacy shopping import to task two-way sync when selected in List settings.

### Added

- Confirm deletions from task and shopping list rows and editors.

## [1.5.4] - 2026-12-07

### Added

- Enable two-way sync by default on new installations when there is a single compatible Alexa Shopping List.
- Add **Delete** to the task and product editors and a trash icon to each product row.

### Fixed

- Keep **Two-way sync** visible in list settings and show why a destination is unavailable.
- Narrow the quantity field when adding a product.

## [1.5.3] - 2026-12-07

### Fixed
- Keep retrying other Alexa exports when a migrated shopping or task item is still waiting for its remote ID.
- Retry an acknowledged Alexa creation once if the item is still absent after 15 minutes.
- Reduce the height of the new-product input in the Shopping List.

### Added
- Debug logging for sync modes, skipped items, outgoing Alexa calls, and confirmed links.

## [1.5.2] - 2026-12-06

### Fixed
- Export pending shopping and task items to Alexa with their final titles in a single create action. Recover stalled exports that previously needed a temporary title to be renamed.
- Confirm newly created Alexa IDs against the list snapshot taken before sending, including after a lost acknowledgement.

## [1.5.1] - 2026-12-06

### Fixed
- Retry unconfirmed exports to Alexa lists after allowing time for the original request to appear. Reuse the same temporary identifier and preserve the confirmed item if duplicate temporary records appear.
- Read both pending and completed external items to reconcile status changes.
- Label Alexa task lists as task sync destinations and direct users to task-list settings.

## [1.5.0] - 2026-12-06

### Added
- Parse quick tags when creating tasks and shopping products: `#` for quantity, `!` for priority, `@` for assignment, `%` for deadlines, and `%%` for recurrence.
- Combine human date and time tags, including daily recurrence at a fixed time, and show numeric priorities on task cards.
- Link shopping and task lists to multiple external Home Assistant lists for two-way sync using persistent list and item IDs.
- Configure two-way destinations per list. Changes to titles and completion sync in both directions, and task notes sync with providers that support descriptions.

### Changed
- Use five priority levels from 1 to 5. Existing priorities above 5 appear at level 5.
- Expose only free-text task notes through the standard to-do API. Shopping products expose explicit quantities in their titles and omit descriptions.

## [1.4.0] - 2026-12-02

### Changed
- Offer 13 Homebridge-inspired color palettes with light and dark variants in the Appearance dialog, alongside Default and High contrast.
- Map saved Ocean, Forest, and Sunset selections to Teal, Green, and Orange.
- Group external lists by detected Home Assistant integration and add a checkbox to configure synchronization for all eligible lists in each group.

## [1.3.0] - 2026-12-02

### Added
- Import pending items from selected Home Assistant to-do lists into the Better ToDo Shopping List and mark each linked source item as complete when it is checked off in Better ToDo.
- Save item links across restarts, retry failed completions, and import confirmed reopened source items as new purchases.
- Open Appearance and External lists from the panel's Settings button. Show or hide each external task or shopping list independently of sync.

## [1.2.0] - 2026-12-02

### Added
- Choose Default, Ocean, Forest, Sunset, or High contrast from the Better ToDo panel's Appearance dialog. Each theme follows Home Assistant's light or dark mode and applies across all lists.
- Preview themes live with color swatches and save the selection in the browser.

## [1.1.0] - 2026-11-30

### Added
- Move tasks between assignee columns and back to Unassigned by dragging.
- Show empty shopping categories and assignee columns as drop targets while dragging.
- Use the row handle to drag shopping products and tasks on touchscreens.

## [1.0.0] - 2026-11-30

### Added
- Rename predefined and custom Shopping List categories or add new ones from the category editor.
- Expand the Shopping List to 23 predefined categories and suggest editable units for new products.

## [0.10.3] - 2026-11-29

### Changed
- Arrange Shopping List categories in one to four equal columns based on the available panel width, filling rows from left to right.

## [0.10.2] - 2026-11-28

### Added
- Create custom Shopping List categories from the panel. They are saved when empty and can be used for learned product assignments.

### Changed
- Show the number in parentheses immediately after the product name, followed by the unit when set.
- Select or clear an optional unit next to the quantity when editing a product.
- Wrap shopping categories into columns sized to their content and available space.

## [0.10.0] - 2026-11-28

### Added
- Add products to the built-in Shopping List with a name and required quantity.
- Automatically group products into translated, predefined shopping categories; categories without products stay hidden.
- Edit a product's name, quantity, or category, and drag products between visible categories.
- Learn category corrections by product name and reuse them for future additions.

### Changed
- Reclassify shopping products when their names change unless the user has chosen a category, and migrate existing products into the predefined groups.
- Strip due dates and recurrence from Shopping List items while leaving regular task lists unchanged.

## [0.9.1] - 2026-11-26

### Added
- Let administrators rename Better ToDo lists and adjust automatic cleanup from the sidebar panel. Renaming preserves the entity ID and existing tasks.

## [0.9.0] - 2026-11-26

### Added
- Group open tasks in each unassigned or assignee column into Overdue, Due today, Due soon, Scheduled, and Pending. Empty sections are hidden.
- Refresh deadline groups as time passes, using the Home Assistant time-zone preference and an inclusive seven-calendar-day window.
- Remove expired completed tasks at startup and daily. Each integration entry can turn cleanup on or off and choose the default one-calendar-month retention period or a custom period. Tasks without a recorded completion date are retained.

### Changed
- Exclude tasks due more than seven calendar days away from list progress until they enter the same due-date window as the task board.

### Fixed
- Show completed recurring occurrences in their original list and assignee column while the active task advances to its next due date.

## [0.8.0] - 2026-11-25

### Added
- Redesigned the Better ToDo panel with responsive list navigation, per-user task cards, and a progress indicator for the selected list.
- Added bundled Font Awesome Free Solid icons for navigation, task actions, dates, recurrence, and progress.
- Added a session-level control to hide or show completed tasks without changing the progress count.

### Changed
- Completed tasks stay in their own assignee column or shopping category and appear crossed out below pending items.
- Subscribe to Home Assistant task updates so the board also refreshes when the entity's count stays the same.
- External integrations continue to use the native Home Assistant task card within the redesigned panel.

### Fixed
- Serve the sidebar JavaScript from a path fingerprinted by its contents so browsers and proxies request the updated panel after an upgrade.
- Use fresh panel and editor components alongside older tabs. Show the assignee field on Better ToDo task lists even when the entity state omits the empty assignment map.
- Save assignee-only edits without rewriting task dates, descriptions, or recurrence.

## [0.7.0] - 2026-11-25

### Added
- Assign tasks to Home Assistant users when creating or editing them. The selected list shows unassigned tasks first and a separate column for each assignee.
- Store assignments with each task so they survive restarts, edits, and recurrence. Clearing the assignment moves the task back to the unassigned column.

## [0.6.3] - 2026-11-25

### Changed
- **Native core To-do list card**: regular Better To-do lists now render Home Assistant's own built-in `todo-list` card instead of a visual approximation. This keeps the card pixel-for-pixel aligned with the installed frontend, including its quick-add input, section headers, item rows, descriptions, due-date formatting, menus, reorder mode, completed-item cleanup, keyboard behavior, accessibility, themes, and responsive layout.
- **Recurrence-aware editing preserved**: task-row clicks and the panel floating add button still open the Better To-do dialog, so recurrence presets and custom RRULEs remain available while all other card interactions retain native behavior.

### Fixed
- **First panel load**: during a cold load the custom panel now asks Home Assistant's panel resolver to import the official To-do frontend module. Previously it only waited for `ha-card`, which was not guaranteed to be registered until another route—most visibly the core To-do dashboard—had loaded the required card bundle.
- **Accidental route dependency**: opening the core To-do dashboard is no longer required before Better ToDo can register and render its web component.

## [0.6.2] - 2026-11-09

### Changed
- Added the calendar/to-do category and service integration type used by the Home Assistant 2026.11 Marketplace.
- Raised the minimum `ical` version to the release used by Home Assistant 2026.11.
- Bumped the sidebar panel asset URL so clients load the current frontend after upgrading.

## [0.6.1] - 2026-08-02

### Fixed
- **Custom recurrence dialog upgrade**: versioned the panel JavaScript URL so Home Assistant clients fetch the friendly recurrence dialogs from v0.6 instead of reusing a cached bundle that still displayed the raw RRULE field.

## [0.6.0] - 2026-08-02

### Added
- **Friendly custom recurrence builder**: replaced the raw RRULE text box with interval controls (number plus days, weeks, months, or years) and a monthly pattern builder (first, second, third, fourth, or last occurrence across one or more selected weekdays).
- **Recurrence ending controls**: recurring tasks can now continue indefinitely, stop on a selected date, or stop after a specified number of repetitions.

## [0.5.3] - 2026-08-02

### Fixed
- **Task deletion refresh**: task rows now disappear immediately after deletion, repeated delete clicks are ignored, and stale rows are reconciled before calling Home Assistant so an already-removed task no longer produces an `item_not_found` error.

## [0.5.2] - 2026-08-02

### Fixed
- **Recurrence service invocation**: updated the entity-service handler to accept Home Assistant's validated `item` and `rrule` keyword arguments, preventing task creation from reporting `unexpected keyword argument 'item'` after the task had already been added.

## [0.5.1] - 2026-07-30

### Changed
- **Panel list rendering**: cached the sorted `todo.*` entity list so unrelated Home Assistant state updates no longer repeat sorting work.
- **Item refresh detection**: task and shopping-list views now use the entity's `last_updated` timestamp, ensuring attribute-only changes such as task details and recurrence are reflected immediately.
- **Recurring task creation**: replaced the fixed 500 ms delay and summary-based lookup with bounded retries and UID set-difference detection. Recurrence is now assigned to the exact newly created task even when duplicate task names exist.
- **Frontend quality checks**: GitHub Actions now validates the panel with ESLint, Lit/Web Components rules, and Node's JavaScript syntax checker.

### Fixed
- **Stale list responses**: superseded WebSocket responses are ignored, preventing a slow request from replacing the items of a newly selected list.

## [0.5.0] - 2026-05-18

### Added
- **Custom panel**: Better To-do now registers a sidebar panel at `/better-todo` that mirrors the structural layout of the built-in HA To-do panel (`ha-two-pane-top-app-bar-fixed`) with a left pane and a right content area. The panel is implemented in plain JavaScript using LitElement accessed from HA's already-loaded frontend bundle (no external CDN dependency).
- **Left-pane todo list**: the left pane lists all `todo.*` entities found in `hass.states`. Entities are sorted alphabetically by friendly name; the built-in Better To-do Shopping List is always pinned last regardless of its translated name.
- **Right pane — task list view**: when a Better To-do task list is selected, the right pane renders a custom `better-todo-task-list` component that mirrors the behaviour of HA's native To-do panel. Items are displayed with a checkbox (mark done/pending), due-date and recurrence indicators, and a per-item delete button. A footer "Add task" button opens the Better To-do task dialog. Completed items are shown in a separate collapsed section below pending items.
- **Right pane — shopping list view**: when the built-in Shopping List is selected, the right pane renders a custom `better-todo-shopping-list` component. Items are **grouped by their assigned category**, with category headers shown in **alphabetical order** (only categories that contain at least one item are rendered). Each item displays its **name, quantity, and unit**. Items without a category appear after all named groups. Completed items are shown below all pending groups. Checkboxes allow marking items as done/pending.
- **Custom task dialog**: creating or editing a task opens a Better To-do-specific dialog (`better-todo-task-dialog`) with fields for task name, due date, optional due time, notes, and a **recurrence preset picker** (None / Daily / Weekly / Monthly / Yearly / Custom RRULE). Selecting *Weekly* reveals a day-of-week chip picker; selecting *Custom* exposes a free-text RRULE input. Recurrence is applied via the `better_todo.set_task_recurrence` service.
- **Mobile navigation (narrow screens < 750 px)**: on narrow screens the sidebar is replaced by a single-pane layout. Selecting a list shows the list content with a **back arrow** in the top-app-bar; tapping it returns to the list selector, which is rendered in the main content area with the same sorted order and the "Create list" footer row.
- **"Create list" pane footer**: a footer row with a `+` icon and the label *Create list* (localised via `hass.localize("ui.panel.todo.create_list")`) appears at the bottom of the left pane when the wide-screen layout is active.
- **List selection state**: clicking a list item selects it (highlighted via `ha-list-item`'s `.activated` property). The selection is persisted to `sessionStorage` so navigating away and back restores the last active list.
- **Empty state**: when no lists exist a localised "No lists found" message is displayed in the content area.
- **`async_setup`**: added integration-level setup that serves the frontend assets via `/better_todo_static` and registers the `better-todo-panel` custom panel with Home Assistant's `panel_custom` component.
- **`http` dependency**: added to `manifest.json` so Home Assistant loads the HTTP component before this integration.

### Fixed
- **`register_static_path` removed in recent HA versions**: replaced the deprecated `hass.http.register_static_path(...)` call with `hass.http.async_register_static_paths([StaticPathConfig(...)])` so the integration no longer raises `AttributeError: 'HomeAssistantHTTP' object has no attribute 'register_static_path'` during setup.
- **Panel and todo entities not loading**: `async_setup` was calling `panel_custom.async_register_panel` with `component_name=` instead of the correct `webcomponent_name=` parameter. This caused a `TypeError` that aborted integration setup entirely, preventing both the sidebar panel and all todo entities from being registered.
- **Panel rendering on fresh page load**: all component initialization is deferred until `ha-card` is defined, with a synchronous registration fast-path for the common case where HA's core bundle has already loaded. This eliminates the race condition where `createCustomPanelElement()` could run before `better-todo-panel` was registered, and prevents a `TypeError` when `Object.getPrototypeOf(customElements.get("ha-card"))` received `undefined`.
- **Panel title rendering**: the panel title slot now uses `<span slot="title">` instead of a block-level `<div>` to match `ha-panel-todo` behaviour inside `ha-two-pane-top-app-bar-fixed`'s MDC flex container.

## [0.4.2] - 2026-05-10

### Fixed
- **Shopping List translated name restored**: the built-in Shopping List entity now resolves its friendly name from translations in Home Assistant (for example, *Lista de la compra* in Spanish) instead of falling back to a lowercase/non-localized label like `shopping list`.

## [0.4.1] - 2026-05-10

### Added
- **Translated Shopping List name**: the built-in Shopping List entity now uses Home Assistant's translation mechanism (`_attr_translation_key = "shopping_list"`) so its friendly name adapts to the user's language. All five supported locales include the translated name: *Shopping List* (en), *Lista de la compra* (es), *Liste de courses* (fr), *Einkaufsliste* (de), and *Lista de compras* (pt). The `entity_id` (`todo.shopping_list`) remains unchanged.

## [0.4.0] - 2026-05-10

### Added
- **Description tags system**: task descriptions now support a tag-based metadata block designed for future extensions, using tags such as `[quantity:*]`, `[unit:*]`, `[category:*]`, and `[repeat:*]`.
- **`unit` support in `better_todo.set_task_details`**: the service now accepts a dedicated `unit` field and keeps quantity/unit split for better machine readability.
- **Recurrence tag sync**: `better_todo.set_task_recurrence` now also updates the `[repeat:*]` tag in the task description so recurrence is visible in the same tag system.
- **Description field help texts updated**: service strings/translations now include explicit guidance for the tag format in description-related fields.

## [0.3.1] - 2026-05-10

### Fixed
- **Shopping List due date removed**: items in the default Shopping List no longer expose a deadline / due date field.  A new `ShoppingListTodoListEntity` subclass is used for the Shopping List; it advertises only `CREATE`, `DELETE`, `UPDATE`, `MOVE`, and `SET_DESCRIPTION` features, so the HA UI never offers a date picker for shopping items.

## [0.3.0] - 2026-05-09

### Added
- **`better_todo.set_task_details` service** – sets quantity, category, and/or free-text notes on any task by its UID.  The data is encoded into the standard `description` field using a human-readable format (`Quantity: …` / `Category: …` lines followed by optional notes), so the information is immediately visible in the built-in HA Tasks panel without any custom card.
- **`task_details` state attribute** – the entity now also exposes a `task_details` dictionary (`{uid: {quantity, category}}`) alongside the existing `task_recurrence` attribute, making quantity and category accessible to automations and scripts.
- **Description encode/decode helpers** – internal `_encode_description` / `_decode_description` functions that keep the structured metadata and free-text notes independent, so callers can update individual fields without overwriting others.
- **Updated translations** – all five supported locales (en, es, fr, de, pt) now include translated strings for the new service and its fields.

## [0.2.2] - 2026-05-08

### Fixed
- **Todo panel visibility**: entities (`todo.<name>` and the default Shopping List) were created in the state machine but never appeared in the HA Todo panel because `_attr_todo_items` was never populated on startup. Added `async_added_to_hass()` to the entity so it immediately calls `async_update()` and initialises the item list as soon as the entity is registered with HA.
- **`_attr_has_entity_name` removed**: the flag was set to `True` without providing `device_info`. For standalone todo-list entities this flag is unnecessary and can cause unexpected name-resolution behaviour in newer HA versions.
- **`iot_class` corrected**: changed from `local_polling` to `local_push` in `manifest.json` to accurately reflect that the integration never polls (it sets `should_poll = False` and pushes state changes explicitly).

## [0.2.1] - 2026-05-08

### Fixed
- **`set_task_recurrence` service schema**: replaced the `vol.Schema`-wrapped validator with a plain `dict` schema for the entity service so that Home Assistant can correctly introspect and validate the service fields.

## [0.2.0] - 2026-05-07

### Added
- **Default Shopping List**: Better To-do now includes a built-in default list named **Shopping List**, inspired by Home Assistant's Shopping List integration behavior.
- **Independent setup list**: the default **Shopping List** is independent from user-created lists; the config flow still requires users to define a list name on first setup.
- **Additional translations**: added support for **Spanish (`es`)**, **Portuguese (`pt`)**, **French (`fr`)**, and **German (`de`)** while keeping **English (`en`)** as the default.

## [0.1.0] - 2026-05-06

### Added
- **Initial release** of the Better To-do integration for Home Assistant.
- **To-do list entity** (`todo.<name>`): a fully-featured task list backed by a local iCalendar (`.ics`) file, compatible with the standard Home Assistant to-do UI and dashboard card.
- **Full CRUD support** – create, read, update, delete, and reorder tasks entirely from the HA UI or via the built-in `todo.*` services.
- **Recurring tasks (RRULE)** – tasks can carry an iCalendar RRULE string (e.g. `FREQ=WEEKLY;BYDAY=MO`). When a recurring task is marked completed it is automatically **advanced** to the next occurrence and reset to *Needs Action* instead of being removed, giving a natural "rolling" behaviour.
- **`better_todo.set_task_recurrence` service** – sets or clears the RRULE on any task by its UID, callable from automations, scripts, and *Developer Tools → Actions*.
- **`task_recurrence` state attribute** – the entity exposes a dictionary of `{uid: rrule_string}` pairs so custom Lovelace cards or automations can read per-task recurrence rules.
- **Config-flow setup** – configure entirely through the UI; no YAML needed.
- **Local storage** – each list is persisted as a `.ics` file inside the HA `.storage` directory; no external services required.
- **HACS-compatible** structure (`hacs.json`, `manifest.json`).
- **GitHub Actions**: CI workflow with Ruff, Mypy, and Hassfest checks; HACS validation workflow.
- **Translations**: English UI strings.

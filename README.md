[![Geek-MD - Better To-do](https://img.shields.io/static/v1?label=Geek-MD&message=Better%20To-do&color=blue&logo=github)](https://github.com/Geek-MD/Better_ToDo)
[![Stars](https://img.shields.io/github/stars/Geek-MD/Better_ToDo?style=social)](https://github.com/Geek-MD/Better_ToDo)
[![Forks](https://img.shields.io/github/forks/Geek-MD/Better_ToDo?style=social)](https://github.com/Geek-MD/Better_ToDo)

[![GitHub Release](https://img.shields.io/github/release/Geek-MD/Better_ToDo?include_prereleases&sort=semver&color=blue)](https://github.com/Geek-MD/Better_ToDo/releases)
[![License](https://img.shields.io/badge/License-MIT-blue)](https://github.com/Geek-MD/Better_ToDo/blob/main/LICENSE)
[![HACS Custom Repository](https://img.shields.io/badge/HACS-Custom%20Repository-blue)](https://hacs.xyz/)

[![Ruff + Mypy + Hassfest](https://github.com/Geek-MD/Better_ToDo/actions/workflows/ci.yaml/badge.svg)](https://github.com/Geek-MD/Better_ToDo/actions/workflows/ci.yaml)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![Checked with mypy](https://www.mypy-lang.org/static/mypy_badge.svg)](https://mypy-lang.org/)

<!-- ha-marketplace:exclude-start -->
[![Open your Home Assistant instance and open Better To-do in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Geek-MD&repository=Better_ToDo&category=integration)
<!-- ha-marketplace:exclude-end -->

<img width="200" height="200" alt="image" src="https://github.com/Geek-MD/Better_ToDo/blob/main/custom_components/better_todo/brand/icon.png?raw=true" />

# Better To-do

A custom Home Assistant integration that provides a **local, file-based to-do list** with advanced task management features – most notably **recurring tasks** based on iCalendar RRULE intervals.

It builds on the built-in Local To-do integration. When you complete a recurring task, Better ToDo keeps the finished occurrence in the list and schedules the next one. [Local To-do documentation](https://www.home-assistant.io/integrations/local_todo)

Version **1.7.0** adds an Amazon Alexa connection for two-way syncing of Shopping and To-do lists.

---

## ✨ Features

- **Custom sidebar panel** – open *Better ToDo* at `/better-todo` to switch lists from the sidebar and manage tasks on the board. The selected list shows a progress meter, due dates, and recurrence indicators. The panel adapts to narrow screens and Home Assistant's dark mode. Lists supplied by other integrations use Home Assistant's native card inside the new layout.
- **Panel appearance** – choose **Default**, **High contrast**, or one of 13 palettes inspired by [Homebridge UI](https://github.com/homebridge/homebridge-config-ui-x/blob/latest/ui/src/scss/themes/themes-light.scss#L349-L361) under **Settings → Appearance**. Preview the colors in the current Home Assistant light or dark mode and select **Save** to remember your choice in this browser. Saved Ocean, Forest, and Sunset themes open as Teal, Green, and Orange respectively. External list cards can retain their native Home Assistant styling.
- **External list visibility** – show or hide individual external shopping and task lists from **Settings → External lists**. This preference is saved in the browser.
- **Two-way sync** – link writable Home Assistant lists from **List settings**. Each destination keeps its own item IDs. Shopping quantities appear in external titles, and task notes are shared with destinations that support descriptions.
- **Completed tasks** – completed tasks appear crossed out below active tasks in their own column or shopping category. Use **Hide completed** or **Show completed** to change their visibility across the panel. The preference lasts for the browser session, and hiding tasks does not change the progress calculation.
- **Due-date sections** – each unassigned or assignee column on Better ToDo task lists shows overdue tasks, tasks due today, tasks due from tomorrow through the next seven calendar days, tasks scheduled further out, and tasks without a due date. Each task appears once and empty sections are hidden. Date-only tasks remain due through the end of their day. Timed tasks become overdue at their due time. The panel uses the time zone selected in Home Assistant.
- **List progress** – on Better ToDo task lists, the percentage includes tasks without a due date and tasks due by the end of the next seven calendar days, across all assignee columns. Tasks due later enter the count when their due date comes within that window, including tasks completed early.
- **Automatic cleanup** – enabled by default with a retention period of one calendar month from completion. When enabled, the cleanup runs at startup and daily while Home Assistant runs. Tasks without a recorded completion date are retained.
- **List settings in the panel** – select a Better ToDo list and open **List settings** to rename it or set its completed-task retention. The list keeps its entity ID and existing tasks.
- **Full to-do list entity** – integrates natively with the Home Assistant [To-do list dashboard card](https://www.home-assistant.io/dashboards/todo-list/) and all built-in `todo.*` services.
- **Task assignment** – choose an active Home Assistant user in the task editor. Unassigned tasks stay in the selected list's left column. Assigned tasks appear once, under the user's name on the right. On narrow screens, the columns stack. Tasks stay in their original entity, and clearing the assignee returns a task to the unassigned column. The assignment persists when a recurring task advances. This view applies to regular Better ToDo lists.
- **Quick tags** – add metadata while typing a new item: `#2` sets a shopping quantity; `!3` sets task priority; `@Ana` assigns a task; `%tomorrow`, `%20:30`, `%5days`, `%21/12/26`, or `%monday` set its deadline; and `%%tuesday`, `%%20:30`, or `%%2weeks` create a recurrence. Tags are removed from the saved title and date plus time tags can be combined.
- **Recurring tasks (RRULE)** – attach any iCalendar RRULE string to a task (e.g. `FREQ=WEEKLY;BYDAY=MO`, `FREQ=DAILY`, `FREQ=MONTHLY;BYMONTHDAY=1`). When the task is marked done it rolls forward to the next occurrence automatically.
- **`better_todo.set_task_recurrence` service** – set or clear the RRULE on a task by its UID from an automation, script, or *Developer Tools → Actions*.
- **`task_recurrence` attribute** – the entity exposes a `{uid: rrule_string}` dictionary so custom Lovelace cards and automations can read per-task recurrence rules.
- **`better_todo.set_task_details` service** – attach a quantity, unit, category, or free-text notes. Structured details are available in entity attributes. The standard to-do description exposes the free-text notes on regular task lists.
- **`task_details` attribute** – the entity exposes a `{uid: {quantity, unit, category, repeat}}` dictionary so automations and scripts can read per-task metadata.
- **Default `Shopping List`** – a `todo.shopping_list` entity is created automatically on first setup, separate from any custom lists you create. Each product has a name and quantity, is automatically placed into a predefined translated category, and never uses a due date. Products can be edited or dragged between visible categories; manual corrections are remembered for future products with the same normalized name. Empty categories remain hidden. Its visible name is localized using your Home Assistant language (e.g. Spanish: *Lista de la compra*).
- **Local iCalendar storage** – each Better ToDo list is persisted as a `.ics` file in Home Assistant's `.storage` directory. Shopping sync uses the installed Home Assistant integrations to access external lists.
- **Config-flow setup** – configure entirely through the UI; no YAML needed.
- **Multiple lists** – add as many Better To-do lists as you need, each stored in its own file.
- **Responsive panel updates** – list data tracks attribute-only changes and ignores stale WebSocket responses when switching quickly between lists.
- **Reliable cold loading** – Better ToDo's own board loads directly. The panel imports Home Assistant's To-do frontend on demand for external lists.
- **Bundled icons** – the panel uses [Font Awesome Free 6.7.2 Solid](https://github.com/FortAwesome/Font-Awesome/tree/6.7.2/svgs/solid) icons by Fonticons, Inc., licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The SVG paths are served with Better ToDo.
- **Multilingual UI** – English (default), Spanish, Portuguese, French, and German.
- **HACS-compatible**.

---

## 📋 Requirements

| Requirement | Minimum version |
|-------------|----------------|
| Home Assistant | 2024.11.0 |
| HACS | 1.7.0 |

---

## 🛠 Installation

### Option 1: Marketplace (Home Assistant 2026.11 or newer)

1. Go to **Settings → Marketplace**.
2. Search for **Better To-do**, select **Install**, and confirm the version.
3. Complete setup when Home Assistant opens the integration page.

### Option 2: HACS (Home Assistant 2026.10 or older)

1. Open HACS → **Integrations**.
2. Click the three-dot menu → **Custom repositories**.
3. Add `https://github.com/Geek-MD/Better_ToDo` with category **Integration**.
4. Search for **Better To-do** and click **Download**.
5. Restart Home Assistant.

### Option 3: Manual installation

1. Copy the `custom_components/better_todo` directory into your `<config>/custom_components/` folder.
2. Restart Home Assistant.

### Upgrading from 0.7.0

Version 0.7.0 introduced task assignment. The redesigned panel, progress indicator, and completed-task filter require 0.8.0 or newer. Update the Better To-do integration, restart Home Assistant, and reload the Home Assistant page or reopen the companion app. The sidebar panel URL stays `/better-todo` and Home Assistant requests the new JavaScript asset automatically.

---

## ⚙️ Configuration

1. Go to **Settings → Devices & Services → Add Integration**.
2. Search for **Better To-do**.
3. Enter a **name** for your to-do list (e.g. `Shopping`, `Chores`).
4. Click **Submit**. The integration creates your named `todo.<name>` entity backed by a `.ics` file in `.storage/`.

On the **first setup**, a built-in **Shopping List** (`todo.shopping_list`) is also created automatically and is independent from the list name you entered. Subsequent setups only create the new custom list you name.

You can add multiple custom lists by repeating the setup process. Removing an integration entry deletes its associated `.ics` file from `.storage/`.

To adjust automatic cleanup, open **Settings → Devices & Services → Better To-do**, then select **Configure** on the list's entry. Turn **Enable automatic cleanup** on or off. When enabling it, select **Use the default (1 calendar month)** or **Set a custom period** and enter a positive whole number of calendar months. Disabling cleanup preserves completed tasks and remembers the last selected period. The saved settings apply at the next daily cleanup or when Home Assistant starts. The built-in Shopping List shares the settings of the entry that contains its entity.

Administrators can also apply these settings from **Better ToDo → select a list → List settings**. The panel lets you rename regular Better ToDo lists and the built-in Shopping List. The latter keeps its own name and shares cleanup settings with the entry that hosts it.

---

## Entities

| Entity | Domain | Description |
|--------|--------|-------------|
| `todo.<name>` | `todo` | The to-do list. Displays all tasks, supports create / update / delete / reorder from the UI. |
| `todo.shopping_list` | `todo` | Built-in Shopping List with product quantities, automatic categories, and no due dates. |

### State attributes

| Attribute | Type | Description |
|-----------|------|-------------|
| `task_recurrence` | `dict` | Maps each task UID to its RRULE string. Only present when at least one task has a recurrence rule set. |
| `task_details` | `dict` | Maps each task UID to a `{quantity, category}` dict. Only present when at least one task has structured details set via `set_task_details`. |
| `task_assignees` | `dict` | Maps assigned task UIDs to Home Assistant user IDs on regular Better ToDo lists. |
| `task_priorities` | `dict` | Maps prioritized task UIDs to their numeric priority. |

---

## Quick tags

Quick tags work when creating items from the Better ToDo panel or through Home Assistant's standard `todo.add_item` action. Valid tags are removed from the title after their value has been stored.

| Tag | Applies to | Example | Result |
|-----|------------|---------|--------|
| `#number` | Shopping List | `Beverage #2` | Quantity 2 |
| `!number` | Tasks | `Send report !2` | Priority 2 (1 highest, 5 lowest) |
| `@name` | Tasks | `Send report @Ana` | Assign to the matching active HA user; use `_` for spaces |
| `%value` | Tasks | `Call %tomorrow`, `Call %20:30` | One-time deadline |
| `%%value` | Tasks | `Bins %%tuesday`, `Medicine %%20:30` | Recurring deadline |

Spanish and English weekday and interval names are accepted. Supported one-time values include `mañana`/`tomorrow`, `noche`/`tonight`, `5días`/`5days`, `DD/MM/YY`, weekdays, and 24-hour times. Supported recurring values include weekdays, 24-hour times, and intervals such as `2semanas`/`2weeks`. Combine date and time tags in either order, for example `Pagar cuenta %mañana %20:30` or `Sacar basura %%martes %21:00`.

---

## Shopping List

The built-in **Shopping List** (`todo.shopping_list`) is automatically created on the first setup and is completely independent from any custom lists you add later. It is designed for day-to-day grocery and shopping management:

- Items have a **description** field only — no due date is offered in the UI.
- All CRUD operations (create, update, delete, reorder) and the `set_task_details` service work the same as on any other list.
- Use the trash icon in a product row or **Delete** in the product editor to remove it after confirmation. Task rows and the task editor also support confirmed deletion.
- Shopping items have no recurrence.

### Purchase suggestions

Better ToDo looks at the last three distinct days you marked a product as purchased. It can learn patterns such as every few days, every other week, or every month. If it finds a repeating interval, the product appears under **Suggestions** below the Shopping List progress when its next purchase is due. Monthly patterns can follow the same date or the last day of each month. Products already pending are skipped.

Select **✓** to add the product with its last quantity and unit. It goes to the usual category as a pending purchase and can then sync to linked lists. Select **×** and confirm to dismiss it for the current purchase cycle. It can be suggested again after a new purchase is recorded. Suggestions and up to a year of purchase history stay in Better ToDo, separate from completed-item cleanup and from task lists.

### Import purchases and report completions

1. Install and configure the provider in Home Assistant. Examples include Alexa Devices, Bring!, Mealie, Local To-do, and writable CalDAV task lists such as Nextcloud. Availability depends on your Home Assistant version and the provider exposing a writable `todo.*` entity. For Alexa, see [Connect Amazon Alexa](#connect-amazon-alexa).
2. As a Home Assistant administrator, select **Shopping List → List settings** in Better ToDo.
3. Under **Import purchases**, select the source lists and save. Better ToDo imports their pending items using its usual category, quantity, and unit defaults. A destination selected under **Two-way sync** already imports items and is omitted from the separate import choices.
4. Use **Settings → External lists → Show in panel** to control whether an external list appears in the Better ToDo sidebar and compact list picker. Visibility is saved in this browser and works independently of sync.

Checking off an imported item in Better ToDo marks the corresponding item complete in its source list. Source links survive restarts, and failed completions are retried while that source is enabled. When Better ToDo observes a linked source item complete and later sees it pending again, it imports a new purchase. Sync reacts to Home Assistant state changes and checks once per minute as a fallback. Changes made in a provider become visible after its Home Assistant integration receives them.

New items created in Better ToDo, edits, deletions, and completions made in the external list stay on their respective sides. Products with the same name from different lists are independent. Disabling a source pauses synchronization and retains the existing links.

Clients that read the Better ToDo Shopping List directly through Home Assistant see explicit quantities in the title, for example `Milk (2)`, and receive an empty description. A product received without a quantity keeps its original public title so title-based clients can link it. Better ToDo displays the default quantity of one in its own panel.

### Two-way sync

Select a shopping or task list in Better ToDo, open **List settings**, and select its destinations under **Two-way sync**. Destinations must support creating and updating Home Assistant to-do items, such as the Alexa Devices Shopping List. Each external list can be linked to one Better ToDo list.

On a new Better ToDo installation, the built-in Shopping List links automatically when Home Assistant exposes one compatible Alexa Shopping List. If there are several Alexa Shopping Lists, choose the destination in **List settings**. Existing installations keep their saved sync settings.

The **Two-way sync** section remains visible when there are no selectable lists. It indicates when a destination is already used elsewhere or does not support adding and editing items.

If the Alexa To-do List was previously set to import into Shopping, selecting it as a task destination stops that import and keeps existing Better ToDo items.

- Open items added in Better ToDo are sent to every selected destination. Pending items brought in from an external list stay linked to that source. Items with the same title remain separate.
- Titles and completion or reopening sync in both directions. Task notes sync where the destination supports descriptions. Shopping quantities travel in the title, such as `Milk (2)`. A given field changed on both sides between reads uses the Better ToDo value.
- Explicit deletions in Better ToDo are sent to linked Alexa lists. Failed deletions are retried, including after a restart. Automatic cleanup and deletions made in Alexa stay on their original side, as do task deadlines, recurrence, assignment, priority, and shopping notes.
- Home Assistant's add action does not return an item ID. For Alexa, Better ToDo sends the final title and compares the IDs before and after creation. If there are multiple possible matches, it leaves the link pending. Other destinations can briefly show a unique `BTD sync …` title while Better ToDo confirms the ID.

With Apple Reminders, select the writable Home Assistant list that the Companion app pairs with Apple Reminders. Use that list as the destination in Better ToDo. A direct Companion pairing with the Better ToDo entity already has its own two-way sync.

#### Connect Amazon Alexa

- When **Alexa Devices** is configured, select its lists under **List settings → Two-way sync**.
- If it is absent, open **Better ToDo → Settings → Amazon Alexa**. Choose **Set up Alexa Devices** for the Home Assistant integration, or **Connect lists only** and select **Connect Amazon Alexa lists** in the Better ToDo setup wizard.
- For a direct connection, sign in with your Amazon account and a code from an authenticator app. Better ToDo stores the resulting session in Home Assistant. If Amazon revokes it, reauthenticate from **Settings → Devices & services**. The lists-only client uses the Alexa web service through `aioamazondevices` and requires compatible Home Assistant dependencies. It was tested with Home Assistant 2026.12.
- In Better ToDo, open **List settings → Two-way sync** in each list and match Shopping to Alexa Shopping and tasks to Alexa To-do. The direct connection queries the two built-in lists about once a minute. If you later configure Alexa Devices, it takes precedence and the direct connection pauses. After removing Alexa Devices, reload the direct Amazon Alexa entry from **Settings → Devices & services** to resume.

#### Diagnose outgoing Alexa sync

Check that Alexa is selected under **List settings → Two-way sync** for the particular Better ToDo list. **Shopping List → List settings → Import purchases** imports purchases and reports completions to the source.

To trace an outgoing item, enable debug logging for Better ToDo from its integration menu in Home Assistant and reproduce the issue. Look for the configured sync mode, the destination entity ID, and the `Alexa export` lines in the downloaded log. These trace the create request, its acknowledgement, and ID confirmation using item IDs instead of titles or notes.

#### Use Apple Reminders with Better ToDo

Set up **Reminders Sync** in the **Home Assistant Companion app on your iPhone or iPad**. This iOS Labs feature pairs each Apple Reminders list with an existing Home Assistant `todo.*` entity. [Home Assistant Companion documentation](https://companion.home-assistant.io/docs/integrations/ios-reminders-sync/)

1. In Home Assistant, go to **Settings → Devices & services → Add integration → Local to-do** and create a list such as **Apple Groceries**. This is the source list for Better ToDo's built-in Shopping List. [Local to-do documentation](https://www.home-assistant.io/integrations/local_todo/)
2. On your iPhone or iPad, open the **Home Assistant** app and go to **Settings → Companion app → Reminders Sync**. Grant the app full access to Reminders when prompted.
3. Tap **Add**. Choose your Home Assistant server if prompted, select the **Groceries** list from Apple Reminders and **Apple Groceries** as the Home Assistant list, set **Sync direction** to **Two-way**, and tap **Save**. This direction lets new reminders reach Home Assistant and completions travel back to Apple Reminders. Repeat for each list you want to pair. If the new Home Assistant list is missing, tap the refresh icon in Reminders Sync.
4. As a Home Assistant administrator, open **Better ToDo → Shopping List → List settings → Import purchases**, select **Apple Groceries**, and save. **Settings → External lists → Show in panel** controls whether the source list appears in the panel.
5. To test the setup, add an item in Apple Reminders and tap **Sync now** in the Companion app. The item should appear in **Apple Groceries** in Home Assistant and then in the Better ToDo Shopping List. Complete it in Better ToDo, wait for it to be checked off in **Apple Groceries**, and run **Sync now** again to confirm the completion appears in Apple Reminders.

For a general task list, you can pair Apple Reminders directly with a regular Better ToDo `todo.*` entity in step 3. That setup uses the Companion app to sync that task list, so the shopping import in step 4 is only needed for the grocery workflow.

To pick up Home Assistant changes while the Companion app is open, configure **Check Home Assistant every**. For background sync, configure **Ask iOS to sync every** and enable **Background App Refresh** for Home Assistant in iOS. iOS determines when background sync actually runs. If a change has yet to appear, use **Sync now** and check **Sync history**. [Sync timing and troubleshooting](https://companion.home-assistant.io/docs/integrations/ios-reminders-sync/#when-syncing-happens)

---

## Recurring tasks

Recurrence is powered by the [iCalendar RRULE standard](https://icalendar.org/iCalendar-RFC-5545/3-8-5-3-recurrence-rule.html) via the `ical` Python library.

### Setting a recurrence rule

Use the `better_todo.set_task_recurrence` service:

```yaml
action: better_todo.set_task_recurrence
target:
  entity_id: todo.chores
data:
  item: "abc123-uid-of-the-task"
  rrule: "FREQ=WEEKLY;BYDAY=MO"
```

To **remove** recurrence from a task, omit `rrule` or set it to an empty string:

```yaml
action: better_todo.set_task_recurrence
target:
  entity_id: todo.chores
data:
  item: "abc123-uid-of-the-task"
  rrule: ""
```

### How auto-advance works

When you complete a recurring task in the UI or through `todo.update_item`, the finished occurrence appears with the completed tasks in the same list and assignee column. It keeps its original due date and follows the same retention period as other completed tasks in the list.

When another occurrence is scheduled, the active task keeps its UID and moves to the next due date with the **Needs Action** status. At the end of the series, the last occurrence stays completed.

### RRULE examples

| Rule | Meaning |
|------|---------|
| `FREQ=DAILY` | Every day |
| `FREQ=WEEKLY;BYDAY=MO` | Every Monday |
| `FREQ=WEEKLY;BYDAY=MO,WE,FR` | Every Mon, Wed, Fri |
| `FREQ=WEEKLY;INTERVAL=2;BYDAY=MO` | Every other Monday |
| `FREQ=MONTHLY;BYMONTHDAY=1` | First day of every month |
| `FREQ=YEARLY;BYMONTH=1;BYMONTHDAY=1` | Every 1 January |
| `FREQ=DAILY;COUNT=5` | 5 times, then stops |
| `FREQ=DAILY;UNTIL=20271231` | Daily until 31 Dec 2027 |

---

## 🖥 Services

### `better_todo.set_task_recurrence`

Sets or clears the iCalendar RRULE recurrence rule on a specific task.

| Field | Required | Description |
|-------|----------|-------------|
| `item` | ✅ | The UID of the task to update. Find it in the `task_recurrence` attribute or via Developer Tools. |
| `rrule` | ❌ | RRULE string (e.g. `FREQ=WEEKLY;BYDAY=MO`). Omit or leave blank to remove recurrence. |

**Target**: a `todo` entity from the `better_todo` integration.

### `better_todo.set_task_details`

Attaches quantity, unit, category, or free-text notes to a specific task. Structured data is stored internally and exposed in `task_details`.

| Field | Required | Description |
|-------|----------|-------------|
| `item` | ✅ | The UID of the task to update. |
| `quantity` | ❌ | Value for `[quantity:*]` (e.g. `2`). You can still pass `2 kg`; `unit` is auto-split when possible. Omit to leave the existing value unchanged. |
| `unit` | ❌ | Value for `[unit:*]` (e.g. `kg`). Omit to leave the existing value unchanged. |
| `category` | ❌ | Value for `[category:*]` (e.g. `Dairy`, `Meat`). Omit to leave the existing value unchanged. |
| `notes` | ❌ | Free-text notes to store alongside the structured metadata. Omit to leave the existing value unchanged. |

**Target**: a `todo` entity from the `better_todo` integration.

```yaml
action: better_todo.set_task_details
target:
  entity_id: todo.shopping_list
data:
  item: "abc123-uid-of-the-task"
  quantity: "2"
  unit: "kg"
  category: "Meat"
  notes: "Pick up at the corner shop"
```

The internal iCalendar description will contain:

```
[quantity:2] [unit:kg] [category:Meat]

Pick up at the corner shop
```

---

## 💡 Automations example

```yaml
# Automatically set a weekly recurrence on a newly-created task named "Weekly review"
automation:
  - alias: "Set weekly recurrence on Weekly review task"
    trigger:
      - platform: state
        entity_id: todo.chores
    condition:
      - condition: template
        value_template: >
          {{ trigger.to_state.attributes.todo_items | selectattr('summary', 'eq', 'Weekly review')
             | list | count > 0 }}
    action:
      - variables:
          uid: >
            {{ (trigger.to_state.attributes.todo_items
                | selectattr('summary', 'eq', 'Weekly review')
                | list | first).uid }}
      - action: better_todo.set_task_recurrence
        target:
          entity_id: todo.chores
        data:
          item: "{{ uid }}"
          rrule: "FREQ=WEEKLY;BYDAY=MO"
```

---

## 🗂️ Changelog

See [CHANGELOG.md](CHANGELOG.md).

---

## 📜 License

This project is licensed under the [MIT License](LICENSE).

---

<div align="center">

💻 **Proudly developed with GitHub Copilot and ChatGPT Codex** 🚀

</div>

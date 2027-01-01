# Better To-do for Home Assistant

[![Latest release](https://img.shields.io/github/v/release/Geek-MD/Better_ToDo)](https://github.com/Geek-MD/Better_ToDo/releases)
[![Build status](https://github.com/Geek-MD/Better_ToDo/actions/workflows/ci.yaml/badge.svg)](https://github.com/Geek-MD/Better_ToDo/actions/workflows/ci.yaml)
[![MIT license](https://img.shields.io/badge/License-MIT-blue)](LICENSE)

<img width="96" height="96" alt="Better To-do logo" src="https://github.com/Geek-MD/Better_ToDo/blob/main/custom_components/better_todo/brand/icon.png?raw=true" />

Better To-do brings household tasks and groceries into one place in Home Assistant. Keep track of what’s due, see who’s doing it, and let recurring chores schedule themselves. When you’re making a shopping list, Better To-do can suggest the things you tend to buy again.

Tasks and groceries have their own lists and live in your Home Assistant installation. Use the Better ToDo panel from the sidebar, or put a list on an existing Home Assistant dashboard. On wider screens, you can scroll through a list while keeping Better ToDo navigation and Settings in view. If you already add items through Alexa, you can keep doing that and manage the same linked items from Better ToDo.

[What you can do](#what-you-can-do) · [Get started](#get-started) · [Connect Alexa](#connect-amazon-alexa) · [Sync other lists](#sync-other-lists) · [Automation reference](#automation-reference)

## What you can do

### Keep on top of household tasks

Give a task a due date, set its priority, or assign it to someone in Home Assistant. The board groups tasks by who’s doing them and when they’re due, then sorts each section by priority and title, with a progress meter for work due in the next seven days and tasks without a deadline. On a narrow screen, the columns stack so you can still work through the list on your phone.

Set a chore to repeat and check it off when you’re done. Better ToDo records the completed occurrence and moves the active task to its next due date. **Hide completed** leaves recently completed tasks and purchases visible for 10 minutes so you can uncheck them. Change the delay or turn it off in **Better ToDo → Settings**. **Show completed** lets you see completed items after the delay. The delay preference follows your Home Assistant account. **List settings** lets you change the list’s name and the retention period for completed items. Cleanup runs at startup and daily, with a default retention of one calendar month.

From **1.7.9**, select **List settings → Retention → Custom period** to set a number of weeks, such as **1 week** or **2 weeks**. The default stays **one calendar month**; previously saved month-based periods keep their duration, and the unit selector also supports calendar months. A week is seven local calendar days. The setting applies to both tasks and purchases; Shopping shares the cleanup settings of its hosting list. Completed items still count toward progress while merely hidden. After startup or daily cleanup removes them, they no longer contribute to the total or completed count. Shorter retention changes which saved items contribute to progress; it does not reset the counter weekly or erase the separate purchase history.

### Make the next shopping trip easier

Add a product, give it a quantity, and Better ToDo places it under a shopping category. On wider screens, categories fit into up to four columns, with the next category going beneath the shortest column. The compact layout shows one column. Move a product to a different category and the list remembers your choice the next time you add it. Use the trash icon or the editor to delete a product or task after confirming.

As you check off purchases, Better ToDo looks for patterns in the days you bought each product. Milk might come back every few days, while detergent might come back every month. When a product is due, it appears under **Suggestions**, just below the progress meter. Tap **✓** to add it with its last quantity and unit, or tap **×** and confirm to skip this purchase cycle. Only accepted suggestions become regular shopping items and can sync to linked lists.

From **1.7.8**, two completed purchases on different dates are enough to estimate when to buy a product again. The initial estimate is the gap between them. Each later purchase adjusts it by combining 50% of the previous estimate with 50% of the latest gap, giving recent habits more weight. Predictions use the distinct purchase dates within the retained year and still recognize monthly and month-end patterns. Multiple purchases on one date count as one date for scheduling. A product already pending in the list is not suggested again.

Starting with **1.7.7**, new products received from any compatible external shopping list—through **Import purchases** or **Two-way sync**—can also appear under **Usual purchase amounts**. Better ToDo matches the product name without case or accent differences and compares its current amount with your recorded purchase history. Two completed purchases with the same quantity/unit within the retained year are sufficient. When several amounts repeat, it uses the most frequent; ties are resolved using the most recent purchase. Different units are not converted. For example, an imported **Uno al día** can suggest **1 u → 2 u** if you have bought two units at least twice.

From **1.7.10**, an imported product without an explicit quantity or unit is completed automatically when its name has a reliable match in history. For example, importing `queso` can immediately show **Queso (500) g** if you have bought that product as 500 g at least twice. Exact names are matched without case or accent differences. A unique partial name or a close spelling variation can also recover the historical product name; if several products match closely (such as multiple kinds of cheese), BTD does not choose automatically. The current product keeps its external UID, notes, and any manual category, and retries never duplicate it. This applies to all compatible import and two-way sync providers. Local manual creation is unaffected. Explicit amounts such as `queso 250 g` stay as entered and can still receive an optional habitual-amount suggestion. Automatic completion in BTD does not add new write capabilities to an import-only source.

Spanish amounts written as words by a source list are normalized too: `quinientos gramos de queso` becomes **Queso (500) g**, `medio kilo de queso` becomes **Queso (0.5) kg**, and `dos leches` stores a count of **2 u**. Numeric values with spoken unit names, decimal phrases such as `uno coma cinco litros`, and `un kilo y medio` are supported. A stated amount takes precedence over the habitual amount; history can still normalize the product name or offer an optional amount edit. Exact names already in history are protected before parsing, so known products such as **Tres leches** keep their name. **Uno al día** is preserved even without history. Counts are not converted into package sizes or volumes.

English spoken amounts use the same import workflow: `five hundred grams of cheese` becomes **Cheese (500) g**, `half a kilo of cheese` becomes **Cheese (0.5) kg**, and `two milks` records **2 u**. Examples also include `one and a half kilos`, `one point five liters`, `twenty-one eggs`, and `a dozen eggs` (**12 u**). British and US spellings such as `litres/liters`, `millilitres/milliliters`, and `grammes/grams` are recognized, as are ounces and pounds. **One A Day** remains a product name even without history; exact historical names are protected in both languages. Recognition follows the imported text, so English imports also work when the panel is set to Spanish.

Imperial/customary units are available in the product editor and creation form, in numeric quick entry, and in spoken imports. Weight uses `oz`, `lb` (also `lbs` on input), and `st`; volume uses `fl oz`, `pt`, `qt`, and `gal`; length uses `in`, `ft`, and `yd`. For example, `milk 8 fl oz` stores eight fluid ounces, while `cheese 8 oz` stores eight ounces of weight. Fractions such as `milk 1/2 gal` and `milk 1 1/2 gal` are accepted. If an import specifies US or British imperial volume, BTD keeps it as distinct units such as `US gal` or `imp gal`; those options are also available in the unit selector. An unqualified `gal` remains unqualified. BTD does not convert these units into metric values or treat US and British volume measures as interchangeable.

Select **✓** to apply the amount to that same product, or **×** and confirm to keep the current amount. Neither action creates another product. The name, notes, category, and external-list link are preserved, and your choice survives restarts and sync retries. A proposal disappears if you edit the imported name or amount, complete the product, or delete it. Accepted edits follow the linked list's existing sync capabilities; import-only sources remain import-only. These edit suggestions are separate from reminders to buy a product again.

### Keep using Alexa and the lists you already have

Link a writable Home Assistant to-do list to Better ToDo and add, rename, or check off items from either side. Version **1.7.0** gives Alexa users two ways to connect. Use **Alexa Devices** if it’s already set up, or connect Amazon directly from Better ToDo for the built-in Shopping and To-do lists.

Better ToDo can also work with services such as Bring!, Mealie, writable CalDAV lists, and Apple Reminders paired through the Home Assistant Companion app. What syncs depends on the actions each provider supports.

## Get started

### 1. Install Better To-do

Better To-do requires Home Assistant **2024.11.0 or newer**. You can set up the integration in the interface without editing YAML.

| Installation | Steps |
|---|---|
| **Marketplace** · Home Assistant 2026.11 or newer | Open **Settings → Marketplace** and search for **Better To-do**. If it’s missing from the catalog, select **Add from link** and enter `https://github.com/Geek-MD/Better_ToDo`. Install the integration and follow Home Assistant’s prompts. |
| **HACS** | Open HACS, select **⋮ → Custom repositories**, and add `https://github.com/Geek-MD/Better_ToDo` as an **Integration**. Download **Better To-do**, then restart Home Assistant. |
| **Manual** | Copy `custom_components/better_todo` from a release into your Home Assistant configuration’s `custom_components/` folder. Restart Home Assistant. |

<!-- ha-marketplace:exclude-start -->
[![Open Better To-do in the Home Assistant Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Geek-MD&repository=Better_ToDo&category=integration)
<!-- ha-marketplace:exclude-end -->

### 2. Create your first list

1. Go to **Settings → Devices & services → Add integration** and search for **Better To-do**.
2. Choose **Create a Better To-do list** if prompted. Enter a name such as **Household tasks**.
3. Open **Better ToDo** in the sidebar. Your named task list and the built-in **Shopping List** are ready to use.

To show or hide the native To-do panel in the sidebar, open **Better ToDo → Settings** and use **Show the Home Assistant To-do panel in the sidebar**. The setting applies across the Home Assistant instance, and the native panel is still available at `/todo`.

Use **New list** in the panel when you want another task list. Each list is saved in its own iCalendar file in Home Assistant’s `.storage` directory. Removing a list’s integration entry deletes the file for that list.

### 3. Try adding something

Add **Olives 250 g** to Shopping and `Take out the bins every Tuesday` to your task list. Better ToDo understands the amount and recurrence, stores the structured values, and keeps the titles clean. You can also set those values from the item editor.

The panel uses Home Assistant’s language and works in English, Spanish, Portuguese, French, and German. Use **Settings → Appearance** to choose a palette. Better ToDo saves the palette, list visibility, and completed-item preferences in Home Assistant so they follow your account across devices. To bring over browser preferences from a previous version, open Better ToDo in the browser where you set them.

## Connect Amazon Alexa

**If Alexa Devices is already configured**, open **Better ToDo → Settings → External lists**, expand **Alexa Devices**, and choose the Alexa list and its Better ToDo counterpart. [Alexa Devices documentation](https://www.home-assistant.io/integrations/alexa_devices/)

**If Alexa Devices is absent**, open **Better ToDo → Settings → External lists → Integrations to install or connect**, expand **Amazon Alexa**, and choose one of these options.

| Option | What it does |
|---|---|
| **Install official integration · Alexa Devices** | Opens Home Assistant’s Alexa Devices setup. After setup, select the lists in Better ToDo. |
| **Connect lists only** | Opens the Better To-do setup wizard. Choose **Connect Amazon Alexa lists**, then sign in to Amazon with a current code from your authenticator app. This connection exposes the built-in Shopping and To-do lists. |

In Better ToDo, link Alexa Shopping to **Shopping List** and Alexa To-do to the task list of your choice. Each external list can be linked to one Better ToDo list. Sync starts when you select a list and save. Existing installations keep their saved selections.

The direct connection checks for updates about once a minute. Better ToDo saves the Amazon session in Home Assistant. If Amazon asks you to sign in again, finish reauthentication in **Settings → Devices & services**. The lists-only connection uses the Alexa web service through `aioamazondevices` and was tested with Home Assistant 2026.12.

Alexa Devices takes precedence if you configure it later. To resume the direct connection after removing Alexa Devices, reload the Amazon Alexa entry in **Settings → Devices & services**.

## Sync other lists

Open **Better ToDo → Settings → External lists**. The three expandable sections let you manage connections in one place.

- **Configured integrations** shows linked lists and how they sync. Use **Unlink** to stop syncing a pair.
- **Detected, awaiting setup** shows providers with no Better ToDo links. Open a provider, pick the external list and the matching Better ToDo list, and select **Save link**. After you save its first link, it moves to **Configured integrations**.
- **Integrations to install or connect** opens setup for providers you haven’t configured in Home Assistant. Alexa also offers a direct Better ToDo connection for its built-in lists.

| Setting | What it shares |
|---|---|
| **Two-way sync** | New items, titles, completion, and reopening in both directions. Task notes sync when the provider supports descriptions. |
| **Import purchases** | Pending purchases come into Better ToDo. Checking them off in Better ToDo completes them in the source list. |
| **External list visibility** | Controls which external lists appear in the Better ToDo sidebar and list picker for your Home Assistant account. |

You can also manage links from an individual list’s **List settings**.

A shopping destination already selected for **Two-way sync** doesn’t need **Import purchases**. If a legacy shopping import uses Alexa’s To-do List, linking it from a Better ToDo task list ends that import and preserves the items already in Better ToDo.

### What travels with an item

- Shopping quantities appear in the external title, such as `Milk (2)`. Task deadlines, recurrence, assignment, priority, and shopping notes stay in Better ToDo.
- When you delete an item in Better ToDo, the deletion is also sent to linked Alexa lists. Better ToDo retries failed removals. Automatic cleanup and deletions made in Alexa stay on the side where they happened.
- If the same field changes on both sides between sync checks, the Better ToDo value takes precedence. Items with the same title can remain separate.

### Use Apple Reminders

Use **Reminders Sync** in the Home Assistant Companion app on iPhone or iPad to pair Apple Reminders with a Home Assistant list. [Companion app instructions](https://companion.home-assistant.io/docs/integrations/ios-reminders-sync/)

- **Tasks** can pair directly with a Better ToDo task list.
- **Groceries** can pair with a Home Assistant **Local to-do** list. Select that list under **Two-way sync** or **Import purchases** in the Better ToDo Shopping List settings, depending on which changes you want to share. [Local to-do documentation](https://www.home-assistant.io/integrations/local_todo/)

Use **Sync now** in the Companion app to check the pairing. iOS controls when background sync runs. [Sync timing and troubleshooting](https://companion.home-assistant.io/docs/integrations/ios-reminders-sync/#when-syncing-happens)

### Troubleshoot Alexa sync

Check that the matching Alexa list is selected under **Settings → External lists → Configured integrations**. If there are no compatible destinations, confirm that Home Assistant exposes a writable `todo.*` entity for the list. If a destination is in use, check the settings for your other lists.

To trace an Alexa export, enable debug logging from the Better To-do integration menu, reproduce the issue, and download the log. Look for the sync mode, destination entity ID, and `Alexa export` lines. Those entries show whether Alexa acknowledged creation and whether Better ToDo found the remote item ID.

## Quick tags

Type a task or product with its quick tags in the field below the list progress, then press **Enter** to add it. Use **New task** or **Add product** beside the field to open the full form. Quick tags also work through Home Assistant’s `todo.add_item` action.

You can also write common dates, schedules, quantities, and units naturally. For example:

- `Buy bread tomorrow` or `Call Ana today at 21:00` sets a one-time deadline.
- `Team meeting every Monday at 12:00` creates a weekly recurrence.
- `Go to the gym Monday Wednesday and Friday` creates a three-day weekly recurrence.
- `Close accounts the first Friday of every month` creates an ordinal monthly recurrence.
- `Olives 250 g` stores the product as **Olives**, quantity **250**, and unit **g**.

Spanish equivalents such as `mañana`, `hoy a las 21:00`, `todos los lunes`, `lunes miércoles y viernes`, and `el primer viernes de cada mes` are supported. New task and product names automatically start with an uppercase letter.

Hover over the **?** icon for examples. You can also tap it or activate it with the keyboard.

| Tag | Example | Effect |
|---|---|---|
| `#number` | `Milk #2` | Sets the shopping quantity to 2. |
| `@category` (Shopping) | `Olives 250 g @conservas` | Assigns an existing shopping category manually. Separate words with hyphens: `Apples 2 kg @frutas-y-verduras`. |
| `!number` | `Send report !2` | Sets task priority. 1 is highest and 5 is lowest. |
| `+name` | `Send report +Ana` | Assigns to an active Home Assistant user. Use a username, display name, or unambiguous partial name. |
| `*value` | `Call *tomorrow` | Sets a one-time deadline. |
| `**value` | `Bins **tuesday` | Sets a recurring deadline. |
| `@place` | `Send report @"Home office"` | Stores and displays the task’s context or location. |
| `// note` | `Milk #2 // Lactose-free` | Adds the rest of the line as a note on a task or shopping item. |

Use quotes or underscores for multiword assignees and locations. If a partial name matches several people, enter the full name or username.

As of **1.7.6**, typing `@` in Shopping quick entry or the product creation form offers category suggestions, including custom and renamed categories. Continue typing to filter without worrying about accents or capitalization. Select with a click or the arrow keys and **Enter**; **Esc** closes the suggestions. Press Enter again to submit the product. Autocomplete inserts a lowercase, accent-free tag with hyphens, such as `@frutas-y-verduras` for **Frutas y verduras** or `@feria-local` for **Feria local**. The original category name and internal ID are preserved. The tag takes precedence over the category selected in the form and is stored as a manual assignment. Without a category tag, normal automatic classification still applies. Unknown or ambiguous category names produce an error so you can correct the input. Category tags also work through `todo.add_item` using a category ID or a translated/custom name with hyphens; quoted names remain supported. In task lists, `@` still specifies context or location.

English and Spanish weekday and interval names are supported. One-time deadlines can use values such as `*mañana`, `*tonight`, `*5days`, `*21/12/26`, or `*20:30`. Use values such as `**tuesday`, `**20:30`, or `**2weeks` for recurrence. Combine date and time when needed, as in `Sacar basura **martes *21:00`. Explicit tags take precedence over natural phrases. Put notes after the other tags.

## Automation reference

### Entities and attributes

Better ToDo lists are Home Assistant `todo.*` entities. Use them with the standard [To-do list dashboard card](https://www.home-assistant.io/dashboards/todo-list/) and [to-do actions](https://www.home-assistant.io/integrations/todo/). The built-in Shopping List is normally `todo.shopping_list`. Pick the actual entity ID for your list in **Developer Tools → States**.

| State attribute | What it contains |
|---|---|
| `task_recurrence` | Task UIDs mapped to recurrence rules. |
| `task_details` | Item UIDs mapped to structured details such as quantity, unit, and category. |
| `shopping_edit_suggestions` | Imported product UIDs with proposed habitual amounts and their current amounts; accepting edits the existing item. |
| `task_assignees` | Task UIDs mapped to Home Assistant user IDs. |
| `task_priorities` | Task UIDs mapped to numeric priorities. |
| `task_locations` | Task UIDs mapped to the context or location supplied with `@`. |

### Recurring tasks

Use `better_todo.set_task_recurrence` with a task UID and an [iCalendar RRULE](https://icalendar.org/iCalendar-RFC-5545/3-8-5-3-recurrence-rule.html). Omit `rrule` or send an empty string to clear recurrence.

```yaml
action: better_todo.set_task_recurrence
target:
  entity_id: todo.household_tasks
data:
  item: "abc123-uid-of-the-task"
  rrule: "FREQ=WEEKLY;INTERVAL=2;BYDAY=MO"
```

| Rule | Schedule |
|---|---|
| `FREQ=DAILY` | Every day |
| `FREQ=WEEKLY;BYDAY=MO,WE,FR` | Every Monday, Wednesday, and Friday |
| `FREQ=WEEKLY;INTERVAL=2;BYDAY=MO` | Every other Monday |
| `FREQ=MONTHLY;BYMONTHDAY=1` | On the first day of the month |
| `FREQ=DAILY;COUNT=5` | Five daily occurrences |

On completion, the finished occurrence keeps its due date and belongs to the same assignee. The active task retains its UID when it advances. At the end of a finite series, the final occurrence stays completed.

### Item details

Use `better_todo.set_task_details` to update a quantity, unit, category, or notes. Omit any optional field you want to retain. Regular task lists also expose free-text notes through the standard to-do description.

```yaml
action: better_todo.set_task_details
target:
  entity_id: todo.shopping_list
data:
  item: "abc123-uid-of-the-item"
  quantity: "2"
  unit: "kg"
  category: "Meat"
  notes: "Pick up at the corner shop"
```

Find these and other Better ToDo actions in **Developer Tools → Actions**. Use `todo.get_items` to retrieve item UIDs and summaries for automations.

## Project links

- [Release notes](CHANGELOG.md) and [downloads](https://github.com/Geek-MD/Better_ToDo/releases)
- [Report a problem or request a feature](https://github.com/Geek-MD/Better_ToDo/issues)
- [MIT license](LICENSE)

The panel uses [Font Awesome Free 6.7.2 Solid](https://github.com/FortAwesome/Font-Awesome/tree/6.7.2/svgs/solid) icons by Fonticons, Inc., under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Its color palettes draw on the [Homebridge UI](https://github.com/homebridge/homebridge-config-ui-x/blob/latest/ui/src/scss/themes/themes-light.scss#L349-L361).

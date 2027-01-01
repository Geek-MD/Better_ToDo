import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { runInNewContext } from "node:vm";

const source = readFileSync(new URL(
  "../custom_components/better_todo/frontend/better-todo-panel.js", import.meta.url
), "utf8");

class HTMLElement {}
class LitElement extends HTMLElement {
  static ["_$litElement$"] = true;
  dispatchEvent() {}
  requestUpdate() {}
}

function loadPanel(globals = {}) {
  const legacy = class extends LitElement {};
  const elements = new Map([
    ["ha-card", class extends LitElement {}],
    ["better-todo-panel", legacy],
    ["better-todo-task-dialog", legacy],
    ["better-todo-panel-v080", legacy],
    ["better-todo-panel-v110", legacy],
    ["better-todo-panel-v140", legacy],
    ["better-todo-panel-v150", legacy],
    ["better-todo-panel-v151", legacy],
    ["better-todo-panel-v153", legacy],
    ["better-todo-panel-v154", legacy],
    ["better-todo-panel-v155", legacy],
    ["better-todo-panel-v156", legacy],
  ]);
  runInNewContext(source, {
    HTMLElement,
    CustomEvent: class {},
    ResizeObserver: class {},
    window: { confirm: () => true },
    customElements: {
      get: (tag) => elements.get(tag),
      define(tag, constructor) {
        assert.ok(!elements.has(tag), `${tag} was already registered`);
        elements.set(tag, constructor);
      },
    },
    ...globals,
  });
  assert.equal(elements.get("better-todo-panel"), legacy);
  assert.equal(elements.get("better-todo-panel-v110"), legacy);
  assert.equal(elements.get("better-todo-panel-v140"), legacy);
  assert.equal(elements.get("better-todo-panel-v150"), legacy);
  assert.equal(elements.get("better-todo-panel-v151"), legacy);
  assert.equal(elements.get("better-todo-panel-v153"), legacy);
  assert.equal(elements.get("better-todo-panel-v154"), legacy);
  assert.equal(elements.get("better-todo-panel-v155"), legacy);
  assert.equal(elements.get("better-todo-panel-v156"), legacy);
  assert.ok(elements.has("better-todo-panel-v1710"));
  return elements;
}

test("only Better ToDo task lists offer assignment, even without state attributes", () => {
  const elements = loadPanel();
  const list = new (elements.get("better-todo-task-list-v1710"))();
  list.hass = {
    states: { "todo.home": { attributes: {} } },
    entities: {
      "todo.home": { platform: "better_todo" },
      "todo.shopping": { platform: "better_todo", translation_key: "shopping_list" },
      "todo.external": { platform: "local_todo" },
    },
  };
  list.entityId = "todo.home";
  assert.equal(list._supportsAssignment, true);
  list.entityId = "todo.shopping";
  assert.equal(list._supportsAssignment, false);
  list.entityId = "todo.external";
  assert.equal(list._supportsAssignment, false);
});

test("external integrations move between accordions as explicit links change", async () => {
  const Panel = loadPanel().get("better-todo-panel-v1710");
  const panel = new Panel();
  const dialogs = new Set();
  const requests = [];
  const caldav = {
    id: "caldav-tasks", integration: "caldav", name: "Recordatorios", kind: null,
    can_link: true, can_import: true, links: [],
  };
  const inventory = {
    detected: ["bring", "caldav"],
    catalog: [{ integration: "alexa_devices", internal: true }],
    local_lists: [{ id: "todo.home", name: "Casa", shopping: false }],
    external_lists: [caldav, {
      id: "bring", integration: "bring", name: "Supermercado", can_link: true,
      links: [{ local_id: "todo.shopping", local_name: "Compras", mode: "two_way" }],
    }],
  };
  panel.shadowRoot = { querySelector: (name) => ({
    showModal() { dialogs.add(name); },
    close() { dialogs.delete(name); },
  }) };
  panel.hass = {
    user: { is_admin: true },
    states: {},
    entities: {},
    locale: { language: "es" },
    localize: () => "",
    async callWS(message) {
      if (message.type === "better_todo/native_todo_sidebar") return { visible: true };
      requests.push(JSON.parse(JSON.stringify(message)));
      if (message.type === "better_todo/external_integrations") return inventory;
      const change = message.sync_link;
      caldav.links = change.enabled ? [{ local_id: message.entity_id, local_name: "Casa", mode: change.mode }] : [];
    },
  };

  await panel._openPanelSettings();
  await panel._openSettingsSection(panel._openIntegrationSettings);
  assert.ok(dialogs.has(".integration-settings"));
  const contents = () => renderContent(panel._renderIntegrationSettings("Listas externas"));
  const configured = () => contents().split("Detectadas, pendientes de configurar")[0];
  assert.match(configured(), /Bring!/);
  assert.doesNotMatch(configured(), /CalDAV/);
  assert.match(contents(), /Detectadas, pendientes de configurar[\s\S]*CalDAV[\s\S]*Guardar vínculo/);
  assert.match(contents(), /Integraciones por instalar o conectar[\s\S]*Amazon Alexa/);
  assert.match(contents(), /domain=alexa_devices/);
  panel._setIntegrationDraft("alexa_devices", { route: "direct" });
  assert.match(contents(), /domain=better_todo/);
  assert.equal(requests.length, 1);

  await panel._updateExternalLink("caldav", "todo.home", "caldav-tasks", "two_way", true);
  assert.match(configured(), /CalDAV[\s\S]*Recordatorios[\s\S]*Casa/);
  assert.deepEqual(requests[1], {
    type: "better_todo/list_settings", entity_id: "todo.home",
    sync_link: { external_id: "caldav-tasks", mode: "two_way", enabled: true },
  });
  assert.match(contents(), /No hay integraciones pendientes/);

  await panel._updateExternalLink("caldav", "todo.home", "caldav-tasks", "two_way", false);
  assert.doesNotMatch(configured(), /CalDAV/);
  assert.match(contents(), /Detectadas, pendientes de configurar[\s\S]*CalDAV/);
  panel._closeIntegrationSettings();
  assert.ok(!dialogs.has(".integration-settings"));
});

test("admins can change native To-do sidebar visibility from panel settings", async () => {
  const Panel = loadPanel().get("better-todo-panel-v1710");
  const panel = new Panel();
  const requests = [];
  let visible = false;
  let reject = true;
  panel.shadowRoot = { querySelector: () => ({ showModal() {} }) };
  panel.hass = {
    user: { is_admin: false },
    locale: { language: "es" },
    localize: () => "",
    async callWS(message) {
      requests.push({ ...message });
      if (typeof message.visible === "boolean") {
        if (reject) throw new Error("Could not save");
        visible = message.visible;
      }
      return { visible };
    },
  };

  await panel._openPanelSettings();
  assert.equal(requests.length, 0);
  assert.equal(panel._renderNativeSidebar(), "");
  panel.hass.user.is_admin = true;
  await panel._openPanelSettings();
  assert.match(renderContent(panel._renderNativeSidebar()), /Mostrar el panel nativo de Tareas/);
  assert.equal(panel._nativeSidebar.visible, false);
  await panel._saveNativeSidebar(true);
  assert.equal(panel._nativeSidebar.visible, false);
  assert.match(renderContent(panel._renderNativeSidebar()), /No se pudo guardar/);
  reject = false;
  await panel._saveNativeSidebar(true);
  assert.equal(panel._nativeSidebar.visible, true);
  assert.deepEqual(requests.at(-1), { type: "better_todo/native_todo_sidebar", visible: true });
});

test("suggestions appear below shopping progress and use separate actions", async () => {
  const elements = loadPanel();
  const list = new (elements.get("better-todo-shopping-list-v1710"))();
  const suggestion = { id: "leche:2026-12-02", summary: "Leche", quantity: "2", unit: "L" };
  const calls = [];
  list.entityId = "todo.shopping";
  list._items = [{ uid: "orange", summary: "Naranja", status: "needs_action" }];
  list.hass = {
    locale: { language: "es" },
    localize: () => "",
    states: { "todo.shopping": { entity_id: "todo.shopping", state: "1", attributes: {
      task_details: { orange: { category: "produce" } }, shopping_suggestions: [suggestion],
    } } },
    async callService(domain, service, data) {
      calls.push([domain, service, JSON.parse(JSON.stringify(data))]);
    },
  };
  list._fetchItems = async () => {};
  list._loading = false;
  const content = renderContent(list.render());
  assert.match(content, /class="board-progress"[\s\S]*Sugerencias[\s\S]*Naranja/);
  assert.match(content, /Leche[\s\S]*class="suggestion-accept"[^>]*Añadir a la lista de la compra: Leche[\s\S]*Descartar sugerencia: Leche/);
  assert.doesNotMatch(content.split('class="suggestion-dismissal"')[0].split("Sugerencias")[1], /role="checkbox"/);
  let dialogOpen = false;
  list.shadowRoot = { querySelector: () => ({
    showModal() { dialogOpen = true; },
    close() { dialogOpen = false; },
  }) };
  await list._openSuggestionDismissal(suggestion);
  assert.equal(dialogOpen, true);
  assert.match(renderContent(list._renderSuggestionDismissal()), /Leche[\s\S]*solo para este ciclo/);
  assert.deepEqual(calls, []);
  list._closeSuggestionDismissal();
  assert.equal(dialogOpen, false);
  assert.deepEqual(calls, []);
  await list._openSuggestionDismissal(suggestion);
  await list._confirmSuggestionDismissal({ preventDefault() {} });
  assert.equal(dialogOpen, false);
  await list._resolveSuggestion(suggestion, true);
  for (const [index, accept] of [false, true].entries()) {
    assert.deepEqual(calls[index], ["better_todo", "resolve_shopping_suggestion", {
      entity_id: "todo.shopping", suggestion_id: suggestion.id, accept,
    }]);
  }
});

test("shopping categories pack under the shortest column and return to normal flow on phones", () => {
  let columnCount = 4;
  const elements = loadPanel({
    getComputedStyle: () => ({
      getPropertyValue: (name) => name === "--category-columns" ? String(columnCount) : "",
      rowGap: "12px",
    }),
  });
  const list = new (elements.get("better-todo-shopping-list-v1710"))();
  let currentLayout = null;
  const layoutProperties = new Map();
  const cards = [100, 260, 180, 120, 50, 60].map((height) => {
    const properties = new Map();
    return {
      properties,
      style: { setProperty: (name, value) => properties.set(name, value) },
      getBoundingClientRect: () => {
        assert.ok(currentLayout === null || currentLayout === String(columnCount));
        return { height };
      },
    };
  });
  list._categoryGrid = {
    children: cards,
    getAttribute: () => currentLayout,
    removeAttribute: () => { currentLayout = null; },
    setAttribute: (name, value) => { currentLayout = value; },
    style: {
      setProperty: (name, value) => layoutProperties.set(name, value),
      removeProperty: (name) => layoutProperties.delete(name),
    },
  };

  list._layoutCategories();
  assert.deepEqual(cards.map((card) => card.properties.get("--masonry-column")), ["1", "2", "3", "4", "1", "4"]);
  assert.deepEqual(cards.map((card) => card.properties.get("--masonry-top")), ["0px", "0px", "0px", "0px", "112px", "132px"]);
  assert.equal(layoutProperties.get("--masonry-height"), "260px");

  columnCount = 2;
  list._layoutCategories();
  assert.equal(currentLayout, "2");
  assert.equal(cards[2].properties.get("--masonry-top"), "112px");

  columnCount = 1;
  list._layoutCategories();
  assert.equal(currentLayout, null);
  assert.equal(layoutProperties.has("--masonry-height"), false);
});

test("completed tasks and purchases remain visible until their grace period ends", () => {
  const start = Date.parse("2026-12-15T12:00:00Z");
  let now = start + 60_000;
  let nextDelay;
  class Clock extends Date { static now() { return now; } }
  const elements = loadPanel({
    Date: Clock,
    document: { hidden: false },
    setTimeout: (_callback, delay) => { nextDelay = delay; },
    clearTimeout: () => {},
  });
  const panel = new (elements.get("better-todo-panel-v1710"))();
  assert.equal(panel._completionPreferences.minutes, 10);
  assert.equal(panel._completionPreferences.enabled, true);

  const task = new (elements.get("better-todo-task-list-v1710"))();
  const shopping = new (elements.get("better-todo-shopping-list-v1710"))();
  for (const [list, id] of [[task, "todo.house"], [shopping, "todo.shopping"]]) {
    list.hass = {
      localize: () => "",
      entities: { [id]: { platform: "better_todo" } },
      states: { [id]: { entity_id: id, state: "0", attributes: {} } },
    };
    list.entityId = id;
    list._loading = false;
    list.hideCompleted = true;
    list.isConnected = true;
    list.completionPreferences = panel._completionPreferences;
    list._items = [{ uid: "done", summary: "Recently marked", status: "completed", completed: new Date(start).toISOString() }];
    assert.match(renderContent(list.render()), /Recently marked/);
    if (list === task) list._scheduleDeadlineRefresh();
    else list._scheduleCompletionRefresh();
    assert.equal(nextDelay, 9 * 60_000);
  }

  now = start + 10 * 60_000;
  for (const list of [task, shopping]) {
    assert.doesNotMatch(renderContent(list.render()), /Recently marked/);
    list.completionPreferences = { enabled: true, minutes: 15 };
    assert.match(renderContent(list.render()), /Recently marked/);
    list.completionPreferences = { enabled: false, minutes: 15 };
    assert.doesNotMatch(renderContent(list.render()), /Recently marked/);
    list.hideCompleted = false;
    assert.match(renderContent(list.render()), /Recently marked/);
  }
});

test("shopping forms offer imperial units and preserve the selected volume system", async () => {
  const List = loadPanel().get("better-todo-shopping-list-v1710");
  const list = new List();
  const calls = [];
  list.entityId = "todo.shopping";
  list.hass = { locale: { language: "en" }, localize: () => "",
    callService: async (...args) => calls.push(args) };
  list._fetchItems = async () => {};
  const form = renderContent(list._renderAddDialog({ product: "Product", quantity: "Quantity", unit: "Unit" }, new Map()));
  for (const unit of ["oz", "lb", "st", "fl oz", "pt", "qt", "gal", "US gal", "imp gal", "in", "ft", "yd"]) {
    assert.ok(form.includes(`>${unit}</option>`), `Missing unit ${unit}`);
  }
  const fields = { summary: "Milk", quantity: "1", unit: "imp gal", category: "", notes: "" };
  await list._addItem({ preventDefault() {}, currentTarget: { elements: {
    namedItem: (name) => ({ value: fields[name] }),
  } } });
  assert.equal(calls[0][2].description, "[quantity:1] [unit:imp gal]");
  list._editItem({ uid: "milk", summary: "Milk" }, { quantity_value: "1", unit: "US fl oz" });
  assert.equal(list._editDraft.unit, "US fl oz");
});

test("habitual amount suggestions describe an edit and resolve without adding a product", async () => {
  const List = loadPanel().get("better-todo-shopping-list-v1710");
  const list = new List();
  const calls = [];
  list.entityId = "todo.shopping";
  list.hass = { locale: { language: "es" }, localize: () => "",
    callService: async (...args) => calls.push(args),
  };
  list._fetchItems = async () => {};
  const suggestion = { id: "edit:imported:token", uid: "imported", summary: "Uno al día",
    quantity: "2", unit: "u", current_quantity: "1", current_unit: "u" };
  const rendered = renderContent(list._renderSuggestions([suggestion], false, true));
  assert.match(rendered, /Cantidades habituales/);
  assert.match(rendered, /1 u →/);
  assert.match(rendered, /\(2 u\)/);
  assert.match(rendered, /Aplicar cantidad habitual/);
  assert.doesNotMatch(rendered, /Añadir a la lista/);
  list._suggestionToDismiss = suggestion;
  assert.match(renderContent(list._renderSuggestionDismissal()), /Conservar la cantidad actual/);
  await list._resolveSuggestion(suggestion, true);
  await list._resolveSuggestion(suggestion, false);
  assert.equal(calls.length, 2);
  for (const [domain, service, data] of calls) {
    assert.equal(domain, "better_todo");
    assert.equal(service, "resolve_shopping_suggestion");
    assert.equal(data.suggestion_id, suggestion.id);
  }
});

test("shopping category completion filters, inserts hyphenated tags, and handles keyboard selection", () => {
  const List = loadPanel().get("better-todo-shopping-list-v1710");
  const list = new List();
  list.entityId = "todo.shopping";
  list.hass = {
    locale: { language: "es" },
    states: { "todo.shopping": { attributes: {
      shopping_categories: ["produce", "bakery", "Feria local"],
      shopping_category_labels: { produce: "Verdulería" },
    } } },
  };
  const input = {
    value: "manzanas 2 kg @verd", selectionStart: 22,
    closest: () => null, setAttribute() {}, removeAttribute() {}, focus() {},
    setSelectionRange(start) { this.selectionStart = start; },
  };
  input.selectionStart = input.value.length;
  list._completeCategory({ currentTarget: input });
  assert.equal(list._categoryCompletion.options.length, 1);
  assert.equal(list._categoryCompletion.options[0].id, "produce");
  assert.match(renderContent(list._renderCategoryCompletion("quick")), /role="listbox"/);
  let prevented = false;
  list._categoryKeydown({ key: "Enter", preventDefault() { prevented = true; }, stopPropagation() {} });
  assert.equal(prevented, true);
  assert.equal(input.value, "manzanas 2 kg @verduleria ");
  assert.equal(list._categoryCompletion, null);

  input.value = "pan @";
  input.selectionStart = input.value.length;
  list._completeCategory({ currentTarget: input });
  list._categoryKeydown({ key: "ArrowDown", preventDefault() {} });
  assert.equal(list._categoryCompletion.index, 1);
  list._chooseCategory(2);
  assert.equal(input.value, "pan @feria-local ");
  assert.equal(list._categoryTag("Frutas y verduras"), "frutas-y-verduras");
  input.value = "pan @feria-lo";
  input.selectionStart = input.value.length;
  list._completeCategory({ currentTarget: input });
  assert.equal(list._categoryCompletion.options[0].id, "Feria local");
  list._closeCategoryCompletion();
  for (const value of ["pan // @feria", "pan @inexistente"]) {
    input.value = value;
    input.selectionStart = value.length;
    list._completeCategory({ currentTarget: input });
    assert.equal(list._categoryCompletion, null);
  }
  input.value = 'pan @"Feria lo';
  input.selectionStart = input.value.length;
  input.closest = () => ({});
  list._completeCategory({ currentTarget: input });
  assert.equal(list._categoryCompletion.context, "dialog");
  list._categoryKeydown({ key: "Escape", preventDefault() {}, stopPropagation() {} });
  assert.equal(list._categoryCompletion, null);
});

test("quick entry submits tags from below progress and keeps the text on failure", async () => {
  const elements = loadPanel();
  for (const [kind, label, summary] of [
    ["task", "Nueva tarea", "Preparar informe !1 +Ana *mañana @Casa // Adjuntar PDF"],
    ["shopping", "Añadir producto", "Leche #2 // Sin lactosa"],
  ]) {
    const List = elements.get(`better-todo-${kind}-list-v1710`);
    const list = new List();
    const id = `todo.${kind}`;
    const calls = [];
    let reject = true;
    let fetched = 0;
    list.entityId = id;
    list._loading = false;
    list.hass = {
      locale: { language: "es" },
      localize: () => "",
      entities: { [id]: { platform: "better_todo" } },
      states: { [id]: { entity_id: id, state: "0", attributes: {} } },
      async callService(domain, service, data) {
        calls.push([domain, service, { ...data }]);
        if (reject) throw new Error("Error al guardar");
      },
    };
    list._fetchItems = async () => { fetched++; };

    const template = list.render();
    const rendered = renderContent(template);
    assert.ok(!rendered.split('class="board-progress"')[0].includes(label));
    assert.match(rendered, /class="board-progress"[\s\S]*<form class="quick-entry"/);
    const form = template.values.find((value) => value?.strings?.[0].includes('<form class="quick-entry"'));
    assert.ok(form);
    assert.match(renderContent(form), /type="button"[^>]+aria-haspopup="dialog"/);
    const help = form.values.find((value) => value?.strings?.[0].includes('class="quick-tag-help"'));
    assert.match(renderContent(help), /aria-label=Ayuda de tags rápidos\s+aria-controls=quick-entry-help aria-expanded="false"/);
    assert.match(renderContent(help), kind === "task"
      ? /hidden>Natural: mañana a las 21:00/
      : /hidden>Natural: aceitunas 250 g/);
    const handler = (name) => help.values[help.strings.findIndex((part) => part.endsWith(`@${name}=`))];
    const popup = { hidden: true };
    const helpButton = {
      nextElementSibling: popup,
      setAttribute(name, value) { this[name] = value; },
    };
    const hover = { currentTarget: { firstElementChild: helpButton }, pointerType: "mouse" };
    handler("pointerenter")(hover);
    assert.equal(popup.hidden, false);
    assert.equal(helpButton["aria-expanded"], "true");
    handler("pointerleave")(hover);
    assert.equal(popup.hidden, true);
    handler("pointerenter")({ ...hover, pointerType: "touch" });
    assert.equal(popup.hidden, true);
    handler("click")({ currentTarget: helpButton });
    assert.equal(popup.hidden, false);
    handler("keydown")({
      currentTarget: helpButton, key: "Escape", preventDefault() {}, stopPropagation() {},
    });
    assert.equal(popup.hidden, true);
    assert.equal(helpButton["aria-expanded"], "false");
    let opened = false;
    list[kind === "task" ? "openCreate" : "_showAdd"] = () => { opened = true; };
    form.values[form.strings.findLastIndex((part) => part.endsWith("@click="))]();
    assert.ok(opened);

    const input = { value: ` ${summary} ` };
    const event = {
      preventDefault() {},
      currentTarget: { elements: { namedItem: () => input } },
    };
    const submit = form.values[0];
    await submit(event);
    assert.equal(input.value, ` ${summary} `);
    assert.match(renderContent(list.render()), /role="alert">Error al guardar/);
    reject = false;
    await Promise.all([submit(event), submit(event)]);
    assert.equal(input.value, "");
    assert.equal(fetched, 1);
    assert.doesNotMatch(renderContent(list.render()), /Error al guardar/);
    assert.deepEqual(calls, Array(2).fill(["todo", "add_item", { entity_id: id, item: summary }]));
  }
});

test("shopping products include a quantity and only occupied categories are shown", async () => {
  const elements = loadPanel();
  const list = new (elements.get("better-todo-shopping-list-v1710"))();
  const categoryStyles = list.constructor.styles.map((style) => style.cssText).join("\n");
  assert.match(categoryStyles, /\.shopping-create input\[name="quantity"\]\s*\{[^}]*max-inline-size: 6rem/);
  assert.match(categoryStyles, /container: shopping-list \/ inline-size/);
  assert.match(categoryStyles, /grid-template-columns: repeat\(var\(--shopping-column-limit, var\(--category-columns\)\), minmax\(0, 1fr\)\)/);
  const breakpoints = [...categoryStyles.matchAll(
    /@container shopping-list \(min-width: (\d+)px\)\s*\{\s*\.shopping-categories\s*\{\s*--category-columns: (\d+)/g,
  )].map(([, width, columns]) => [Number(width), Number(columns)]);
  assert.deepEqual(breakpoints, [[400, 2], [620, 3], [840, 4]]);
  const calls = [];
  list.entityId = "todo.shopping";
  list._loading = false;
  list._items = [
    { uid: "apple", summary: "Manzanas (2)", status: "needs_action" },
    { uid: "mystery", summary: "Producto especial", status: "needs_action" },
  ];
  list.hass = {
    locale: { language: "es" },
    localize: () => "",
    states: { "todo.shopping": {
      entity_id: "todo.shopping", state: "2", attributes: {
        friendly_name: "Lista de la compra",
        shopping_categories: ["produce", "bakery", "other", "Feria local"],
        task_details: {
          apple: { summary: "Manzanas", category: "produce", quantity: "2 kg", quantity_value: "2", unit: "kg" },
          mystery: { category: "other", quantity: "1", quantity_value: "1" },
        },
      },
    } },
    async callService(domain, service, data) {
      calls.push([domain, service, JSON.parse(JSON.stringify(data))]);
    },
    async callWS() { return { items: [] }; },
  };

  const content = renderContent(list.render());
  assert.match(content, /Frutas y verduras/);
  assert.match(content, /Editar categorías/);
  assert.match(content, /Otros/);
  const contents = content.split("</dialog>").at(-1);
  assert.doesNotMatch(contents, /Panadería/);
  assert.match(content, /Manzanas <small>\(2\) kg<\/small><\/button>/);
  assert.match(content, /Producto especial <small>\(1\)<\/small><\/button>/);
  assert.doesNotMatch(contents, /Feria local/);
  assert.match(content, /<dialog class="shopping-create"[\s\S]*Producto[\s\S]*Cantidad/);
  assert.match(content, /\.draggable=/);

  list._drag.start(dragEvent("bakery"), list._items[0], false);
  assert.match(renderContent(list.render()), /Panadería/);
  list._drag.reset();

  list._editItem(list._items[1], { category: "other", quantity_value: "1" });
  assert.equal(list._editDraft.unit, "");
  list._editItem(list._items[0], list.hass.states[list.entityId].attributes.task_details.apple);
  assert.equal(list._editDraft.quantity, "2");
  assert.equal(list._editDraft.unit, "kg");
  const editor = renderContent(list.render());
  assert.match(editor, /Frutas y verduras[\s\S]*Panadería[\s\S]*Otros/);
  assert.match(editor, /Feria local<\/option>/);
  assert.match(editor, /Unidad \(opcional\)/);
  assert.match(editor, /class="board-button delete-item"/);
  list._editDraft = { summary: "Manzanas verdes", quantity: "3", unit: "", category: "Feria local" };
  await list._saveEdit({ preventDefault() {} }, list._items[0]);

  list._items = [{ uid: "apple", summary: "Manzanas", status: "needs_action" }];
  const productDrop = dragEvent("bakery");
  await list._drag.drop(productDrop);
  list._drag.start(productDrop, list._items[0], false);
  list._drag.over(productDrop);
  assert.equal(productDrop.currentTarget.highlighted, true);
  await list._drag.drop(productDrop);
  assert.equal(productDrop.currentTarget.highlighted, false);

  const createFields = { summary: "Manzanas", quantity: "2", unit: "kg", category: "produce", notes: " Verdes " };
  await list._addItem({
    preventDefault() {},
    currentTarget: { elements: { namedItem: (name) => ({
      value: createFields[name],
    }) } },
  });
  list._editingCategories = true;
  list.hass.states[list.entityId].attributes.shopping_category_labels = { produce: "Vegetales frescos" };
  assert.match(renderContent(list.render()), /name="category"/);
  assert.match(renderContent(list.render()), /<option value=produce>Vegetales frescos<\/option>/);
  assert.match(renderContent(list.render()), /Renombrar categoría[\s\S]*Añadir categoría/);
  let reset = false;
  const categoryEvent = (fields) => ({
    preventDefault() {},
    currentTarget: {
      elements: { namedItem: (key) => Object.hasOwn(fields, key) ? { value: fields[key] } : null },
      reset() { reset = true; },
    },
  });
  const labels = new Map([["produce", "Vegetales frescos"]]);
  await list._saveCategory(categoryEvent({ name: "Vegetales frescos" }), labels);
  assert.match(list._actionError, /Ya existe/);
  await list._saveCategory(categoryEvent({ name: "  A granel  " }), labels);
  assert.ok(reset);
  await list._saveCategory(categoryEvent({ category: "produce", name: "Verdulería" }), labels);
  assert.equal(list._editingCategories, true);
  assert.deepEqual(calls, [
    ["todo", "update_item", {
      entity_id: "todo.shopping", item: "apple", rename: "Manzanas verdes",
      description: "[quantity:3] [category:Feria local] [category_mode:manual]",
    }],
    ["todo", "update_item", {
      entity_id: "todo.shopping", item: "apple",
      description: "[quantity:2] [unit:kg] [category:bakery] [category_mode:manual]",
    }],
    ["todo", "add_item", {
      entity_id: "todo.shopping", item: "Manzanas",
      description: "[quantity:2] [unit:kg] [category:produce] [category_mode:manual]\n\nVerdes",
    }],
    ["better_todo", "add_shopping_category", {
      entity_id: "todo.shopping", name: "A granel",
    }],
    ["better_todo", "rename_shopping_category", {
      entity_id: "todo.shopping", category: "produce", name: "Verdulería",
    }],
  ]);
});

function dragEvent(target) {
  const payload = new Map();
  return {
    preventDefault() {},
    currentTarget: {
      dataset: { dropTarget: target },
      hasAttribute() { return false; },
      setAttribute() { this.highlighted = true; },
      removeAttribute() { this.highlighted = false; },
    },
    dataTransfer: {
      setData: (type, value) => payload.set(type, value),
      getData: (type) => payload.get(type),
    },
  };
}

test("task drops assign and unassign by user ID, including empty columns", async () => {
  const elements = loadPanel();
  const list = new (elements.get("better-todo-task-list-v1710"))();
  const task = { uid: "a", summary: "Comprar flores", status: "needs_action" };
  const attributes = { task_assignees: {} };
  const calls = [];
  list.entityId = "todo.home";
  list._items = [task];
  list._loading = false;
  list._users = [{ id: "ana", name: "Ana" }];
  list.hass = {
    locale: { language: "es" },
    localize: () => "",
    states: { "todo.home": { entity_id: list.entityId, state: "1", attributes } },
    entities: { "todo.home": { platform: "better_todo" } },
    async callWS() { return { items: [task] }; },
    async callService(domain, service, data) {
      calls.push([domain, service, JSON.parse(JSON.stringify(data))]);
      attributes.task_assignees = data.user_id ? { a: data.user_id } : {};
    },
  };
  assert.doesNotMatch(renderContent(list.render()), /data-drop-target=ana/);
  const assign = dragEvent("ana");
  list._drag.start(assign, task, false);
  assert.match(renderContent(list.render()), /data-drop-target=ana/);
  await list._drag.drop(assign);

  const same = dragEvent("ana");
  list._drag.start(same, task, false);
  await list._drag.drop(same);

  const clear = dragEvent("");
  list._drag.start(clear, task, false);
  await list._drag.drop(clear);
  assert.deepEqual(calls, [
    ["better_todo", "set_task_assignee", { entity_id: "todo.home", item: "a", user_id: "ana" }],
    ["better_todo", "set_task_assignee", { entity_id: "todo.home", item: "a", user_id: null }],
  ]);
});

test("tasks are ordered by priority and then title inside a due section", () => {
  const elements = loadPanel();
  const list = new (elements.get("better-todo-task-list-v1710"))();
  list.entityId = "todo.home";
  list._loading = false;
  list._items = [
    { uid: "none", summary: "No priority", status: "needs_action" },
    { uid: "low", summary: "Low priority", status: "needs_action" },
    { uid: "high", summary: "High priority", status: "needs_action" },
    { uid: "also-high", summary: "Álpha priority", status: "needs_action" },
  ];
  list._users = [];
  list.hass = {
    locale: { language: "en" },
    config: { time_zone: "UTC" },
    localize: () => "",
    entities: { "todo.home": { platform: "better_todo" } },
    states: { "todo.home": { entity_id: "todo.home", state: "3", attributes: {
      task_assignees: {}, task_priorities: { low: 5, high: 1, "also-high": 1 },
      task_locations: { high: "Oficina central" },
    } } },
  };

  const content = renderContent(list.render());
  assert.match(content, /@Oficina central/);
  assert.ok(content.indexOf("Álpha priority") >= 0);
  assert.ok(content.indexOf("Álpha priority") < content.indexOf("High priority"));
  assert.ok(content.indexOf("High priority") < content.indexOf("Low priority"));
  assert.ok(content.indexOf("Low priority") < content.indexOf("No priority"));
});

test("touch handles drop on the category under the pointer and cancel on capture loss", async () => {
  const elements = loadPanel();
  const list = new (elements.get("better-todo-shopping-list-v1710"))();
  const product = { uid: "a", summary: "Uvas" };
  const moves = [];
  list._moveProductToCategory = (uid, category) => moves.push([uid, category]);
  list._drag.findScrollContainer = () => null;
  const target = dragEvent("produce").currentTarget;
  list.shadowRoot = { elementFromPoint: () => ({ closest: () => target }) };
  let captured;
  const pointer = {
    pointerType: "touch", isPrimary: true, pointerId: 1, clientX: 100, clientY: 200,
    currentTarget: {
      setPointerCapture(id) { captured = id; },
      hasPointerCapture(id) { return captured === id; },
      releasePointerCapture() { captured = undefined; },
    },
  };
  const [, down, move, up, lost] = list._drag.handleFor(product, false).values;
  down(pointer);
  move(pointer);
  assert.equal(target.highlighted, true);
  await up(pointer);
  assert.equal(target.highlighted, false);
  assert.equal(captured, undefined);
  assert.deepEqual(moves, [["a", "produce"]]);

  down(pointer);
  move(pointer);
  captured = undefined;
  lost(pointer);
  assert.equal(target.highlighted, false);
  assert.equal(list._dragging, "");
  await up(pointer);
  assert.equal(moves.length, 1);
});

function renderContent(part) {
  if (Array.isArray(part)) return part.map(renderContent).join("");
  if (!part?.strings) return typeof part === "string" || typeof part === "number" ? String(part) : "";
  return part.strings.reduce((text, fragment, index) =>
    text + fragment + renderContent(part.values[index]), "");
}

test("deadline sections and list progress use the same local seven-day window", () => {
  let now = Date.parse("2026-11-26T23:59:30-03:00");
  class Clock extends Date {
    static now() { return now; }
  }
  const elements = loadPanel({ Date: Clock });
  const list = new (elements.get("better-todo-task-list-v1710"))();
  list.entityId = "todo.home";
  list.hass = {
    locale: { language: "es", time_zone: "server" },
    localize: () => "",
    config: { time_zone: "America/Santiago" },
    states: { "todo.home": { entity_id: "todo.home", attributes: { task_assignees: { upcoming: "ana" } } } },
  };
  const task = (uid, due, status = "needs_action") => ({ uid, summary: uid, due, status });
  const dueToday = task("DateOnlyToday", "2026-11-26");
  list._items = [
    task("NoDue"), task("InvalidDue", "2026-02-30"),
    task("OverdueTimed", "2026-11-27T02:59:00Z"),
    task("ExactDeadline", "2026-11-27T02:59:30Z"),
    dueToday, task("upcoming", "2026-12-03"),
    task("DayEight", "2026-12-04"),
    task("OldCompleted", "2026-01-01", "completed"),
    task("CompletedEarly", "2026-12-04", "completed"),
  ];
  list._users = [{ id: "ana", name: "Ana" }];
  list._loading = false;
  const content = renderContent(list.render());
  assert.match(content, /1 de 7 completadas/);
  assert.match(content, /<strong>14%<\/strong>/);
  const sections = new Map([...content.matchAll(/data-due-status=(\w+)>([\s\S]*?)<\/ul>/g)]
    .map(([, key, rows]) => [key, rows]));
  for (const [category, item] of [
    ["overdue", "OverdueTimed"], ["overdue", "ExactDeadline"],
    ["today", "DateOnlyToday"], ["soon", "upcoming"],
    ["scheduled", "DayEight"], ["pending", "NoDue"], ["pending", "InvalidDue"],
  ]) {
    assert.ok(sections.get(category)?.includes(item), `${item} belongs in ${category}`);
  }
  assert.match(content, /Vencen hoy/);
  assert.match(content, /Próximas a vencer/);
  assert.ok(content.indexOf("OldCompleted") < content.lastIndexOf("Ana"));
  assert.ok(content.lastIndexOf("upcoming") > content.lastIndexOf("Ana"));
  list.hideCompleted = true;
  const hidden = renderContent(list.render());
  assert.doesNotMatch(hidden, /OldCompleted|CompletedEarly/);
  assert.match(hidden, /1 de 7 completadas/);

  now += 30_000;
  const rolled = renderContent(list.render());
  assert.match(rolled, /2 de 9 completadas/);
  assert.match(rolled, /<strong>22%<\/strong>/);
  assert.match(rolled, /data-due-status=overdue[\s\S]*DateOnlyToday/);
  assert.doesNotMatch(rolled, /data-due-status=today/);

  list._items = [task("ScheduledOnly", "2026-12-05")];
  const emptyProgress = renderContent(list.render());
  assert.match(emptyProgress, /0 de 0 completadas/);
  assert.match(emptyProgress, /<strong>0%<\/strong>/);
});

test("the visible board refresh timer targets an exact upcoming deadline", () => {
  const now = Date.parse("2026-11-26T12:00:02Z");
  const delays = [];
  class Clock extends Date {
    static now() { return now; }
  }
  const elements = loadPanel({
    Date: Clock, document: { hidden: false },
    clearTimeout() {},
    setTimeout(callback, delay) { delays.push(delay); },
  });
  const list = new (elements.get("better-todo-task-list-v1710"))();
  list.isConnected = true;
  list.entityId = "todo.home";
  list.hass = { states: { "todo.home": { attributes: { task_assignees: {} } } } };
  list._items = [{ due: "2026-11-26T12:00:15Z" }];
  list._scheduleDeadlineRefresh();
  assert.deepEqual(delays, [13_000]);

  list._items = [{ due: "2026-12-04", status: "completed" }];
  list._scheduleDeadlineRefresh();
  assert.deepEqual(delays, [13_000, 58_000]);
});

test("create, reassign and clear an assignee with the appropriate service", async () => {
  const elements = loadPanel();
  const dialog = new (elements.get("better-todo-task-dialog-v1710"))();
  const calls = [];
  dialog.entityId = "todo.home";
  dialog.supportsAssignment = true;
  dialog.hass = {
    async callService(domain, service, data) {
      calls.push([domain, service, { ...data }]);
    },
  };

  dialog.openCreate();
  assert.equal(dialog._assignee, "");
  dialog._summary = "First task";
  dialog._assignee = "ana";
  await dialog._save();
  assert.deepEqual(calls.shift(), ["better_todo", "add_assigned_task", {
    entity_id: "todo.home", summary: "First task", description: "", user_id: "ana",
  }]);

  dialog.openCreate();
  dialog._summary = "Report @Office // Bring papers";
  dialog._priority = "2";
  dialog._preset = "daily";
  await dialog._save();
  const [domain, service, payload] = calls.shift();
  assert.equal(domain, "better_todo");
  assert.equal(service, "add_assigned_task");
  assert.equal(payload.summary, "!2 Report @Office // Bring papers");
  assert.match(payload.rrule, /FREQ=DAILY/);
  assert.equal(payload.user_id, undefined);

  const item = {
    uid: "existing", summary: "Existing task",
    due: "2026-11-25T09:30:33-03:00", description: "Notes",
  };
  dialog.openEdit(item, "FREQ=WEEKLY", "ana");
  dialog._assignee = "mateo";
  await dialog._save();
  dialog.openEdit(item, "FREQ=WEEKLY", "mateo");
  dialog._assignee = "";
  await dialog._save();
  assert.deepEqual(calls, [
    ["better_todo", "set_task_assignee", { entity_id: "todo.home", item: "existing", user_id: "mateo" }],
    ["better_todo", "set_task_assignee", { entity_id: "todo.home", item: "existing", user_id: null }],
  ]);
});

test("shopping row deletes directly and preserves the editor of another product", async () => {
  const elements = loadPanel();
  const list = new (elements.get("better-todo-shopping-list-v1710"))();
  const item = { uid: "milk", summary: "Milk", status: "needs_action" };
  const other = { uid: "bread", summary: "Bread", status: "needs_action" };
  const calls = [];
  list.entityId = "todo.shopping";
  list._items = [item, other];
  list._editItem(other, {});
  list.hass = {
    states: { "todo.shopping": { entity_id: "todo.shopping", state: "2", attributes: {} } },
    localize: (key) => key === "ui.common.delete" ? "Eliminar" : "",
    async callService(domain, service, data) {
      calls.push([domain, service, JSON.parse(JSON.stringify(data))]);
    },
  };
  list._fetchItems = async () => { list._items = [other]; };
  const view = list.render();
  assert.match(renderContent(view), /Milk[\s\S]*<button type="button" aria-label=Eliminar title=Eliminar/);

  function removeHandler(part) {
    if (Array.isArray(part)) return part.map(removeHandler).find(Boolean);
    if (!part?.strings) return undefined;
    if (part.strings.some((fragment) => fragment.includes('class="shop-name"'))) {
      return part.values[part.strings.findLastIndex((fragment) => fragment.trim().endsWith("@click="))];
    }
    return part.values.map(removeHandler).find(Boolean);
  }
  await removeHandler(view)();
  assert.deepEqual(calls, [["todo", "remove_item", { entity_id: "todo.shopping", item: "milk" }]]);
  assert.doesNotMatch(renderContent(list.render()), /Milk/);
  assert.equal(list._editingUid, "bread");
});

test("editors delete by item ID and stay open if the service fails", async () => {
  let confirmDelete = false;
  const prompts = [];
  const elements = loadPanel({
    window: { confirm(message) { prompts.push(message); return confirmDelete; } },
  });
  const task = new (elements.get("better-todo-task-dialog-v1710"))();
  const shopping = new (elements.get("better-todo-shopping-list-v1710"))();
  const item = { uid: "item-id", summary: "Milk" };
  const calls = [];
  let fail = true;
  const hass = {
    locale: { language: "en" },
    localize: () => "",
    async callService(domain, service, data) {
      calls.push([domain, service, JSON.parse(JSON.stringify(data))]);
      if (fail) throw new Error("Delete failed");
    },
  };
  task.hass = shopping.hass = hass;
  task.entityId = "todo.tasks";
  shopping.entityId = "todo.shopping";
  shopping._fetchItems = async () => {};

  task.openCreate();
  assert.doesNotMatch(renderContent(task.render()), /btn-delete/);
  task.openEdit(item, "");
  assert.match(renderContent(task.render()), /btn-delete[\s\S]*Delete/);
  shopping._editItem(item, {});

  const taskList = new (elements.get("better-todo-task-list-v1710"))();
  taskList.hass = hass;
  await taskList._deleteTask(item);
  await task._remove();
  await shopping._deleteItem(item);
  assert.deepEqual(calls, []);
  assert.equal(prompts.length, 3);
  assert.ok(prompts.every((message) => message.includes("Milk")));
  confirmDelete = true;

  await task._remove();
  await shopping._deleteItem(item);
  assert.equal(task._error, "Delete failed");
  assert.equal(shopping._actionError, "Delete failed");
  assert.equal(task._open, true);
  assert.equal(shopping._editingUid, item.uid);

  fail = false;
  await task._remove();
  await shopping._deleteItem(item);
  assert.equal(task._open, false);
  assert.equal(shopping._editingUid, "");
  const requests = [
    ["todo", "remove_item", { entity_id: "todo.tasks", item: "item-id" }],
    ["todo", "remove_item", { entity_id: "todo.shopping", item: "item-id" }],
  ];
  assert.deepEqual(calls, [...requests, ...requests]);
});

test("administrators can edit Better ToDo list settings and retry a failed save", async () => {
  const elements = loadPanel();
  const panel = new (elements.get("better-todo-panel-v1710"))();
  const calls = [];
  let open = false;
  let fail = true;
  const dialog = { showModal() { open = true; }, close() { open = false; } };
  panel.shadowRoot = { querySelector: (selector) => selector === ".list-settings" ? dialog : null };
  panel._selectedEntityId = "todo.home";
  panel.hass = {
    user: { is_admin: false },
    entities: { "todo.home": { platform: "better_todo" } },
    localize: () => "",
    async callWS(message) {
      calls.push(JSON.parse(JSON.stringify(message)));
      if (!message.settings) return { name: "Home", cleanup_enabled: true, retention_months: 4 };
      if (fail) throw new Error("Update failed");
    },
  };

  await panel._openListSettings();
  assert.equal(calls.length, 0);
  panel.hass.user.is_admin = true;
  panel._selectedEntityId = "todo.external";
  await panel._openListSettings();
  assert.equal(calls.length, 0);

  panel._selectedEntityId = "todo.home";
  await panel._openListSettings();
  assert.equal(open, true);
  assert.match(renderContent(panel._renderListSettings()), /Custom period/);
  assert.match(renderContent(panel._renderListSettings()), /Calendar months/);
  assert.match(renderContent(panel._renderListSettings()), /Two-way sync[\s\S]*No compatible external lists/);
  const original = panel._listSettings.original;
  panel._listSettings.original = { ...original, external_lists: [
    { id: "alexa", name: "Alexa tasks", entity_id: "todo.alexa", can_link: false, link_blocked: "in_use" },
  ] };
  assert.match(renderContent(panel._renderListSettings()), /Alexa tasks[\s\S]*Already used by another list/);
  panel._listSettings.original = original;
  panel._listSettings = { ...panel._listSettings, name: " Household ", custom: false };
  const event = { preventDefault() {} };
  await panel._saveListSettings(event);
  assert.equal(open, true);
  assert.match(renderContent(panel._renderListSettings()), /Could not save list settings/);

  fail = false;
  await panel._saveListSettings(event);
  const update = {
    type: "better_todo/list_settings", entity_id: "todo.home",
    settings: { name: "Household", retention_months: 1 },
  };
  assert.deepEqual(calls.slice(-2), [update, update]);
  assert.equal(open, false);
  assert.equal(panel._listSettings, null);
});

test("custom retention starts in weeks and can return to the one-month default", async () => {
  const Panel = loadPanel().get("better-todo-panel-v1710");
  const panel = new Panel();
  const calls = [];
  let saved = { name: "Home", cleanup_enabled: true, retention_months: 1 };
  panel.shadowRoot = { querySelector: (selector) => selector === ".list-settings"
    ? { showModal() {}, close() {} } : null };
  panel._selectedEntityId = "todo.home";
  panel.hass = {
    user: { is_admin: true }, entities: { "todo.home": { platform: "better_todo" } }, localize: () => "",
    async callWS(message) {
      calls.push(message);
      if (!message.settings) return saved;
    },
  };
  await panel._openListSettings();
  assert.equal(panel._listSettings.custom, false);
  assert.equal(panel._listSettings.period, 1);
  function findTemplate(value, text) {
    if (value?.strings?.some((part) => part.includes(text))) return value;
    for (const child of value?.values || []) {
      const found = findTemplate(child, text);
      if (found) return found;
    }
    return null;
  }
  const template = findTemplate(panel._renderListSettings(), 'id="better-todo-list-retention"');
  const change = template.values[template.strings.findIndex((part) => part.endsWith("@change="))];
  change({ target: { value: "custom" } });
  assert.equal(panel._listSettings.unit, "weeks");
  assert.match(renderContent(panel._renderListSettings()), /value="weeks">Weeks/);
  panel._listSettings = { ...panel._listSettings, period: 2 };
  await panel._saveListSettings({ preventDefault() {} });
  assert.equal(calls.at(-1).settings.retention_weeks, 2);
  assert.equal(calls.at(-1).settings.retention_months, undefined);
  saved = { ...saved, retention_weeks: 2 };
  await panel._openListSettings();
  assert.equal(panel._listSettings.custom, true);
  assert.equal(panel._listSettings.unit, "weeks");
  assert.equal(panel._listSettings.period, 2);
  panel._listSettings = { ...panel._listSettings, period: 0 };
  const count = calls.length;
  await panel._saveListSettings({ preventDefault() {} });
  assert.equal(calls.length, count);
  panel._listSettings = { ...panel._listSettings, custom: false };
  await panel._saveListSettings({ preventDefault() {} });
  assert.equal(calls.at(-1).settings.retention_months, 1);
  assert.equal(calls.at(-1).settings.retention_weeks, undefined);
});

test("panel theme preview is global and only saving persists it", async () => {
  const saved = new Map();
  const elements = loadPanel({
    localStorage: {
      getItem: (key) => saved.get(key) ?? null,
      setItem: (key, value) => saved.set(key, value),
    },
  });
  const Panel = elements.get("better-todo-panel-v1710");
  const panel = new Panel();
  let server = {};
  const requests = [];
  const settingsAPI = async (message) => {
    requests.push(message);
    server = { ...message.legacy, ...server, ...message.changes };
    return server;
  };
  panel.isConnected = true;
  panel.hass = {
    user: { id: "user" },
    callWS: settingsAPI,
    locale: { language: "es-CL" },
    localize: () => "",
    states: {},
    themes: { darkMode: true },
  };
  await panel._loadPanelPreferences().queue;
  let open = false;
  panel.shadowRoot = {
    querySelector: (selector) => selector === ".appearance-dialog" ? {
      showModal() { open = true; },
      close() { open = false; },
    } : null,
  };
  const content = () => renderContent(panel.render());
  assert.match(content(), /<div class="shell " [^>]+data-theme=default\b/);
  for (const label of ["Apariencia", "Predeterminado", "Naranja", "Rojo", "Rosa", "Púrpura",
    "Púrpura profundo", "Índigo", "Azul", "Gris azulado", "Cian", "Verde", "Verde azulado", "Gris",
    "Marrón", "Alto contraste"]) {
    assert.ok(content().includes(label), label);
  }

  await panel._openAppearance();
  assert.equal(open, true);
  panel._themePreview = "teal";
  assert.match(content(), /<div class="shell " [^>]+data-theme=teal\b/);
  assert.equal(requests.length, 1);
  panel._closeAppearance();
  assert.equal(open, false);
  assert.match(content(), /<div class="shell " [^>]+data-theme=default\b/);

  await panel._openAppearance();
  panel._themePreview = "deep-purple";
  await panel._saveAppearance({ preventDefault() {} });
  assert.equal(open, false);
  for (const entityId of ["todo.home", "todo.work"]) {
    panel._setSelectedEntity(entityId);
    assert.match(content(), /<div class="shell " [^>]+data-theme=deep-purple\b/);
  }
  await panel._setCompletionPreferences({ enabled: false, minutes: 20 });
  await panel._toggleCompleted();
  assert.equal(saved.size, 0);
  assert.equal(server.theme, "deep-purple");
  // A stale theme in another browser must not replace the server preference.
  saved.set("better-todo-panel-theme", "forest");
  const anotherBrowser = new Panel();
  anotherBrowser.hass = { ...panel.hass, callWS: settingsAPI };
  await anotherBrowser._loadPanelPreferences().queue;
  assert.equal(anotherBrowser._panelTheme, "deep-purple");
  assert.equal(anotherBrowser._hideCompleted, true);
  assert.equal(anotherBrowser._completionPreferences.enabled, false);
  assert.equal(anotherBrowser._completionPreferences.minutes, 20);

  for (const [oldTheme, newTheme] of [["ocean", "teal"], ["forest", "green"], ["sunset", "orange"]]) {
    server = {};
    saved.set("better-todo-panel-theme", oldTheme);
    const newAccount = new Panel();
    newAccount.hass = { ...panel.hass, callWS: settingsAPI };
    await newAccount._loadPanelPreferences().queue;
    assert.equal(newAccount._panelTheme, newTheme);
  }
});

test("general settings only change visibility and shopping settings configure imports", async () => {
  const saved = new Map();
  const elements = loadPanel({
    localStorage: {
      getItem: (key) => saved.get(key) ?? null,
      setItem: (key, value) => saved.set(key, value),
    },
  });
  const Panel = elements.get("better-todo-panel-v1710");
  const panel = new Panel();
  const calls = [];
  let preferences = {};
  const dialogs = new Set();
  const externalLists = [
    { id: "alexa", entity_id: "todo.alexa", name: "Alexa shopping", can_link: true, can_sync: true, enabled: false },
    { id: "tasks", entity_id: "todo.tasks", name: "Alexa tasks", can_sync: false, enabled: false },
    { id: "bring", entity_id: "todo.bring", name: "Bring shopping", can_sync: true, enabled: true },
  ];
  panel.shadowRoot = { querySelector: (name) => ({
    showModal() { dialogs.add(name); },
    close() { dialogs.delete(name); },
  }) };
  panel.hass = {
    user: { id: "user", is_admin: false },
    localize: () => "",
    entities: {
      "todo.alexa": { platform: "alexa_devices" },
      "todo.tasks": { platform: "alexa_devices" },
    },
    states: {
      "todo.shopping": { entity_id: "todo.shopping", attributes: { better_todo_shopping_list: true } },
      "todo.alexa": { entity_id: "todo.alexa", attributes: { friendly_name: "Alexa shopping" } },
      "todo.tasks": { entity_id: "todo.tasks", attributes: { friendly_name: "Alexa tasks" } },
    },
    async callWS(message) {
      if (message.type === "better_todo/panel_preferences") {
        preferences = { ...message.legacy, ...preferences, ...message.changes };
        return preferences;
      }
      calls.push(JSON.parse(JSON.stringify(message)));
      return {
        name: "Shopping", cleanup_enabled: true, retention_months: 1,
        shared_cleanup: true, sync_targets: ["alexa"], external_lists: externalLists,
      };
    },
  };
  panel._openPanelSettings();
  assert.ok(dialogs.has(".panel-settings"));
  assert.match(renderContent(panel.render()), /External lists/);
  await panel._openSettingsSection(panel._openExternalLists);
  assert.ok(!dialogs.has(".panel-settings"));
  assert.ok(dialogs.has(".external-lists"));
  const content = () => renderContent(panel.render());
  assert.match(content(), /Alexa Devices[\s\S]*Alexa shopping[\s\S]*Show in panel/);
  assert.match(content(), /Alexa tasks[\s\S]*Show in panel/);
  assert.doesNotMatch(content(), /Sync purchases|Sync tasks|Import purchases/);
  panel._changeExternalVisibility("todo.alexa", false);
  panel._changeExternalVisibility("todo.tasks", false);
  await panel._saveExternalLists({ preventDefault() {} });
  assert.deepEqual(calls, []);
  assert.equal(panel._getVisibleLists().map((list) => list.entity_id).join(), "todo.shopping");
  assert.equal(preferences.hidden_lists.length, 2);

  panel.hass.user.is_admin = true;
  panel._selectedEntityId = "todo.shopping";
  await panel._openListSettings();
  let settings = renderContent(panel._renderListSettings());
  assert.match(settings, /Two-way sync[\s\S]*Alexa shopping/);
  assert.match(settings, /Import purchases[\s\S]*Bring shopping/);
  assert.doesNotMatch(settings.split("Import purchases")[1], /Alexa shopping|Alexa tasks/);
  panel._listSettings = { ...panel._listSettings, sources: new Set() };
  await panel._saveListSettings({ preventDefault() {} });
  assert.deepEqual(calls.at(-1).settings, { shopping_sync_sources: [] });
});

test("the sidebar registers the brand mark alongside other custom icons", async () => {
  const iconScript = readFileSync(new URL(
    "../custom_components/better_todo/frontend/better-todo-icon.js", import.meta.url,
  ), "utf8");
  const other = { getIcon: async () => ({ path: "existing" }) };
  const window = { customIcons: { other } };
  runInNewContext(iconScript, { window });
  assert.equal(window.customIcons.other, other);
  const logo = await window.customIcons["better-todo"].getIcon("logo");
  assert.equal(logo.viewBox, "0 0 24 24");
  assert.ok(logo.path.startsWith("M12 1"));
});

// Better To-do custom panel
// LitElement is accessed from HA's already-loaded component registry (no CDN required).
// html/css shims produce objects matching Lit 3's internal TemplateResult and CSSResult
// structures so that the LitElement rendering engine (from HA's bundle) processes them
// correctly.
//
// Registration uses any already-defined HA Lit host (normally the application
// root) rather than depending on the lazily loaded ha-card element. If the app
// root is still being registered, the browser upgrades the panel placeholder as
// soon as that first Lit host becomes available.
(function () {
  function _getLitElementBase() {
    const hosts = ["ha-card", "home-assistant", "hc-main", "ha-panel-lovelace"];
    for (const tag of hosts) {
      let constructor = customElements.get(tag);
      while (constructor && constructor !== HTMLElement) {
        // Lit marks the actual LitElement constructor (not its subclasses) with
        // this own static property. Walking to it avoids inheriting HA mixins
        // from application-root elements during a cold load.
        if (Object.prototype.hasOwnProperty.call(constructor, "_$litElement$")) {
          return constructor;
        }
        constructor = Object.getPrototypeOf(constructor);
      }
    }
    return null;
  }

  function _definePanel() {
    // Keep this release's tags separate from older bundles already registered
    // by Home Assistant in the same browser tab.
    if (customElements.get("better-todo-panel-v1710")) return;

    const LitElement = _getLitElementBase();
    if (!LitElement) return;

    const html = (strings, ...values) => ({ _$litType$: 1, strings, values });

    const css = (strings, ...values) => {
      const cssText = strings.reduce((acc, str, i) => acc + str + (values[i] ?? ""), "");
      let _styleSheet;
      // Provide a lazy `styleSheet` getter so Lit 3's `adoptStyles` can use the
      // Constructable StyleSheets path (`adoptedStyleSheets`) in modern browsers.
      // Without this getter, `adoptStyles` receives `undefined` for every entry
      // and the `adoptedStyleSheets = [undefined]` assignment throws a TypeError,
      // which prevents the shadow root from being created and leaves the panel blank.
      return {
        cssText,
        _$cssResult$: true,
        get styleSheet() {
          if (_styleSheet === undefined) {
            _styleSheet = new CSSStyleSheet();
            _styleSheet.replaceSync(cssText);
          }
          return _styleSheet;
        },
      };
    };

    // Font Awesome Free 6.7.2 Solid, Fonticons, Inc. (CC BY 4.0).
    // Original paths: https://github.com/FortAwesome/Font-Awesome/tree/6.7.2/svgs/solid
    const _icons = {
      outlinedCircleCheck: [24,24,"M12 1a11 11 0 1 1 0 22 11 11 0 0 1 0-22ZM12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18ZM10 14.2l-2.6-2.6L6 13l4 4 8-8-1.4-1.4Z"],
      outlinedCircleX: [24,24,"M12 1a11 11 0 1 1 0 22 11 11 0 0 1 0-22ZM12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18ZM8 9.4 9.4 8l2.6 2.6L14.6 8 16 9.4 13.4 12l2.6 2.6-1.4 1.4-2.6-2.6L9.4 16 8 14.6l2.6-2.6Z"],
      gear: [512,512,"M495.9 166.6c3.2 8.7 .5 18.4-6.4 24.6l-43.3 39.4c1.1 8.3 1.7 16.8 1.7 25.4s-.6 17.1-1.7 25.4l43.3 39.4c6.9 6.2 9.6 15.9 6.4 24.6c-4.4 11.9-9.7 23.3-15.8 34.3l-4.7 8.1c-6.6 11-14 21.4-22.1 31.2c-5.9 7.2-15.7 9.6-24.5 6.8l-55.7-17.7c-13.4 10.3-28.2 18.9-44 25.4l-12.5 57.1c-2 9.1-9 16.3-18.2 17.8c-13.8 2.3-28 3.5-42.5 3.5s-28.7-1.2-42.5-3.5c-9.2-1.5-16.2-8.7-18.2-17.8l-12.5-57.1c-15.8-6.5-30.6-15.1-44-25.4L83.1 425.9c-8.8 2.8-18.6 .3-24.5-6.8c-8.1-9.8-15.5-20.2-22.1-31.2l-4.7-8.1c-6.1-11-11.4-22.4-15.8-34.3c-3.2-8.7-.5-18.4 6.4-24.6l43.3-39.4C64.6 273.1 64 264.6 64 256s.6-17.1 1.7-25.4L22.4 191.2c-6.9-6.2-9.6-15.9-6.4-24.6c4.4-11.9 9.7-23.3 15.8-34.3l4.7-8.1c6.6-11 14-21.4 22.1-31.2c5.9-7.2 15.7-9.6 24.5-6.8l55.7 17.7c13.4-10.3 28.2-18.9 44-25.4l12.5-57.1c2-9.1 9-16.3 18.2-17.8C227.3 1.2 241.5 0 256 0s28.7 1.2 42.5 3.5c9.2 1.5 16.2 8.7 18.2 17.8l12.5 57.1c15.8 6.5 30.6 15.1 44 25.4l55.7-17.7c8.8-2.8 18.6-.3 24.5 6.8c8.1 9.8 15.5 20.2 22.1 31.2l4.7 8.1c6.1 11 11.4 22.4 15.8 34.3zM256 336a80 80 0 1 0 0-160 80 80 0 1 0 0 160z"],
      house: [576,512,"M575.8 255.5c0 18-15 32.1-32 32.1l-32 0 .7 160.2c0 2.7-.2 5.4-.5 8.1l0 16.2c0 22.1-17.9 40-40 40l-16 0c-1.1 0-2.2 0-3.3-.1c-1.4 .1-2.8 .1-4.2 .1L416 512l-24 0c-22.1 0-40-17.9-40-40l0-24 0-64c0-17.7-14.3-32-32-32l-64 0c-17.7 0-32 14.3-32 32l0 64 0 24c0 22.1-17.9 40-40 40l-24 0-31.9 0c-1.5 0-3-.1-4.5-.2c-1.2 .1-2.4 .2-3.6 .2l-16 0c-22.1 0-40-17.9-40-40l0-112c0-.9 0-1.9 .1-2.8l0-69.7-32 0c-18 0-32-14-32-32.1c0-9 3-17 10-24L266.4 8c7-7 15-8 22-8s15 2 21 7L564.8 231.5c8 7 12 15 11 24z"],
      circleCheck: [512,512,"M256 512A256 256 0 1 0 256 0a256 256 0 1 0 0 512zM369 209L241 337c-9.4 9.4-24.6 9.4-33.9 0l-64-64c-9.4-9.4-9.4-24.6 0-33.9s24.6-9.4 33.9 0l47 47L335 175c9.4-9.4 24.6-9.4 33.9 0s9.4 24.6 0 33.9z"],
      squareCheck: [448,512,"M64 32C28.7 32 0 60.7 0 96L0 416c0 35.3 28.7 64 64 64l320 0c35.3 0 64-28.7 64-64l0-320c0-35.3-28.7-64-64-64L64 32zM337 209L209 337c-9.4 9.4-24.6 9.4-33.9 0l-64-64c-9.4-9.4-9.4-24.6 0-33.9s24.6-9.4 33.9 0l47 47L303 175c9.4-9.4 24.6-9.4 33.9 0s9.4 24.6 0 33.9z"],
      cartShopping: [576,512,"M0 24C0 10.7 10.7 0 24 0L69.5 0c22 0 41.5 12.8 50.6 32l411 0c26.3 0 45.5 25 38.6 50.4l-41 152.3c-8.5 31.4-37 53.3-69.5 53.3l-288.5 0 5.4 28.5c2.2 11.3 12.1 19.5 23.6 19.5L488 336c13.3 0 24 10.7 24 24s-10.7 24-24 24l-288.3 0c-34.6 0-64.3-24.6-70.7-58.5L77.4 54.5c-.7-3.8-4-6.5-7.9-6.5L24 48C10.7 48 0 37.3 0 24zM128 464a48 48 0 1 1 96 0 48 48 0 1 1 -96 0zm336-48a48 48 0 1 1 0 96 48 48 0 1 1 0-96z"],
      layerGroup: [576,512,"M264.5 5.2c14.9-6.9 32.1-6.9 47 0l218.6 101c8.5 3.9 13.9 12.4 13.9 21.8s-5.4 17.9-13.9 21.8l-218.6 101c-14.9 6.9-32.1 6.9-47 0L45.9 149.8C37.4 145.8 32 137.3 32 128s5.4-17.9 13.9-21.8L264.5 5.2zM476.9 209.6l53.2 24.6c8.5 3.9 13.9 12.4 13.9 21.8s-5.4 17.9-13.9 21.8l-218.6 101c-14.9 6.9-32.1 6.9-47 0L45.9 277.8C37.4 273.8 32 265.3 32 256s5.4-17.9 13.9-21.8l53.2-24.6 152 70.2c23.4 10.8 50.4 10.8 73.8 0l152-70.2zm-152 198.2l152-70.2 53.2 24.6c8.5 3.9 13.9 12.4 13.9 21.8s-5.4 17.9-13.9 21.8l-218.6 101c-14.9 6.9-32.1 6.9-47 0L45.9 405.8C37.4 401.8 32 393.3 32 384s5.4-17.9 13.9-21.8l53.2-24.6 152 70.2c23.4 10.8 50.4 10.8 73.8 0z"],
      plus: [448,512,"M256 80c0-17.7-14.3-32-32-32s-32 14.3-32 32l0 144L48 224c-17.7 0-32 14.3-32 32s14.3 32 32 32l144 0 0 144c0 17.7 14.3 32 32 32s32-14.3 32-32l0-144 144 0c17.7 0 32-14.3 32-32s-14.3-32-32-32l-144 0 0-144z"],
      inbox: [512,512,"M121 32C91.6 32 66 52 58.9 80.5L1.9 308.4C.6 313.5 0 318.7 0 323.9L0 416c0 35.3 28.7 64 64 64l384 0c35.3 0 64-28.7 64-64l0-92.1c0-5.2-.6-10.4-1.9-15.5l-57-227.9C446 52 420.4 32 391 32L121 32zm0 64l270 0 48 192-51.2 0c-12.1 0-23.2 6.8-28.6 17.7l-14.3 28.6c-5.4 10.8-16.5 17.7-28.6 17.7l-120.4 0c-12.1 0-23.2-6.8-28.6-17.7l-14.3-28.6c-5.4-10.8-16.5-17.7-28.6-17.7L73 288 121 96z"],
      calendarDays: [448,512,"M128 0c17.7 0 32 14.3 32 32l0 32 128 0 0-32c0-17.7 14.3-32 32-32s32 14.3 32 32l0 32 48 0c26.5 0 48 21.5 48 48l0 48L0 160l0-48C0 85.5 21.5 64 48 64l48 0 0-32c0-17.7 14.3-32 32-32zM0 192l448 0 0 272c0 26.5-21.5 48-48 48L48 512c-26.5 0-48-21.5-48-48L0 192zm64 80l0 32c0 8.8 7.2 16 16 16l32 0c8.8 0 16-7.2 16-16l0-32c0-8.8-7.2-16-16-16l-32 0c-8.8 0-16 7.2-16 16zm128 0l0 32c0 8.8 7.2 16 16 16l32 0c8.8 0 16-7.2 16-16l0-32c0-8.8-7.2-16-16-16l-32 0c-8.8 0-16 7.2-16 16zm144-16c-8.8 0-16 7.2-16 16l0 32c0 8.8 7.2 16 16 16l32 0c8.8 0 16-7.2 16-16l0-32c0-8.8-7.2-16-16-16l-32 0zM64 400l0 32c0 8.8 7.2 16 16 16l32 0c8.8 0 16-7.2 16-16l0-32c0-8.8-7.2-16-16-16l-32 0c-8.8 0-16 7.2-16 16zm144-16c-8.8 0-16 7.2-16 16l0 32c0 8.8 7.2 16 16 16l32 0c8.8 0 16-7.2 16-16l0-32c0-8.8-7.2-16-16-16l-32 0zm112 16l0 32c0 8.8 7.2 16 16 16l32 0c8.8 0 16-7.2 16-16l0-32c0-8.8-7.2-16-16-16l-32 0c-8.8 0-16 7.2-16 16z"],
      repeat: [512,512,"M0 224c0 17.7 14.3 32 32 32s32-14.3 32-32c0-53 43-96 96-96l160 0 0 32c0 12.9 7.8 24.6 19.8 29.6s25.7 2.2 34.9-6.9l64-64c12.5-12.5 12.5-32.8 0-45.3l-64-64c-9.2-9.2-22.9-11.9-34.9-6.9S320 19.1 320 32l0 32L160 64C71.6 64 0 135.6 0 224zm512 64c0-17.7-14.3-32-32-32s-32 14.3-32 32c0 53-43 96-96 96l-160 0 0-32c0-12.9-7.8-24.6-19.8-29.6s-25.7-2.2-34.9 6.9l-64 64c-12.5 12.5-12.5 32.8 0 45.3l64 64c9.2 9.2 22.9 11.9 34.9 6.9s19.8-16.6 19.8-29.6l0-32 160 0c88.4 0 160-71.6 160-160z"],
      eyeSlash: [640,512,"M38.8 5.1C28.4-3.1 13.3-1.2 5.1 9.2S-1.2 34.7 9.2 42.9l592 464c10.4 8.2 25.5 6.3 33.7-4.1s6.3-25.5-4.1-33.7L525.6 386.7c39.6-40.6 66.4-86.1 79.9-118.4c3.3-7.9 3.3-16.7 0-24.6c-14.9-35.7-46.2-87.7-93-131.1C465.5 68.8 400.8 32 320 32c-68.2 0-125 26.3-169.3 60.8L38.8 5.1zM223.1 149.5C248.6 126.2 282.7 112 320 112c79.5 0 144 64.5 144 144c0 24.9-6.3 48.3-17.4 68.7L408 294.5c8.4-19.3 10.6-41.4 4.8-63.3c-11.1-41.5-47.8-69.4-88.6-71.1c-5.8-.2-9.2 6.1-7.4 11.7c2.1 6.4 3.3 13.2 3.3 20.3c0 10.2-2.4 19.8-6.6 28.3l-90.3-70.8zM373 389.9c-16.4 6.5-34.3 10.1-53 10.1c-79.5 0-144-64.5-144-144c0-6.9 .5-13.6 1.4-20.2L83.1 161.5C60.3 191.2 44 220.8 34.5 243.7c-3.3 7.9-3.3 16.7 0 24.6c14.9 35.7 46.2 87.7 93 131.1C174.5 443.2 239.2 480 320 480c47.8 0 89.9-12.9 126.2-32.5L373 389.9z"],
      eye: [576,512,"M288 32c-80.8 0-145.5 36.8-192.6 80.6C48.6 156 17.3 208 2.5 243.7c-3.3 7.9-3.3 16.7 0 24.6C17.3 304 48.6 356 95.4 399.4C142.5 443.2 207.2 480 288 480s145.5-36.8 192.6-80.6c46.8-43.5 78.1-95.4 93-131.1c3.3-7.9 3.3-16.7 0-24.6c-14.9-35.7-46.2-87.7-93-131.1C433.5 68.8 368.8 32 288 32zM144 256a144 144 0 1 1 288 0 144 144 0 1 1 -288 0zm144-64c0 35.3-28.7 64-64 64c-7.1 0-13.9-1.2-20.3-3.3c-5.5-1.8-11.9 1.6-11.7 7.4c.3 6.9 1.3 13.8 3.2 20.7c13.7 51.2 66.4 81.6 117.6 67.9s81.6-66.4 67.9-117.6c-11.1-41.5-47.8-69.4-88.6-71.1c-5.8-.2-9.2 6.1-7.4 11.7c2.1 6.4 3.3 13.2 3.3 20.3z"],
      arrowLeft: [448,512,"M9.4 233.4c-12.5 12.5-12.5 32.8 0 45.3l160 160c12.5 12.5 32.8 12.5 45.3 0s12.5-32.8 0-45.3L109.2 288 416 288c17.7 0 32-14.3 32-32s-14.3-32-32-32l-306.7 0L214.6 118.6c12.5-12.5 12.5-32.8 0-45.3s-32.8-12.5-45.3 0l-160 160z"],
      xmark: [384,512,"M342.6 150.6c12.5-12.5 12.5-32.8 0-45.3s-32.8-12.5-45.3 0L192 210.7 86.6 105.4c-12.5-12.5-32.8-12.5-45.3 0s-12.5 32.8 0 45.3L146.7 256 41.4 361.4c-12.5 12.5-12.5 32.8 0 45.3s32.8 12.5 45.3 0L192 301.3 297.4 406.6c12.5 12.5 32.8 12.5 45.3 0s12.5-32.8 0-45.3L237.3 256 342.6 150.6z"],
      bars: [448,512,"M0 96C0 78.3 14.3 64 32 64l384 0c17.7 0 32 14.3 32 32s-14.3 32-32 32L32 128C14.3 128 0 113.7 0 96zM0 256c0-17.7 14.3-32 32-32l384 0c17.7 0 32 14.3 32 32s-14.3 32-32 32L32 288c-17.7 0-32-14.3-32-32zM448 416c0 17.7-14.3 32-32 32L32 448c-17.7 0-32-14.3-32-32s14.3-32 32-32l384 0c17.7 0 32 14.3 32 32z"],
      trash: [448,512,"M135.2 17.7L128 32 32 32C14.3 32 0 46.3 0 64S14.3 96 32 96l384 0c17.7 0 32-14.3 32-32s-14.3-32-32-32l-96 0-7.2-14.3C307.4 6.8 296.3 0 284.2 0L163.8 0c-12.1 0-23.2 6.8-28.6 17.7zM416 128L32 128 53.2 467c1.6 25.3 22.6 45 47.9 45l245.8 0c25.3 0 46.3-19.7 47.9-45L416 128z"],
      listCheck: [512,512,"M152.1 38.2c9.9 8.9 10.7 24 1.8 33.9l-72 80c-4.4 4.9-10.6 7.8-17.2 7.9s-12.9-2.4-17.6-7L7 113C-2.3 103.6-2.3 88.4 7 79s24.6-9.4 33.9 0l22.1 22.1 55.1-61.2c8.9-9.9 24-10.7 33.9-1.8zm0 160c9.9 8.9 10.7 24 1.8 33.9l-72 80c-4.4 4.9-10.6 7.8-17.2 7.9s-12.9-2.4-17.6-7L7 273c-9.4-9.4-9.4-24.6 0-33.9s24.6-9.4 33.9 0l22.1 22.1 55.1-61.2c8.9-9.9 24-10.7 33.9-1.8zM224 96c0-17.7 14.3-32 32-32l224 0c17.7 0 32 14.3 32 32s-14.3 32-32 32l-224 0c-17.7 0-32-14.3-32-32zm0 160c0-17.7 14.3-32 32-32l224 0c17.7 0 32 14.3 32 32s-14.3 32-32 32l-224 0c-17.7 0-32-14.3-32-32zM160 416c0-17.7 14.3-32 32-32l288 0c17.7 0 32 14.3 32 32s-14.3 32-32 32l-288 0c-17.7 0-32-14.3-32-32zM48 368a48 48 0 1 1 0 96 48 48 0 1 1 0-96z"],
    };

    function _icon(name) {
      const [width, height, path] = _icons[name];
      return html`<svg aria-hidden="true" focusable="false" viewBox=${`0 0 ${width} ${height}`}
        width="1em" height="1em" fill="currentColor"><path d=${path}></path></svg>`;
    }

    // ── Shared helpers ───────────────────────────────────────────────────────

    // Compute a human-readable name for a state object, mirroring HA's
    // computeStateName helper: use attributes.friendly_name when available,
    // otherwise derive from the entity_id object-id part.
    function _computeStateName(stateObj) {
      const fn = stateObj.attributes?.friendly_name;
      if (fn !== undefined) return fn || "";
      return stateObj.entity_id
        .substring(stateObj.entity_id.indexOf(".") + 1)
        .replace(/_/g, " ");
    }

    const _boardTranslations = {
      en: ["My lists", "New list", "New task", "Hide completed", "Show completed", "List progress", (done, total) => `${done} of ${total} completed`, "No tasks", "Uncategorized", "Could not load tasks"],
      es: ["Mis listas", "Nueva lista", "Nueva tarea", "Ocultar completadas", "Mostrar completadas", "Progreso de la lista", (done, total) => `${done} de ${total} completadas`, "Sin tareas", "Sin categoría", "No se pudieron cargar las tareas"],
      de: ["Meine Listen", "Neue Liste", "Neue Aufgabe", "Erledigte ausblenden", "Erledigte anzeigen", "Listenfortschritt", (done, total) => `${done} von ${total} erledigt`, "Keine Aufgaben", "Ohne Kategorie", "Aufgaben konnten nicht geladen werden"],
      fr: ["Mes listes", "Nouvelle liste", "Nouvelle tâche", "Masquer les tâches terminées", "Afficher les tâches terminées", "Progression de la liste", (done, total) => `${done} sur ${total} terminées`, "Aucune tâche", "Sans catégorie", "Impossible de charger les tâches"],
      pt: ["Minhas listas", "Nova lista", "Nova tarefa", "Ocultar concluídas", "Mostrar concluídas", "Progresso da lista", (done, total) => `${done} de ${total} concluídas`, "Sem tarefas", "Sem categoria", "Não foi possível carregar as tarefas"],
    };
    const _boardText = (hass) => _boardTranslations[hass?.locale?.language?.split("-")[0]] || _boardTranslations.en;
    const _isComplete = (item) => item.status === "completed";

    const _completionPreferencesKey = "better-todo-completion-grace";
    const _defaultCompletionPreferences = { enabled: true, minutes: 10 };
    const _completionLabels = {
      en: ["Keep recently completed items visible", "Minutes before hiding", "Applies when Hide completed is active."],
      es: ["Mantener visibles los elementos recién completados", "Minutos antes de ocultar", "Se aplica cuando está activo Ocultar completadas."],
      de: ["Kürzlich erledigte Einträge sichtbar lassen", "Minuten bis zum Ausblenden", "Gilt, wenn Erledigte ausblenden aktiv ist."],
      fr: ["Garder visibles les éléments récemment terminés", "Minutes avant le masquage", "S’applique quand Masquer les tâches terminées est activé."],
      pt: ["Manter visíveis os itens concluídos recentemente", "Minutos antes de ocultar", "Aplica-se quando Ocultar concluídas está ativo."],
    };

    function _completionExpiry(item, preferences) {
      if (!preferences?.enabled || !_isComplete(item) || !item.completed) return 0;
      const completed = Date.parse(item.completed);
      return Number.isFinite(completed) ? completed + preferences.minutes * 60_000 : 0;
    }

    function _showCompleted(item, view, now) {
      return !view.hideCompleted || _completionExpiry(item, view.completionPreferences) > now;
    }

    function _nextCompletionRefresh(view, now) {
      if (!view.hideCompleted || !view.completionPreferences?.enabled) return Infinity;
      let next = Infinity;
      for (const item of view._items) {
        const expiry = _completionExpiry(item, view.completionPreferences);
        if (expiry > now) next = Math.min(next, expiry);
      }
      return next;
    }

    const _shoppingTranslations = {
      en: { product: "Product", quantity: "Quantity", unit: "Unit (optional)", add: "Add product",
        category: "Category", addCategory: "Add category", editCategories: "Edit categories",
        renameCategory: "Rename category", categoryName: "Category name",
        duplicateCategory: "This category already exists.", categories: {
        produce: "Fruit and vegetables", bakery: "Bakery", meat_seafood: "Meat",
        seafood: "Seafood", deli: "Deli and prepared foods",
        plant_based: "Plant-based", grains_legumes: "Grains and legumes",
        canned_jarred: "Canned and jarred foods", condiments_spices: "Condiments and spices",
        baking: "Baking supplies", breakfast: "Breakfast foods",
        snacks_sweets: "Snacks and sweets", coffee_tea: "Coffee and tea",
        health: "Health and supplements", baby: "Baby",
        dairy_eggs: "Dairy and eggs", pantry: "Pantry", frozen: "Frozen foods",
        beverages: "Beverages", household: "Household", personal_care: "Personal care",
        pets: "Pets", other: "Other",
      } },
      es: { product: "Producto", quantity: "Cantidad", unit: "Unidad (opcional)", add: "Añadir producto",
        category: "Categoría", addCategory: "Añadir categoría", editCategories: "Editar categorías",
        renameCategory: "Renombrar categoría", categoryName: "Nombre de la categoría",
        duplicateCategory: "Ya existe una categoría con ese nombre.", categories: {
        produce: "Frutas y verduras", bakery: "Panadería", meat_seafood: "Carnes",
        seafood: "Pescados y mariscos", deli: "Fiambres y comidas preparadas",
        plant_based: "Productos vegetales", grains_legumes: "Cereales y legumbres",
        canned_jarred: "Conservas", condiments_spices: "Condimentos y especias",
        baking: "Repostería", breakfast: "Desayuno",
        snacks_sweets: "Snacks y dulces", coffee_tea: "Café e infusiones",
        health: "Salud y suplementos", baby: "Bebés",
        dairy_eggs: "Lácteos y huevos", pantry: "Despensa", frozen: "Congelados",
        beverages: "Bebidas", household: "Hogar y limpieza", personal_care: "Cuidado personal",
        pets: "Mascotas", other: "Otros",
      } },
      de: { product: "Produkt", quantity: "Menge", unit: "Einheit (optional)", add: "Produkt hinzufügen",
        category: "Kategorie", addCategory: "Kategorie hinzufügen", editCategories: "Kategorien bearbeiten",
        renameCategory: "Kategorie umbenennen", categoryName: "Kategoriename",
        duplicateCategory: "Diese Kategorie ist bereits vorhanden.", categories: {
        produce: "Obst und Gemüse", bakery: "Bäckerei", meat_seafood: "Fleisch",
        seafood: "Fisch und Meeresfrüchte", deli: "Feinkost und Fertiggerichte",
        plant_based: "Pflanzliche Produkte", grains_legumes: "Getreide und Hülsenfrüchte",
        canned_jarred: "Konserven", condiments_spices: "Würzmittel und Gewürze",
        baking: "Backzutaten", breakfast: "Frühstück",
        snacks_sweets: "Snacks und Süßigkeiten", coffee_tea: "Kaffee und Tee",
        health: "Gesundheit und Nahrungsergänzung", baby: "Baby",
        dairy_eggs: "Milchprodukte und Eier", pantry: "Vorrat", frozen: "Tiefkühlkost",
        beverages: "Getränke", household: "Haushalt", personal_care: "Körperpflege",
        pets: "Haustiere", other: "Sonstiges",
      } },
      fr: { product: "Produit", quantity: "Quantité", unit: "Unité (facultative)", add: "Ajouter un produit",
        category: "Catégorie", addCategory: "Ajouter une catégorie", editCategories: "Modifier les catégories",
        renameCategory: "Renommer la catégorie", categoryName: "Nom de la catégorie",
        duplicateCategory: "Cette catégorie existe déjà.", categories: {
        produce: "Fruits et légumes", bakery: "Boulangerie", meat_seafood: "Viandes",
        seafood: "Poissons et fruits de mer", deli: "Charcuterie et plats préparés",
        plant_based: "Produits végétaux", grains_legumes: "Céréales et légumineuses",
        canned_jarred: "Conserves", condiments_spices: "Condiments et épices",
        baking: "Ingrédients de pâtisserie", breakfast: "Petit-déjeuner",
        snacks_sweets: "En-cas et confiseries", coffee_tea: "Café et thé",
        health: "Santé et compléments", baby: "Bébé",
        dairy_eggs: "Produits laitiers et œufs", pantry: "Épicerie", frozen: "Surgelés",
        beverages: "Boissons", household: "Maison", personal_care: "Hygiène",
        pets: "Animaux", other: "Autres",
      } },
      pt: { product: "Produto", quantity: "Quantidade", unit: "Unidade (opcional)", add: "Adicionar produto",
        category: "Categoria", addCategory: "Adicionar categoria", editCategories: "Editar categorias",
        renameCategory: "Renomear categoria", categoryName: "Nome da categoria",
        duplicateCategory: "Já existe uma categoria com esse nome.", categories: {
        produce: "Frutas e legumes", bakery: "Padaria", meat_seafood: "Carnes",
        seafood: "Peixes e frutos do mar", deli: "Frios e pratos prontos",
        plant_based: "Produtos vegetais", grains_legumes: "Grãos e leguminosas",
        canned_jarred: "Conservas", condiments_spices: "Condimentos e especiarias",
        baking: "Ingredientes para confeitaria", breakfast: "Café da manhã",
        snacks_sweets: "Lanches e doces", coffee_tea: "Café e chá",
        health: "Saúde e suplementos", baby: "Bebês",
        dairy_eggs: "Laticínios e ovos", pantry: "Despensa", frozen: "Congelados",
        beverages: "Bebidas", household: "Casa e limpeza", personal_care: "Cuidados pessoais",
        pets: "Animais", other: "Outros",
      } },
    };
    const _shoppingText = (hass) =>
      _shoppingTranslations[hass?.locale?.language?.split("-")[0]] || _shoppingTranslations.en;
    const _suggestionLabels = {
      en: ["Suggestions", "Add to the shopping list", "Dismiss suggestion", "Dismiss for this purchase cycle only.", "Dismiss"],
      es: ["Sugerencias", "Añadir a la lista de la compra", "Descartar sugerencia", "Se descartará solo para este ciclo de compra.", "Descartar"],
      de: ["Vorschläge", "Zur Einkaufsliste hinzufügen", "Vorschlag verwerfen", "Nur für diesen Einkaufszyklus verwerfen.", "Verwerfen"],
      fr: ["Suggestions", "Ajouter à la liste de courses", "Ignorer la suggestion", "Ignorer uniquement pour ce cycle d’achat.", "Ignorer"],
      pt: ["Sugestões", "Adicionar à lista de compras", "Dispensar sugestão", "Dispensar apenas neste ciclo de compras.", "Dispensar"],
    };
    const _shoppingSuggestionText = (hass) =>
      _suggestionLabels[hass?.locale?.language?.split("-")[0]] || _suggestionLabels.en;
    const _shoppingEditSuggestionLabels = {
      en: ["Usual purchase amounts", "Apply usual amount", "Dismiss suggestion", "Keep the current amount for this product. The product stays in your list.", "Dismiss"],
      es: ["Cantidades habituales", "Aplicar cantidad habitual", "Descartar sugerencia", "Conservar la cantidad actual de este producto. El producto seguirá en tu lista.", "Descartar"],
      de: ["Übliche Einkaufsmengen", "Übliche Menge übernehmen", "Vorschlag verwerfen", "Aktuelle Menge beibehalten. Das Produkt bleibt in der Liste.", "Verwerfen"],
      fr: ["Quantités habituelles", "Appliquer la quantité habituelle", "Ignorer la suggestion", "Conserver la quantité actuelle. Le produit reste dans votre liste.", "Ignorer"],
      pt: ["Quantidades habituais", "Aplicar quantidade habitual", "Dispensar sugestão", "Manter a quantidade atual. O produto permanece na lista.", "Dispensar"],
    };
    const _shoppingEditSuggestionText = (hass) =>
      _shoppingEditSuggestionLabels[hass?.locale?.language?.split("-")[0]] || _shoppingEditSuggestionLabels.en;
    const _shoppingUnits = ["u", "g", "kg", "mL", "L", "oz", "lb", "st", "fl oz", "pt", "qt", "gal",
      ...["US", "imp"].flatMap((system) => ["fl oz", "pt", "qt", "gal"].map((unit) => `${system} ${unit}`)),
      "cm", "m", "in", "ft", "yd"];
    const _shoppingQuantityPattern = String.raw`[0-9]+(?:[.,][0-9]+|\s*\/\s*[0-9]+)?`;

    const _listSettingsTranslations = {
      en: ["List settings", "List name", "Automatic cleanup", "Retention", "Default (1 calendar month)", "Custom period", "Calendar months", "The shopping list shares cleanup settings with the list that hosts it.", "Could not load list settings", "Could not save list settings"],
      es: ["Configurar lista", "Nombre de la lista", "Limpieza automática", "Retención", "Predeterminado (1 mes calendario)", "Plazo personalizado", "Meses calendario", "La lista de compras comparte la limpieza automática con la lista que la contiene.", "No se pudo cargar la configuración de la lista", "No se pudo guardar la configuración de la lista"],
      de: ["Listeneinstellungen", "Listenname", "Automatisches Löschen", "Aufbewahrung", "Standard (1 Kalendermonat)", "Benutzerdefinierte Dauer", "Kalendermonate", "Die Einkaufsliste verwendet die Einstellungen der zugehörigen Liste.", "Listeneinstellungen konnten nicht geladen werden", "Listeneinstellungen konnten nicht gespeichert werden"],
      fr: ["Paramètres de la liste", "Nom de la liste", "Nettoyage automatique", "Durée de conservation", "Par défaut (1 mois calendaire)", "Durée personnalisée", "Mois calendaires", "La liste de courses partage les paramètres de nettoyage de la liste qui l’héberge.", "Impossible de charger les paramètres de la liste", "Impossible d’enregistrer les paramètres de la liste"],
      pt: ["Configurar lista", "Nome da lista", "Limpeza automática", "Retenção", "Padrão (1 mês de calendário)", "Prazo personalizado", "Meses de calendário", "A lista de compras compartilha as configurações de limpeza com a lista que a contém.", "Não foi possível carregar as configurações da lista", "Não foi possível salvar as configurações da lista"],
    };
    const _listSettingsText = (hass) =>
      _listSettingsTranslations[hass?.locale?.language?.split("-")[0]] || _listSettingsTranslations.en;
    const _retentionUnitText = (hass) => ({
      en: ["Weeks", "Unit"], es: ["Semanas", "Unidad"], de: ["Wochen", "Einheit"],
      fr: ["Semaines", "Unité"], pt: ["Semanas", "Unidade"],
    })[hass?.locale?.language?.split("-")[0]] || ["Weeks", "Unit"];

    const _externalListLabels = {
      en: ["Settings", "External lists", "Show in panel", "Visibility is saved to your Home Assistant account.", "No external lists found."],
      es: ["Configuración", "Listas externas", "Mostrar en el panel", "La visibilidad se guarda en tu cuenta de Home Assistant.", "No se encontraron listas externas."],
      de: ["Einstellungen", "Externe Listen", "Im Panel anzeigen", "Die Sichtbarkeit wird in deinem Home Assistant-Konto gespeichert.", "Keine externen Listen gefunden."],
      fr: ["Paramètres", "Listes externes", "Afficher dans le panneau", "La visibilité est enregistrée dans votre compte Home Assistant.", "Aucune liste externe trouvée."],
      pt: ["Configurações", "Listas externas", "Mostrar no painel", "A visibilidade é salva na sua conta do Home Assistant.", "Nenhuma lista externa encontrada."],
    };
    const _nativeSidebarLabels = {
      en: ["Show the Home Assistant To-do panel in the sidebar", "Could not load the sidebar setting.", "Could not save the sidebar setting."],
      es: ["Mostrar el panel nativo de Tareas en la barra lateral", "No se pudo cargar la configuración de la barra lateral.", "No se pudo guardar la configuración de la barra lateral."],
      de: ["Home Assistant-Aufgaben in der Seitenleiste anzeigen", "Die Seitenleisteneinstellung konnte nicht geladen werden.", "Die Seitenleisteneinstellung konnte nicht gespeichert werden."],
      fr: ["Afficher le panneau Tâches de Home Assistant dans la barre latérale", "Impossible de charger le réglage de la barre latérale.", "Impossible d’enregistrer le réglage de la barre latérale."],
      pt: ["Mostrar o painel de tarefas do Home Assistant na barra lateral", "Não foi possível carregar a configuração da barra lateral.", "Não foi possível salvar a configuração da barra lateral."],
    };
    const _nativeSidebarText = (hass) =>
      _nativeSidebarLabels[hass?.locale?.language?.split("-")[0]] || _nativeSidebarLabels.en;

    const _externalIntegrationLabels = {
      en: {
        configured: "Configured integrations", pending: "Detected, awaiting setup",
        available: "Integrations to install or connect", noConfigured: "No configured integrations.",
        noPending: "No integrations awaiting setup.", noAvailable: "No additional integrations available.",
        externalLabel: "External list", localLabel: "Better ToDo list",
        choose: "Select a list", save: "Save link",
        unlink: "Unlink", twoWay: "Two-way sync",
        importLabel: "Import purchases", unavailable: "This integration has no available lists to link.",
        official: "Install official integration", direct: "Connect lists only",
        next: "Continue", visibility: "External list visibility",
        saved: "Link saved", removed: "Link removed",
        paused: "Direct sync is paused while Alexa Devices is configured.",
      },
      es: {
        configured: "Integraciones configuradas", pending: "Detectadas, pendientes de configurar",
        available: "Integraciones por instalar o conectar", noConfigured: "Aún no hay integraciones configuradas.",
        noPending: "No hay integraciones pendientes.", noAvailable: "No hay más integraciones disponibles.",
        externalLabel: "Lista externa", localLabel: "Lista de Better ToDo",
        choose: "Selecciona una lista", save: "Guardar vínculo",
        unlink: "Desvincular", twoWay: "Bidireccional",
        importLabel: "Importar compras", unavailable: "Esta integración no tiene listas disponibles para vincular.",
        official: "Instalar integración oficial", direct: "Conectar solo las listas",
        next: "Continuar", visibility: "Visibilidad de listas externas",
        saved: "Vínculo guardado", removed: "Vínculo eliminado",
        paused: "La conexión directa está en pausa mientras Alexa Devices está configurada.",
      },
      de: {
        configured: "Eingerichtete Integrationen", pending: "Erkannt, Einrichtung ausstehend",
        available: "Integrationen zum Installieren oder Verbinden", noConfigured: "Keine eingerichteten Integrationen.",
        noPending: "Keine ausstehende Einrichtung.", noAvailable: "Keine weiteren Integrationen verfügbar.",
        externalLabel: "Externe Liste", localLabel: "Better ToDo-Liste",
        choose: "Liste auswählen", save: "Verknüpfung speichern",
        unlink: "Verknüpfung entfernen", twoWay: "Bidirektionale Synchronisierung",
        importLabel: "Einkäufe importieren", unavailable: "Diese Integration hat keine verfügbaren Listen zum Verknüpfen.",
        official: "Offizielle Integration installieren", direct: "Nur Listen verbinden",
        next: "Weiter", visibility: "Sichtbarkeit externer Listen",
        saved: "Verknüpfung gespeichert", removed: "Verknüpfung entfernt",
        paused: "Die direkte Synchronisierung pausiert, solange Alexa Devices eingerichtet ist.",
      },
      fr: {
        configured: "Intégrations configurées", pending: "Détectées, en attente de configuration",
        available: "Intégrations à installer ou connecter", noConfigured: "Aucune intégration configurée.",
        noPending: "Aucune intégration en attente.", noAvailable: "Aucune autre intégration disponible.",
        externalLabel: "Liste externe", localLabel: "Liste Better ToDo",
        choose: "Sélectionnez une liste", save: "Enregistrer le lien",
        unlink: "Dissocier", twoWay: "Synchronisation bidirectionnelle",
        importLabel: "Importer les courses", unavailable: "Cette intégration ne propose aucune liste à associer.",
        official: "Installer l’intégration officielle", direct: "Connecter uniquement les listes",
        next: "Continuer", visibility: "Visibilité des listes externes",
        saved: "Lien enregistré", removed: "Lien supprimé",
        paused: "La synchronisation directe est suspendue tant qu’Alexa Devices est configuré.",
      },
      pt: {
        configured: "Integrações configuradas", pending: "Detectadas, aguardando configuração",
        available: "Integrações para instalar ou conectar", noConfigured: "Nenhuma integração configurada.",
        noPending: "Nenhuma integração pendente.", noAvailable: "Nenhuma outra integração disponível.",
        externalLabel: "Lista externa", localLabel: "Lista do Better ToDo",
        choose: "Selecione uma lista", save: "Salvar vínculo",
        unlink: "Desvincular", twoWay: "Sincronização bidirecional",
        importLabel: "Importar compras", unavailable: "Esta integração não tem listas disponíveis para vincular.",
        official: "Instalar integração oficial", direct: "Conectar apenas as listas",
        next: "Continuar", visibility: "Visibilidade de listas externas",
        saved: "Vínculo salvo", removed: "Vínculo removido",
        paused: "A sincronização direta fica pausada enquanto Alexa Devices está configurada.",
      },
    };
    const _externalIntegrationText = (hass) =>
      _externalIntegrationLabels[hass?.locale?.language?.split("-")[0]] || _externalIntegrationLabels.en;

    const _integrationNames = new Map([
      ["alexa_devices", "Alexa Devices"], ["alexa_direct", "Amazon Alexa"], ["bring", "Bring!"], ["caldav", "CalDAV"],
      ["local_todo", "Local To-do"], ["mealie", "Mealie"],
    ]);
    const _shoppingImportLabels = {
      en: ["Import purchases", "Import pending items and report completions back to the source."],
      es: ["Importar compras", "Importa los elementos pendientes y marca como completados en su lista de origen los que termines aquí."],
      de: ["Einkäufe importieren", "Offene Einträge importieren und Erledigungen an die Quellliste melden."],
      fr: ["Importer les courses", "Importer les articles en attente et répercuter leur achèvement dans la liste source."],
      pt: ["Importar compras", "Importa itens pendentes e informa a conclusão à lista de origem."],
    };
    const _hiddenListsKey = "better-todo-hidden-external-lists";

    const _dueSections = ["overdue", "today", "soon", "scheduled", "pending"];
    const _dueLabels = {
      en: ["Overdue", "Due today", "Due soon", "Scheduled", "Pending"],
      es: ["Vencidas", "Vencen hoy", "Próximas a vencer", "Programadas", "Pendientes"],
      de: ["Überfällig", "Heute fällig", "Bald fällig", "Geplant", "Offen"],
      fr: ["En retard", "Pour aujourd’hui", "Échéance proche", "Planifiées", "En attente"],
      pt: ["Vencidas", "Vencem hoje", "Próximas do vencimento", "Programadas", "Pendentes"],
    };
    const _dayMs = 86_400_000;

    function _parseDue(value) {
      if (!value) return null;
      const dateOnly = /^\d{4}-\d{2}-\d{2}$/.test(value);
      const timestamp = Date.parse(value);
      if (!Number.isFinite(timestamp)) return null;
      // Date-only due dates are calendar days. Keep their original day in all zones.
      if (dateOnly && new Date(timestamp).toISOString().slice(0, 10) !== value) return null;
      return { timestamp, dateOnly };
    }

    function _calendarDay(formatter, timestamp) {
      const parts = formatter.formatToParts(timestamp);
      const year = parts.find(({ type }) => type === "year").value.padStart(4, "0");
      const month = parts.find(({ type }) => type === "month").value;
      const day = parts.find(({ type }) => type === "day").value;
      return Date.parse(`${year}-${month}-${day}`) / _dayMs;
    }

    function _dueSection(due, { formatter, today, now }) {
      if (!due) return "pending";
      if (!due.dateOnly && due.timestamp <= now) return "overdue";
      const dueDay = due.dateOnly ? due.timestamp / _dayMs : _calendarDay(formatter, due.timestamp);
      const daysRemaining = dueDay - today;
      if (daysRemaining < 0) return "overdue";
      if (!daysRemaining) return "today";
      return daysRemaining <= 7 ? "soon" : "scheduled";
    }

    function _isBetterTodoShoppingList(hass, entityId) {
      if (hass?.states?.[entityId]?.attributes?.better_todo_shopping_list) return true;
      const entry = hass?.entities?.[entityId];
      return entry?.platform === "better_todo" &&
        (entry.translation_key === "shopping_list" || entry.unique_id?.includes("default_shopping_list"));
    }

    function _isDirectAlexa(hass, entityId) {
      return Boolean(hass?.states?.[entityId]?.attributes?.better_todo_alexa_direct ||
        hass?.entities?.[entityId]?.unique_id?.startsWith("alexa_direct:"));
    }

    function _canAssignTasks(hass, entityId) {
      if (_isBetterTodoShoppingList(hass, entityId) || _isDirectAlexa(hass, entityId)) return false;
      const attributes = hass?.states?.[entityId]?.attributes;
      // Older or refreshed state snapshots need not include an empty map.
      return attributes?.task_assignees !== undefined ||
        hass?.entities?.[entityId]?.platform === "better_todo";
    }

    function _listIcon(state) {
      const identity = `${state?.attributes?.icon || ""} ${state?.entity_id || ""} ${state ? _computeStateName(state) : ""}`;
      if (/cart|shopping|compras|épicerie|einkauf/i.test(identity)) return "cartShopping";
      if (/house|home|casa|maison|zuhause/i.test(identity)) return "house";
      if (/project|proyect|projet|projekt/i.test(identity)) return "layerGroup";
      return "listCheck";
    }

    function _boardHeading(hass, entityId, hideCompleted, toggle, configure, extraAction) {
      const [, , , hide, show] = _boardText(hass);
      const state = hass?.states?.[entityId];
      return html`
        <header class="board-heading">
          <h1>${state ? _computeStateName(state) : ""}</h1>
          <div class="board-actions">
            ${extraAction || ""}
            ${configure ? html`
              <button type="button" class="board-button" @click=${configure}>
                ${_icon("gear")} ${_listSettingsText(hass)[0]}
              </button>
            ` : ""}
            <button type="button" class="board-button" @click=${toggle}>
              ${_icon(hideCompleted ? "eye" : "eyeSlash")} ${hideCompleted ? show : hide}
            </button>
          </div>
        </header>
      `;
    }

    function _quickEntry(view, label, help, openDialog, unavailable) {
      const pending = view._quickEntryPending.has(view.entityId);
      return html`
        <form class="quick-entry" @submit=${(event) => _submitQuickEntry(view, event)}>
          <input name="summary" type="text" aria-label=${label} placeholder=${label}
            autocomplete="off" enterkeyhint="done"
            @input=${(event) => view._completeCategory?.(event)}
            @click=${(event) => view._completeCategory?.(event)}
            @keydown=${(event) => view._categoryKeydown?.(event)}
            @blur=${() => view._closeCategoryCompletion?.()}
            required ?disabled=${unavailable} ?readonly=${pending}>
          ${view._renderCategoryCompletion?.("quick") || ""}
          ${_quickTagHelp(view.hass, "quick-entry-help", help)}
          <button type="submit" hidden>${label}</button>
          <button type="button" class="board-button primary" aria-haspopup="dialog"
            @click=${openDialog} ?disabled=${unavailable || pending}>
            ${_icon("plus")} ${label}
          </button>
          ${view._quickEntryError ? html`<p role="alert">${view._quickEntryError}</p>` : ""}
        </form>
      `;
    }

    async function _submitQuickEntry(view, event) {
      event.preventDefault();
      const input = event.currentTarget.elements.namedItem("summary");
      const summary = input.value.trim();
      const entityId = view.entityId;
      if (!summary || input.disabled || view._quickEntryPending.has(entityId)) return;
      view._quickEntryPending.add(entityId);
      view._quickEntryError = "";
      view.requestUpdate();
      try {
        await view.hass.callService("todo", "add_item", { entity_id: entityId, item: summary });
        if (entityId === view.entityId) {
          if (input.value.trim() === summary) input.value = "";
          await view._fetchItems();
        }
      } catch (error) {
        if (entityId === view.entityId) {
          view._quickEntryError = error?.message || view.hass.localize("ui.common.error") || "Error";
        }
      } finally {
        view._quickEntryPending.delete(entityId);
        view.requestUpdate();
      }
    }

    function _boardProgress(hass, entityId, items, deadlineContext) {
      const [, , , , , title, progressLabel] = _boardText(hass);
      const counted = deadlineContext
        ? items.filter((item) => _dueSection(_parseDue(item.due), deadlineContext) !== "scheduled")
        : items;
      const done = counted.filter(_isComplete).length;
      const total = counted.length;
      const percent = total ? Math.round((100 * done) / total) : 0;
      return html`
        <section class="board-progress" aria-label=${title}>
          <span class="progress-icon">
            ${_icon(_listIcon(hass?.states?.[entityId]))}
            <span class="progress-check">${_icon("circleCheck")}</span>
          </span>
          <div class="progress-content">
            <h2>${title}</h2>
            <p>${progressLabel(done, total)}</p>
            <div class="progress-meter">
              <progress aria-label=${progressLabel(done, total)} .value=${done} .max=${total || 1}></progress>
              <strong>${percent}%</strong>
            </div>
          </div>
        </section>
      `;
    }

    function _taskCheck(item, disabled, toggle) {
      return html`
        <button type="button" class="task-check" role="checkbox"
          aria-checked=${String(_isComplete(item))} aria-label=${item.summary}
          ?disabled=${disabled} @click=${toggle}>
          ${_isComplete(item) ? _icon("circleCheck") : html`<span class="unchecked"></span>`}
        </button>
      `;
    }

    function _stopItemSubscription(view) {
      view._itemSubscription?.unsubscribe?.();
      view._itemSubscription = undefined;
    }

    function _startItemSubscription(view) {
      _stopItemSubscription(view);
      const connection = view.hass?.connection;
      if (!connection?.subscribeMessage || !view.entityId || !view.isConnected) return;
      const subscription = {};
      const entityId = view.entityId;
      view._itemSubscription = subscription;
      connection.subscribeMessage(({ items }) => {
        if (view._itemSubscription !== subscription || view.entityId !== entityId) return;
        view._fetchSequence++;
        view._items = items || [];
        view._loading = false;
        view._itemsError = false;
      }, { type: "todo/item/subscribe", entity_id: entityId }).then((unsubscribe) => {
        if (view._itemSubscription === subscription) subscription.unsubscribe = unsubscribe;
        else return unsubscribe();
      }).catch(() => {
        // The existing entity-state refresh remains available on older HA versions.
      });
    }

    // Keep drag sessions scoped to their board, including touch gestures.
    class BoardDrag {
      constructor(view, move) {
        this.view = view;
        this.move = move;
      }

      start(event, item, disabled) {
        if (disabled || this.pointerId !== undefined || !event.dataTransfer) {
          event.preventDefault();
          return;
        }
        event.dataTransfer.effectAllowed = "move";
        event.dataTransfer.setData("application/x-better-todo-item", item.uid);
        this.view._dragging = item.uid;
      }

      over(event) {
        if (!this.view._dragging || this.pointerId !== undefined ||
          event.currentTarget.hasAttribute("data-drop-disabled")) return;
        event.preventDefault();
        event.dataTransfer.dropEffect = "move";
        this.markTarget(event.currentTarget);
      }

      leave(event) {
        if (this.target === event.currentTarget && !event.currentTarget.contains(event.relatedTarget)) {
          this.markTarget(null);
        }
      }

      drop(event) {
        if (!this.view._dragging || this.pointerId !== undefined ||
          event.currentTarget.hasAttribute("data-drop-disabled")) return;
        event.preventDefault();
        if (event.dataTransfer.getData("application/x-better-todo-item") === this.view._dragging) {
          return this.finish(event.currentTarget);
        }
        this.reset();
      }

      markTarget(target) {
        if (this.target === target) return;
        this.target?.removeAttribute("data-drag-over");
        this.target = target;
        target?.setAttribute("data-drag-over", "");
      }

      finish(target) {
        const uid = this.view._dragging;
        this.reset();
        if (uid && target) return this.move(uid, target.dataset.dropTarget);
      }

      reset() {
        this.markTarget(null);
        if (this.scrollFrame !== undefined) cancelAnimationFrame(this.scrollFrame);
        this.scrollFrame = undefined;
        this.scrollContainer = undefined;
        const handle = this.handle;
        const pointerId = this.pointerId;
        this.handle = undefined;
        this.pointerId = undefined;
        this.view._dragging = "";
        if (handle?.hasPointerCapture(pointerId)) handle.releasePointerCapture(pointerId);
      }

      touchTarget(x, y) {
        return this.view.shadowRoot.elementFromPoint(x, y)
          ?.closest("[data-drop-target]:not([data-drop-disabled])");
      }

      scrollNearEdge(x, y) {
        if (this.scrollFrame !== undefined) cancelAnimationFrame(this.scrollFrame);
        this.scrollFrame = undefined;
        this.markTarget(this.touchTarget(x, y));
        // The empty destinations can make the panel scrollable after pointerdown.
        const scroller = this.scrollContainer ||= this.findScrollContainer();
        const viewport = scroller?.ownerDocument.documentElement.clientHeight;
        if (!viewport) return;
        const bounds = scroller.getBoundingClientRect();
        const top = scroller === scroller.ownerDocument.scrollingElement ? 0 : Math.max(0, bounds.top);
        const bottom = Math.min(viewport, bounds.bottom);
        const step = y < top + 48 ? -12 : y > bottom - 48 ? 12 : 0;
        if (step) {
          this.scrollFrame = requestAnimationFrame(() => {
            const previous = scroller.scrollTop;
            scroller.scrollTop += step;
            if (scroller.scrollTop !== previous) this.scrollNearEdge(x, y);
            else this.scrollFrame = undefined;
          });
        }
      }

      findScrollContainer() {
        for (let node = this.view; node; node = node.parentElement || node.getRootNode().host) {
          if (node.scrollHeight > node.clientHeight &&
            /^(auto|scroll)$/.test(getComputedStyle(node).overflowY)) return node;
        }
        return this.view.ownerDocument.scrollingElement;
      }

      handleFor(item, disabled) {
        if (disabled) return "";
        const language = this.view.hass?.locale?.language?.split("-")[0];
        const title = { en: "Drag to move", es: "Arrastrar para mover", de: "Zum Verschieben ziehen",
          fr: "Glisser pour déplacer", pt: "Arrastar para mover" };
        return html`<span class="drag-handle" aria-hidden="true" title=${title[language] || title.en}
          @pointerdown=${(event) => {
            if (event.pointerType === "mouse" || !event.isPrimary || this.view._dragging) return;
            this.handle = event.currentTarget;
            this.pointerId = event.pointerId;
            this.handle.setPointerCapture(event.pointerId);
            this.view._dragging = item.uid;
          }}
          @pointermove=${(event) => {
            if (event.pointerId === this.pointerId) this.scrollNearEdge(event.clientX, event.clientY);
          }}
          @pointerup=${(event) => {
            if (event.pointerId === this.pointerId) return this.finish(this.touchTarget(event.clientX, event.clientY));
          }}
          @lostpointercapture=${(event) => {
            if (event.pointerId === this.pointerId) this.reset();
          }}>⠿</span>`;
      }
    }

    const _boardStyles = css`
      :host { display: block; min-width: 0; }
      [data-drop-target][data-drag-over] { outline: 2px solid var(--bt-accent); outline-offset: -2px; }
      .drag-handle {
        display: inline-grid; place-items: center; min-width: 24px; min-height: 36px;
        color: var(--bt-muted); cursor: grab; touch-action: none; user-select: none;
      }
      [draggable="true"] { cursor: grab; }
      .drag-handle:active, [draggable="true"]:active { cursor: grabbing; }
      @media (pointer: coarse) { .drag-handle { min-width: 36px; min-height: 44px; } }
      .row-actions { display: flex; flex: 0 0 auto; }
      .row-actions button {
        font: inherit; border: 0; background: transparent; color: var(--bt-muted);
        padding: 0; width: 30px; height: 42px; cursor: pointer;
      }
      .row-actions button:disabled { cursor: default; }
      .board-heading, .board-actions, .progress-meter { display: flex; align-items: center; gap: 12px; }
      .board-heading { flex-wrap: wrap; justify-content: space-between; margin-block-end: 18px; }
      .board-heading h1 { font-size: clamp(1.8rem, 4vw, 3.2rem); line-height: 1.05; margin: 0; overflow-wrap: anywhere; }
      .board-actions { flex-wrap: wrap; }
      .quick-entry {
        position: relative; display: grid; grid-template-columns: minmax(0, 1fr) auto auto;
        align-items: start; gap: 6px 8px;
        margin-block-end: 16px;
      }
      .quick-entry input {
        box-sizing: border-box; min-inline-size: 0; inline-size: 100%; min-block-size: 42px;
        padding: 8px 12px; border: 1px solid var(--bt-border); border-radius: 10px;
        background: var(--bt-surface); color: inherit; font: inherit;
      }
      .quick-entry p { grid-column: 1 / -1; color: var(--bt-muted); margin: 0; }
      .board-button {
        display: inline-flex; align-items: center; justify-content: center; gap: 8px;
        padding: 9px 13px; min-height: 42px; border: 1px solid var(--bt-accent);
        border-radius: 10px; background: transparent; color: var(--bt-ink);
        font: inherit; font-weight: 650; cursor: pointer;
      }
      .board-button.primary { background: var(--bt-primary); color: var(--bt-on-primary); border-color: transparent; }
      .board-button:disabled, .task-check:disabled { opacity: .5; cursor: default; }
      .board-progress {
        display: flex; align-items: center; gap: clamp(12px, 3vw, 26px);
        background: var(--bt-surface); border: 1px solid var(--bt-border); border-radius: 18px;
        padding: clamp(12px, 2vw, 20px); margin-block-end: 20px;
      }
      .progress-icon {
        position: relative; display: grid; place-items: center; flex: 0 0 auto;
        width: clamp(54px, 8vw, 100px); aspect-ratio: 1; border-radius: 18%;
        font-size: clamp(1.6rem, 4vw, 3.6rem); color: var(--bt-accent); background: var(--bt-lilac);
      }
      .progress-check {
        position: absolute; inset-inline-end: 7%; inset-block-end: 7%; display: grid;
        place-items: center; border-radius: 50%;
        color: var(--bt-progress-ink); background: var(--bt-progress-badge);
        font-size: .48em;
      }
      .progress-content { flex: 1; min-width: 0; }
      .progress-content h2 { font-size: clamp(1rem, 2vw, 1.45rem); margin: 0; }
      .progress-content p { margin: 5px 0; color: var(--bt-muted); }
      progress {
        appearance: none; flex: 1; min-width: 0; height: 12px; overflow: hidden; border: 0;
        border-radius: 999px; background: var(--bt-lilac); accent-color: var(--bt-progress-accent);
      }
      progress::-webkit-progress-bar { background: var(--bt-lilac); }
      progress::-webkit-progress-value { background: var(--bt-progress-fill); border-radius: 999px; }
      progress::-moz-progress-bar { background: var(--bt-progress-fill); border-radius: 999px; }
      .task-check {
        border: 0; background: transparent; color: var(--bt-ink); flex: 0 0 auto;
        display: grid; place-items: center; width: 38px; height: 42px; padding: 0;
        cursor: pointer; font-size: 22px;
      }
      .task-check[aria-checked="true"] { color: var(--bt-done); }
      @media (pointer: coarse) { .row-actions button, .task-check { width: 44px; height: 44px; } }
      .unchecked { width: 17px; height: 17px; border: 2px solid currentColor; border-radius: 50%; }
      .board-button:focus-visible, .task-check:focus-visible, .row-actions button:focus-visible {
        outline: 2px solid var(--bt-accent); outline-offset: 2px;
      }
    `;

    function _confirmItemDeletion(hass, item) {
      const language = hass?.locale?.language?.split("-")[0];
      const question = ({
        es: "¿Eliminar este elemento? Si está vinculado con Alexa, también se eliminará allí.",
        de: "Diesen Eintrag löschen? Ein verknüpfter Alexa-Eintrag wird ebenfalls gelöscht.",
        fr: "Supprimer cet élément ? L’élément associé dans Alexa sera aussi supprimé.",
        pt: "Excluir este item? Se estiver vinculado à Alexa, ele também será excluído lá.",
      })[language] || "Delete this item? Its linked Alexa item will also be deleted.";
      return window.confirm(item.summary ? `${question}\n\n${item.summary}` : question);
    }

    function _shoppingDescription({ quantity, unit, category, manual = false }) {
      const safe = (value) => String(value || "").replaceAll("[", "(").replaceAll("]", ")").trim();
      const tags = [];
      if (safe(quantity)) tags.push(`[quantity:${safe(quantity)}]`);
      if (safe(unit)) tags.push(`[unit:${safe(unit)}]`);
      if (safe(category)) tags.push(`[category:${safe(category)}]`);
      if (manual && category) tags.push("[category_mode:manual]");
      return tags.join(" ");
    }

    const _FREQ_BY_UNIT = {
      days: "DAILY", weeks: "WEEKLY", months: "MONTHLY", years: "YEARLY",
    };

    function _recurrenceEnd(endMode, endDate, endCount) {
      if (endMode === "date" && endDate) {
        return `UNTIL=${endDate.replaceAll("-", "")}`;
      }
      if (endMode === "count") {
        const count = Math.max(1, Number.parseInt(endCount, 10) || 1);
        return `COUNT=${count}`;
      }
      return "";
    }

    // Build an RRULE string from the dialog's friendly recurrence controls.
    function _buildRrule(preset, weekdays, recurrence) {
      let rule;
      switch (preset) {
        case "daily":   rule = "FREQ=DAILY"; break;
        case "weekly": {
          const days = (weekdays || []).filter(Boolean).join(",");
          rule = days ? `FREQ=WEEKLY;BYDAY=${days}` : "FREQ=WEEKLY";
          break;
        }
        case "monthly": rule = "FREQ=MONTHLY"; break;
        case "yearly":  rule = "FREQ=YEARLY"; break;
        case "custom": {
          if (recurrence.customMode === "pattern") {
            const days = recurrence.patternDays
              .filter(Boolean)
              .map((day) => `${recurrence.patternOrdinal}${day}`)
              .join(",");
            rule = `FREQ=MONTHLY;BYDAY=${days}`;
          } else {
            const interval = Math.max(
              1, Number.parseInt(recurrence.intervalNumber, 10) || 1
            );
            rule = `FREQ=${_FREQ_BY_UNIT[recurrence.intervalUnit]};INTERVAL=${interval}`;
          }
          break;
        }
        default:        return "";
      }
      const end = _recurrenceEnd(
        recurrence.endMode, recurrence.endDate, recurrence.endCount
      );
      return end ? `${rule};${end}` : rule;
    }

    // Parse supported RRULE fields back into the dialog's friendly controls.
    function _parseRrule(rrule) {
      const defaults = {
        preset: "none", weekdays: [], customMode: "time", intervalNumber: "1",
        intervalUnit: "days", patternOrdinal: "1", patternDays: [],
        endMode: "never", endDate: "", endCount: "10",
      };
      if (!rrule) return defaults;
      const up = rrule.trim().toUpperCase();
      const parts = up.split(";");
      const value = (name) =>
        (parts.find((part) => part.startsWith(`${name}=`)) || "").slice(name.length + 1);
      const freq = value("FREQ");
      const bydayRaw = value("BYDAY");
      const weekdays = bydayRaw ? bydayRaw.split(",").filter(Boolean) : [];
      const interval = value("INTERVAL");
      const bysetpos = value("BYSETPOS");
      const until = value("UNTIL");
      const count = value("COUNT");
      const end = count
        ? { endMode: "count", endCount: count }
        : until
          ? { endMode: "date", endDate: `${until.slice(0, 4)}-${until.slice(4, 6)}-${until.slice(6, 8)}` }
          : {};

      const ordinalDays = weekdays.map((day) => day.match(/^(-?\d)([A-Z]{2})$/));
      const sharedOrdinal = ordinalDays.length && ordinalDays.every(
        (match) => match && match[1] === ordinalDays[0][1]
      ) ? ordinalDays[0][1] : "";
      if ((bysetpos || sharedOrdinal) && weekdays.length) {
        return {
          ...defaults, ...end, preset: "custom", customMode: "pattern",
          patternOrdinal: bysetpos || sharedOrdinal,
          patternDays: sharedOrdinal ? ordinalDays.map((match) => match[2]) : weekdays,
        };
      }
      if (interval) {
        const unit = Object.keys(_FREQ_BY_UNIT).find(
          (key) => _FREQ_BY_UNIT[key] === freq
        ) || "days";
        return {
          ...defaults, ...end, preset: "custom", customMode: "time",
          intervalNumber: interval, intervalUnit: unit,
        };
      }
      if (freq === "DAILY") return { ...defaults, ...end, preset: "daily" };
      if (freq === "WEEKLY") return { ...defaults, ...end, preset: "weekly", weekdays };
      if (freq === "MONTHLY") return { ...defaults, ...end, preset: "monthly" };
      if (freq === "YEARLY") return { ...defaults, ...end, preset: "yearly" };
      return defaults;
    }

    let coreTodoLoad;

    function _loadCoreTodoElements() {
      coreTodoLoad ??= _importCoreTodoElements().catch((err) => {
        coreTodoLoad = undefined;
        throw err;
      });
      return coreTodoLoad;
    }

    async function _importCoreTodoElements() {
      if (customElements.get("ha-panel-todo") && customElements.get("hui-card")) return;

      // A direct cold load of /better-todo has not imported HA's To-do panel
      // yet. Ask the same panel resolver used by the app shell to import it
      // without navigating away. That module registers hui-card, the core
      // todo-list card, and every UI element used by the native panel.
      await customElements.whenDefined("partial-panel-resolver");
      const resolver = document.createElement("partial-panel-resolver");
      const getRoutes = resolver._getRoutes || resolver.getRoutes;
      if (getRoutes) {
        const panel = { component_name: "todo", url_path: "todo" };
        let routes = getRoutes.call(resolver, { todo: panel });
        // Older HA releases accepted an array instead of the panel map.
        if (!routes?.routes?.todo) {
          routes = getRoutes.call(resolver, [panel]);
        }
        await routes?.routes?.todo?.load?.();
      }
      if (!customElements.get("hui-card")) {
        throw new Error("Home Assistant's core To-do card is unavailable");
      }
    }

    // ═══════════════════════════════════════════════════════════════════════════
    // BetterTodoTaskDialog
    // Custom create/edit dialog with Better ToDo-specific fields (recurrence).
    // ═══════════════════════════════════════════════════════════════════════════
    const _assignmentLabels = {
      en: ["Assigned to", "Unassigned", "Unavailable user", "Could not load users"],
      es: ["Asignar a", "Sin asignar", "Usuario no disponible", "No se pudieron cargar los usuarios"],
      de: ["Zugewiesen an", "Nicht zugewiesen", "Benutzer nicht verfügbar", "Benutzer konnten nicht geladen werden"],
      fr: ["Attribuer à", "Non attribué", "Utilisateur indisponible", "Impossible de charger les utilisateurs"],
      pt: ["Atribuir a", "Sem atribuição", "Utilizador indisponível", "Não foi possível carregar os utilizadores"],
    };
    const _assignmentText = (hass) =>
      _assignmentLabels[hass?.locale?.language?.split("-")[0]] || _assignmentLabels.en;
    const _quickTagLabels = {
      en: {
        help: "Quick tag help",
        task: "Natural: tomorrow at 21:00 · every Monday · Monday Wednesday and Friday. Tags: !2 priority · +Ana assignee · *tomorrow due · **tuesday repeat · @Office location · // note",
        shopping: 'Natural: olives 250 g. Tags: #2 quantity · @fruit-and-vegetables category · // note. Type @ for suggestions; arrows + Enter select, Esc closes.',
        priority: "Priority", noPriority: "No priority", highest: "highest", lowest: "lowest",
      },
      es: {
        help: "Ayuda de tags rápidos",
        task: "Natural: mañana a las 21:00 · todos los lunes · lunes miércoles y viernes. Tags: !2 prioridad · +Edison responsable · *mañana vencimiento · **martes repetición · @Oficina ubicación · // nota",
        shopping: 'Natural: aceitunas 250 g. Añade #2 para la cantidad, @conservas o @frutas-y-verduras para la categoría, o // seguido de una nota. Escribe @ para ver sugerencias; flechas y Enter seleccionan, Esc cierra.',
        priority: "Prioridad", noPriority: "Sin prioridad", highest: "máxima", lowest: "mínima",
      },
      de: {
        help: "Hilfe zu Schnell-Tags",
        task: "!2 Priorität · +Ana Zuweisung · *tomorrow fällig · **tuesday Wiederholung · @Büro Ort · // Notiz",
        shopping: '#2 Menge · @obst-und-gemuse Kategorie · // Notiz. @ zeigt Vorschläge; Pfeiltasten + Enter wählen, Esc schließt.',
        priority: "Priorität", noPriority: "Keine Priorität", highest: "höchste", lowest: "niedrigste",
      },
      fr: {
        help: "Aide sur les tags rapides",
        task: "!2 priorité · +Ana responsable · *tomorrow échéance · **tuesday répétition · @Bureau lieu · // note",
        shopping: '#2 quantité · @fruits-et-legumes catégorie · // note. @ affiche les suggestions ; flèches + Entrée sélectionnent, Échap ferme.',
        priority: "Priorité", noPriority: "Sans priorité", highest: "maximale", lowest: "minimale",
      },
      pt: {
        help: "Ajuda de tags rápidas",
        task: "!2 prioridade · +Ana responsável · *tomorrow prazo · **tuesday repetição · @Escritório local · // nota",
        shopping: '#2 quantidade · @frutas-e-legumes categoria · // nota. @ mostra sugestões; setas + Enter selecionam, Esc fecha.',
        priority: "Prioridade", noPriority: "Sem prioridade", highest: "máxima", lowest: "mínima",
      },
    };
    const _quickTagText = (hass) =>
      _quickTagLabels[hass?.locale?.language?.split("-")[0]] || _quickTagLabels.en;

    function _setQuickTagHelp(button, open) {
      button.setAttribute("aria-expanded", String(open));
      button.nextElementSibling.hidden = !open;
    }

    function _quickTagHelp(hass, id, text) {
      return html`
        <span class="quick-tag-help"
          @pointerenter=${({ currentTarget, pointerType }) => {
            if (pointerType === "mouse") _setQuickTagHelp(currentTarget.firstElementChild, true);
          }}
          @pointerleave=${({ currentTarget, pointerType }) => {
            if (pointerType === "mouse") _setQuickTagHelp(currentTarget.firstElementChild, false);
          }}>
          <button type="button" aria-label=${_quickTagText(hass).help}
            aria-controls=${id} aria-expanded="false"
            @click=${({ currentTarget }) => _setQuickTagHelp(currentTarget, currentTarget.nextElementSibling.hidden)}
            @blur=${({ currentTarget }) => _setQuickTagHelp(currentTarget, false)}
            @keydown=${(event) => {
              const button = event.currentTarget;
              if (event.key !== "Escape" || button.nextElementSibling.hidden) return;
              event.preventDefault();
              event.stopPropagation();
              _setQuickTagHelp(button, false);
            }}><span aria-hidden="true">?</span></button>
          <span class="quick-tag-help-text" id=${id} hidden>${text}</span>
        </span>
      `;
    }

    const _quickTagHelpStyles = css`
      .quick-tag-field {
        position: relative; display: grid; grid-template-columns: minmax(0, 1fr) auto;
        align-items: end; gap: 8px;
      }
      .quick-tag-help > button {
        display: grid; place-items: center; inline-size: 36px; block-size: 42px; padding: 0;
        border: 1px solid var(--bt-border, var(--divider-color)); border-radius: 10px;
        background: var(--bt-surface, var(--card-background-color)); color: inherit; cursor: pointer;
      }
      .quick-tag-help > button span {
        display: grid; place-items: center; box-sizing: border-box;
        inline-size: 18px; block-size: 18px; border: 1px solid currentColor; border-radius: 50%;
        font-size: .75rem; font-weight: 650; line-height: 1;
      }
      .quick-tag-help-text {
        position: absolute; z-index: 2; inset-block-start: 100%; inset-inline-end: 0;
        box-sizing: border-box; inline-size: min(24rem, 100%); padding: 10px 12px;
        border: 1px solid var(--bt-border, var(--divider-color)); border-radius: 10px;
        background: var(--bt-surface, var(--card-background-color)); color: inherit;
        box-shadow: 0 4px 16px #0003; font-size: .85rem; line-height: 1.5; overflow-wrap: anywhere;
      }
      .quick-entry .quick-tag-help-text { inset-block-start: 42px; }
    `;

    class BetterTodoTaskDialog extends LitElement {
      static get properties() {
        return {
          hass:      { attribute: false },
          entityId:  { type: String },
          users:     { attribute: false },
          supportsAssignment: { type: Boolean },
          usersError: { type: Boolean },
          _assignee: { state: true },
          _priority: { state: true },
          _open:     { state: true },
          _item:     { state: true },
          _summary:  { state: true },
          _dueDate:  { state: true },
          _dueTime:  { state: true },
          _notes:    { state: true },
          _preset:   { state: true },
          _weekdays: { state: true },
          _customMode: { state: true },
          _intervalNumber: { state: true },
          _intervalUnit: { state: true },
          _patternOrdinal: { state: true },
          _patternDays: { state: true },
          _endMode: { state: true },
          _endDate: { state: true },
          _endCount: { state: true },
          _saving:   { state: true },
          _error:    { state: true },
        };
      }

      constructor() {
        super();
        this._open     = false;
        this._item     = null;
        this._summary  = "";
        this._priority = "";
        this._dueDate  = "";
        this._dueTime  = "";
        this._notes    = "";
        this._preset   = "none";
        this._weekdays = [];
        this._resetRecurrenceControls();
        this._saving   = false;
        this._error    = "";
      }

      _resetRecurrenceControls() {
        this._customMode = "time";
        this._intervalNumber = "1";
        this._intervalUnit = "days";
        this._patternOrdinal = "1";
        this._patternDays = [];
        this._endMode = "never";
        this._endDate = "";
        this._endCount = "10";
      }

      // Public API called by BetterTodoTaskList.
      openCreate() {
        this._item     = null;
        this._assignee = "";
        this._priority = "";
        this._summary  = "";
        this._dueDate  = "";
        this._dueTime  = "";
        this._notes    = "";
        this._preset   = "none";
        this._weekdays = [];
        this._resetRecurrenceControls();
        this._saving   = false;
        this._error    = "";
        this._open     = true;
      }

      openEdit(item, rrule, assignee, priority) {
        this._item = item;
        this._assignee = assignee || "";
        this._initialAssignee = this._assignee;
        this._priority = priority ? String(priority) : "";
        this._initialPriority = this._priority;
        this._summary = item.summary || "";
        const dueStr = item.due ? String(item.due) : "";
        if (dueStr.includes("T")) {
          const [d, t] = dueStr.split("T");
          this._dueDate = d;
          this._dueTime = (t || "").substring(0, 5);
        } else {
          this._dueDate = dueStr.substring(0, 10);
          this._dueTime = "";
        }
        this._notes = item.description || "";
        const p = _parseRrule(rrule);
        this._preset   = p.preset;
        this._weekdays = p.weekdays;
        this._customMode = p.customMode;
        this._intervalNumber = p.intervalNumber;
        this._intervalUnit = p.intervalUnit;
        this._patternOrdinal = p.patternOrdinal;
        this._patternDays = p.patternDays;
        this._endMode = p.endMode;
        this._endDate = p.endDate;
        this._endCount = p.endCount;
        this._initialEdit = {
          summary: this._summary.trim(),
          notes: this._notes.trim(),
          dueDate: this._dueDate,
          dueTime: this._dueTime,
          recurrence: this._getRecurrenceRule(),
        };
        this._saving   = false;
        this._error    = "";
        this._open     = true;
      }

      _close() {
        if (this._saving) return;
        this._open = false;
      }

      async _remove() {
        if (this._saving || !this._item?.uid || !_confirmItemDeletion(this.hass, this._item)) return;
        this._saving = true;
        this._error = "";
        try {
          await this.hass.callService("todo", "remove_item", {
            entity_id: this.entityId, item: this._item.uid,
          });
          this._open = false;
          this.dispatchEvent(new CustomEvent("item-saved"));
        } catch (err) {
          this._error = err?.message || this.hass.localize("ui.common.error") || "Could not delete task.";
        } finally {
          this._saving = false;
        }
      }

      updated(changedProps) {
        super.updated(changedProps);
        if (!changedProps.has("_open")) return;
        if (this._open) {
          this._previousFocus = this.getRootNode().activeElement;
          this.shadowRoot.querySelector("#better-todo-task-name")?.focus();
        } else {
          this._previousFocus?.focus();
          this._previousFocus = undefined;
        }
      }

      _dialogKeydown(event) {
        if (event.key === "Escape") {
          event.stopPropagation();
          this._close();
        }
        if (event.key !== "Tab") return;
        const controls = [...this.shadowRoot.querySelectorAll(
          "button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled])"
        )];
        const first = controls[0];
        const last = controls.at(-1);
        if (event.shiftKey && event.target === first) {
          event.preventDefault();
          last?.focus();
        } else if (!event.shiftKey && event.target === last) {
          event.preventDefault();
          first?.focus();
        }
      }

      _clickOverlay(e) {
        if (e.target === e.currentTarget) this._close();
      }

      _toggleDay(day) {
        this._weekdays = this._weekdays.includes(day)
          ? this._weekdays.filter((d) => d !== day)
          : [...this._weekdays, day];
      }

      _getRecurrenceRule() {
        return _buildRrule(this._preset, this._weekdays, {
          customMode: this._customMode,
          intervalNumber: this._intervalNumber,
          intervalUnit: this._intervalUnit,
          patternOrdinal: this._patternOrdinal,
          patternDays: this._patternDays,
          endMode: this._endMode,
          endDate: this._endDate,
          endCount: this._endCount,
        });
      }

      async _save() {
        const summary = this._summary.trim();
        if (!summary || this._saving) return;
        this._saving = true;
        this._error = "";

        const rruleStr = this._getRecurrenceRule();
        const notes = this._notes.trim();
        const createSummary = this._priority ? `!${this._priority} ${summary}` : summary;

        try {
          if (this._item) {
            const target = { entity_id: this.entityId, item: this._item.uid };
            const changes = {};
            const initial = this._initialEdit;
            if (summary !== initial.summary) changes.rename = summary;
            if (notes !== initial.notes) changes.description = notes;
            if (this._dueDate !== initial.dueDate || this._dueTime !== initial.dueTime) {
              if (this._dueDate && this._dueTime) {
                changes.due_datetime = `${this._dueDate}T${this._dueTime}:00`;
              } else {
                changes.due_date = this._dueDate || null;
              }
            }
            if (Object.keys(changes).length) {
              await this.hass.callService("todo", "update_item", { ...target, ...changes });
            }
            if (rruleStr !== initial.recurrence) {
              await this.hass.callService("better_todo", "set_task_recurrence", {
                ...target, rrule: rruleStr || null,
              });
            }
            if (this.supportsAssignment && this._assignee !== this._initialAssignee) {
              await this.hass.callService("better_todo", "set_task_assignee", {
                ...target, user_id: this._assignee || null,
              });
            }
            if (this._priority !== this._initialPriority) {
              await this.hass.callService("better_todo", "set_task_priority", {
                ...target, priority: this._priority ? Number(this._priority) : null,
              });
            }
          } else if (this.supportsAssignment && (this._assignee || rruleStr)) {
            const data = {
              entity_id: this.entityId,
              summary: createSummary,
              description: notes,
            };
            if (this._assignee) data.user_id = this._assignee;
            if (this._dueDate && this._dueTime) data.due_datetime = `${this._dueDate}T${this._dueTime}:00`;
            else if (this._dueDate) data.due_date = this._dueDate;
            if (rruleStr) data.rrule = rruleStr;
            await this.hass.callService("better_todo", "add_assigned_task", data);
          } else {
            const cr = {
              entity_id:   this.entityId,
              item:        createSummary,
              description: notes,
            };
            if (this._dueDate) {
              if (this._dueTime) cr.due_datetime = `${this._dueDate}T${this._dueTime}:00`;
              else               cr.due_date     = this._dueDate;
            }
            await this.hass.callService("todo", "add_item", cr);

          }

          this._saving = false;
          this._open   = false;
          this.dispatchEvent(new CustomEvent("item-saved"));
        } catch (err) {
          this._error  = err?.message || "Error saving task. Please try again.";
          this._saving = false;
        }
      }

      render() {
        if (!this._open) return html``;

        const isCreate = !this._item;
        const L = (k, fb) => this.hass?.localize(k) || fb;
        const [assignLabel, unassigned, unavailableUser, usersErrorLabel] = _assignmentText(this.hass);
        const users = this.users || [];

        // Short day labels built from the browser's Intl API for locale-aware names.
        // Jan 4–10 2021 is Mon–Sun; we reorder to MO–SU (Mon first).
        const _locale = this.hass?.locale?.language || navigator.language || "en";
        const _fmt = (d) =>
          new Date(2021, 0, d).toLocaleDateString(_locale, { weekday: "short" });
        const DAYS = [
          { k: "MO", label: _fmt(4) },
          { k: "TU", label: _fmt(5) },
          { k: "WE", label: _fmt(6) },
          { k: "TH", label: _fmt(7) },
          { k: "FR", label: _fmt(8) },
          { k: "SA", label: _fmt(9) },
          { k: "SU", label: _fmt(10) },
        ];

        return html`
          <div class="overlay" @click=${(e) => this._clickOverlay(e)}>
            <div class="dialog" role="dialog" aria-modal="true" aria-labelledby="better-todo-dialog-title"
              @keydown=${this._dialogKeydown}>
              <div class="dlg-header">
                <span id="better-todo-dialog-title" class="dlg-title">
                  ${isCreate
                    ? L("ui.panel.todo.action.add_item", "Add task")
                    : L("ui.common.edit", "Edit")}
                </span>
                <button type="button" class="close-dialog"
                  aria-label=${L("ui.common.close", "Close")}
                  @click=${() => this._close()}
                  ?disabled=${this._saving}
                >${_icon("xmark")}</button>
              </div>

              <div class="dlg-body">
                <!-- Task name -->
                <div class="field">
                  <label class="lbl" for="better-todo-task-name">
                    ${L("ui.components.todo-list-item.summary", "Task name")}
                    <span class="req">*</span>
                  </label>
                  <div class=${isCreate ? "quick-tag-field" : ""}>
                    <input
                      id="better-todo-task-name"
                      class="inp"
                      type="text"
                      .value=${this._summary}
                      @input=${(e) => { this._summary = e.target.value; }}
                      ?disabled=${this._saving}
                      autocomplete="off"
                    />
                    ${isCreate ? _quickTagHelp(this.hass, "task-create-help", _quickTagText(this.hass).task) : ""}
                  </div>
                </div>

                ${this.supportsAssignment ? html`
                  <div class="field">
                    <label class="lbl" for="task-assignee">${assignLabel}</label>
                    <select id="task-assignee" class="inp sel"
                      @change=${(e) => { this._assignee = e.target.value; }}
                      ?disabled=${this._saving}>
                      <option value="" ?selected=${!this._assignee}>${unassigned}</option>
                      ${this._assignee && !users.some((user) => user.id === this._assignee)
                        ? html`<option value=${this._assignee} selected>${unavailableUser}</option>`
                        : ""}
                      ${users.map((user) => html`
                        <option value=${user.id} ?selected=${this._assignee === user.id}>${user.name}</option>
                      `)}
                    </select>
                    ${this.usersError ? html`<span role="status">${usersErrorLabel}</span>` : ""}
                  </div>
                ` : ""}

                <div class="field">
                  <label class="lbl" for="task-priority">${_quickTagText(this.hass).priority}</label>
                  <select id="task-priority" class="inp sel"
                    @change=${(e) => { this._priority = e.target.value; }}
                    ?disabled=${this._saving}>
                    <option value="" ?selected=${!this._priority}>${_quickTagText(this.hass).noPriority}</option>
                    ${Array.from({ length: 5 }, (_, index) => index + 1).map((priority) => html`
                      <option value=${priority} ?selected=${this._priority === String(priority)}>
                        ${priority}${priority === 1 ? ` — ${_quickTagText(this.hass).highest}` :
                          priority === 5 ? ` — ${_quickTagText(this.hass).lowest}` : ""}
                      </option>
                    `)}
                  </select>
                </div>

                <!-- Due date -->
                <div class="field">
                  <label class="lbl">
                    ${L("ui.components.todo-list-item.due_date", "Due date")}
                  </label>
                  <input
                    class="inp"
                    type="date"
                    .value=${this._dueDate}
                    @input=${(e) => { this._dueDate = e.target.value; }}
                    ?disabled=${this._saving}
                  />
                </div>

                <!-- Due time (only visible when a date has been entered) -->
                ${this._dueDate ? html`
                  <div class="field">
                    <label class="lbl">${L("ui.common.time", "Time")}</label>
                    <input
                      class="inp"
                      type="time"
                      .value=${this._dueTime}
                      @input=${(e) => { this._dueTime = e.target.value; }}
                      ?disabled=${this._saving}
                    />
                  </div>
                ` : ""}

                <!-- Notes -->
                <div class="field">
                  <label class="lbl">
                    ${L("ui.components.calendar.event.description", "Notes")}
                  </label>
                  <textarea
                    class="inp textarea"
                    rows="3"
                    .value=${this._notes}
                    @input=${(e) => { this._notes = e.target.value; }}
                    ?disabled=${this._saving}
                  ></textarea>
                </div>

                <!-- Recurrence preset -->
                <div class="field">
                  <label class="lbl">
                    ${L("ui.components.calendar.event.recurrence.repeat", "Repeat")}
                  </label>
                  <select
                    class="inp sel"
                    @change=${(e) => { this._preset = e.target.value; }}
                    ?disabled=${this._saving}
                  >
                    <option value="none"    ?selected=${this._preset === "none"}>
                      ${L("ui.components.calendar.event.recurrence.no_repeat", "None")}
                    </option>
                    <option value="daily"   ?selected=${this._preset === "daily"}>
                      ${L("ui.components.calendar.event.recurrence.daily", "Daily")}
                    </option>
                    <option value="weekly"  ?selected=${this._preset === "weekly"}>
                      ${L("ui.components.calendar.event.recurrence.weekly", "Weekly")}
                    </option>
                    <option value="monthly" ?selected=${this._preset === "monthly"}>
                      ${L("ui.components.calendar.event.recurrence.monthly", "Monthly")}
                    </option>
                    <option value="yearly"  ?selected=${this._preset === "yearly"}>
                      ${L("ui.components.calendar.event.recurrence.yearly", "Yearly")}
                    </option>
                    <option value="custom"  ?selected=${this._preset === "custom"}>
                      ${L("ui.components.calendar.event.recurrence.custom", "Custom")}
                    </option>
                  </select>
                </div>

                <!-- Weekday picker (only for Weekly) -->
                ${this._preset === "weekly" ? html`
                  <div class="field">
                    <label class="lbl">
                      ${L("ui.components.calendar.event.repeat.on", "On")}
                    </label>
                    <div class="days">
                      ${DAYS.map((d) => html`
                        <button
                          type="button"
                          class="day ${this._weekdays.includes(d.k) ? "day--on" : ""}"
                          @click=${() => this._toggleDay(d.k)}
                          ?disabled=${this._saving}
                        >${d.label}</button>
                      `)}
                    </div>
                  </div>
                ` : ""}

                <!-- Friendly custom recurrence builder -->
                ${this._preset === "custom" ? html`
                  <div class="field">
                    <label class="lbl">${L("ui.common.type", "Repeat by")}</label>
                    <select
                      class="inp sel"
                      @change=${(e) => { this._customMode = e.target.value; }}
                      ?disabled=${this._saving}
                    >
                      <option value="time" ?selected=${this._customMode === "time"}>
                        ${L("ui.components.calendar.event.recurrence.interval", "Time interval")}
                      </option>
                      <option value="pattern" ?selected=${this._customMode === "pattern"}>
                        ${L("ui.components.calendar.event.recurrence.pattern", "Pattern")}
                      </option>
                    </select>
                  </div>

                  ${this._customMode === "time" ? html`
                    <div class="field">
                      <label class="lbl">${L("ui.components.calendar.event.recurrence.every", "Every")}</label>
                      <div class="inline-fields">
                        <input
                          class="inp compact-number"
                          type="number"
                          min="1"
                          .value=${this._intervalNumber}
                          @input=${(e) => { this._intervalNumber = e.target.value; }}
                          ?disabled=${this._saving}
                        />
                        <select
                          class="inp sel"
                          @change=${(e) => { this._intervalUnit = e.target.value; }}
                          ?disabled=${this._saving}
                        >
                          <option value="days" ?selected=${this._intervalUnit === "days"}>${L("ui.components.calendar.event.recurrence.days", "Days")}</option>
                          <option value="weeks" ?selected=${this._intervalUnit === "weeks"}>${L("ui.components.calendar.event.recurrence.weeks", "Weeks")}</option>
                          <option value="months" ?selected=${this._intervalUnit === "months"}>${L("ui.components.calendar.event.recurrence.months", "Months")}</option>
                          <option value="years" ?selected=${this._intervalUnit === "years"}>${L("ui.components.calendar.event.recurrence.years", "Years")}</option>
                        </select>
                      </div>
                    </div>
                  ` : html`
                    <div class="field">
                      <label class="lbl">${L("ui.components.calendar.event.recurrence.occurrence", "Occurrence")}</label>
                      <select
                        class="inp sel"
                        @change=${(e) => { this._patternOrdinal = e.target.value; }}
                        ?disabled=${this._saving}
                      >
                        <option value="1" ?selected=${this._patternOrdinal === "1"}>${L("ui.common.first", "First")}</option>
                        <option value="2" ?selected=${this._patternOrdinal === "2"}>${L("ui.common.second", "Second")}</option>
                        <option value="3" ?selected=${this._patternOrdinal === "3"}>${L("ui.common.third", "Third")}</option>
                        <option value="4" ?selected=${this._patternOrdinal === "4"}>${L("ui.common.fourth", "Fourth")}</option>
                        <option value="-1" ?selected=${this._patternOrdinal === "-1"}>${L("ui.common.last", "Last")}</option>
                      </select>
                    </div>
                    <div class="field">
                      <label class="lbl">${L("ui.components.calendar.event.repeat.on", "Weekdays")}</label>
                      <select
                        class="inp multi-select"
                        multiple
                        size="7"
                        @change=${(e) => {
                          this._patternDays = [...e.target.selectedOptions].map(
                            (option) => option.value
                          );
                        }}
                        ?disabled=${this._saving}
                      >
                        ${DAYS.map((d) => html`
                          <option value=${d.k} ?selected=${this._patternDays.includes(d.k)}>
                            ${d.label}
                          </option>
                        `)}
                      </select>
                    </div>
                  `}
                ` : ""}

                ${this._preset !== "none" ? html`
                  <div class="field">
                    <label class="lbl">${L("ui.components.calendar.event.recurrence.ends", "Ends")}</label>
                    <select
                      class="inp sel"
                      @change=${(e) => { this._endMode = e.target.value; }}
                      ?disabled=${this._saving}
                    >
                      <option value="never" ?selected=${this._endMode === "never"}>${L("ui.components.calendar.event.recurrence.never", "Never")}</option>
                      <option value="date" ?selected=${this._endMode === "date"}>${L("ui.components.calendar.event.recurrence.on_date", "On a date")}</option>
                      <option value="count" ?selected=${this._endMode === "count"}>${L("ui.components.calendar.event.recurrence.after_count", "After a number of repetitions")}</option>
                    </select>
                  </div>
                  ${this._endMode === "date" ? html`
                    <div class="field">
                      <label class="lbl">${L("ui.components.calendar.event.recurrence.end_date", "End date")}</label>
                      <input class="inp" type="date" .value=${this._endDate}
                        @input=${(e) => { this._endDate = e.target.value; }}
                        ?disabled=${this._saving} />
                    </div>
                  ` : ""}
                  ${this._endMode === "count" ? html`
                    <div class="field">
                      <label class="lbl">${L("ui.components.calendar.event.recurrence.repetitions", "Repetitions")}</label>
                      <input class="inp" type="number" min="1" .value=${this._endCount}
                        @input=${(e) => { this._endCount = e.target.value; }}
                        ?disabled=${this._saving} />
                    </div>
                  ` : ""}
                ` : ""}

                ${this._error ? html`<p class="err">${this._error}</p>` : ""}
              </div>

              <div class="dlg-actions">
                ${!isCreate ? html`
                  <button type="button" class="btn btn-ghost btn-delete"
                    @click=${this._remove} ?disabled=${this._saving}>
                    ${L("ui.common.delete", "Delete")}
                  </button>
                ` : ""}
                <button
                  class="btn btn-ghost"
                  @click=${() => this._close()}
                  ?disabled=${this._saving}
                >
                  ${L("ui.common.cancel", "Cancel")}
                </button>
                <button
                  class="btn btn-primary"
                  @click=${() => this._save()}
                  ?disabled=${!this._summary.trim() || this._saving
                    || (this._preset === "custom" && this._customMode === "pattern"
                      && !this._patternDays.length)
                    || (this._preset !== "none" && this._endMode === "date"
                      && !this._endDate)}
                >
                  ${this._saving
                    ? "…"
                    : isCreate
                      ? L("ui.common.add", "Add")
                      : L("ui.common.save", "Save")}
                </button>
              </div>
            </div>
          </div>
        `;
      }

      static get styles() {
        return [_quickTagHelpStyles, css`
          :host { display: contents; }

          .overlay {
            position: fixed;
            inset: 0;
            background: rgba(0, 0, 0, 0.48);
            z-index: 10;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 16px;
            box-sizing: border-box;
          }

          .dialog {
            width: 100%;
            max-width: 480px;
            max-height: calc(100vh - 32px);
            display: flex;
            flex-direction: column;
            overflow: hidden;
            border-radius: var(--ha-card-border-radius, 12px);
            background: var(--bt-surface, var(--card-background-color, white));
            box-shadow: 0 20px 60px #0004;
          }

          .close-dialog {
            display: grid; place-items: center; width: 42px; height: 42px;
            border: 0; border-radius: 9px; background: transparent;
            color: var(--bt-editor-ink, var(--primary-text-color)); font-size: 20px; cursor: pointer;
          }

          .dlg-header {
            display: flex;
            align-items: center;
            padding: 16px 8px 0 20px;
            flex-shrink: 0;
          }

          .dlg-title {
            flex: 1;
            font-size: 1.2rem;
            font-weight: 500;
            color: var(--bt-editor-ink, var(--primary-text-color));
          }

          .dlg-body {
            padding: 12px 20px 8px;
            overflow-y: auto;
            flex: 1;
            display: flex;
            flex-direction: column;
            gap: 14px;
          }

          .field {
            display: flex;
            flex-direction: column;
            gap: 4px;
          }

          .lbl {
            font-size: 0.73rem;
            font-weight: 500;
            letter-spacing: 0.04em;
            text-transform: uppercase;
            color: var(--bt-editor-muted, var(--secondary-text-color));
          }

          .req {
            color: var(--bt-overdue, var(--error-color, #b00020));
            margin-left: 2px;
          }

          .inp {
            width: 100%;
            padding: 8px 12px;
            border: 1px solid var(--bt-editor-border, var(--divider-color, rgba(0, 0, 0, 0.12)));
            border-radius: 8px;
            background: var(--bt-editor-neutral, var(--input-fill-color, var(--secondary-background-color, #f5f5f5)));
            color: var(--bt-editor-ink, var(--primary-text-color));
            font-size: 0.95rem;
            font-family: inherit;
            box-sizing: border-box;
            outline: none;
            transition: border-color 0.15s;
            -webkit-appearance: none;
          }

          .inp:focus { border-color: var(--bt-editor-accent, var(--primary-color)); }

          .inp:disabled { opacity: 0.55; }

          .textarea {
            resize: vertical;
            min-height: 64px;
          }

          .sel { cursor: pointer; }

          .inline-fields {
            display: grid;
            grid-template-columns: minmax(88px, 0.35fr) 1fr;
            gap: 8px;
          }

          .compact-number { min-width: 0; }

          .multi-select {
            min-height: 150px;
            padding: 4px;
          }

          .multi-select option {
            padding: 7px 9px;
            border-radius: 5px;
          }

          .days {
            display: flex;
            gap: 6px;
            flex-wrap: wrap;
          }

          .day {
            padding: 4px 10px;
            border: 1px solid var(--bt-editor-border, var(--divider-color, rgba(0, 0, 0, 0.12)));
            border-radius: 16px;
            background: transparent;
            color: var(--bt-editor-ink, var(--primary-text-color));
            cursor: pointer;
            font-size: 0.82rem;
            font-family: inherit;
            transition: background 0.12s, border-color 0.12s;
          }

          .day--on {
            background: var(--bt-editor-primary, var(--primary-color));
            color: var(--bt-editor-on-primary, var(--text-primary-color, #fff));
            border-color: var(--bt-editor-primary, var(--primary-color));
          }

          .day:disabled { opacity: 0.5; cursor: default; }

          .err {
            color: var(--bt-overdue, var(--error-color, #b00020));
            font-size: 0.85rem;
            margin: 0;
          }

          .dlg-actions {
            display: flex;
            flex-wrap: wrap;
            justify-content: flex-end;
            padding: 8px 20px 16px;
            gap: 8px;
            flex-shrink: 0;
          }

          .dlg-actions .btn-delete {
            margin-inline-end: auto;
            color: var(--bt-overdue, var(--error-color, #b00020));
          }

          .btn {
            padding: 8px 20px;
            border: none;
            border-radius: 8px;
            cursor: pointer;
            font-size: 0.88rem;
            font-family: inherit;
            font-weight: 500;
            transition: opacity 0.12s, background 0.12s;
          }

          .btn:disabled { opacity: 0.45; cursor: default; }

          .btn-ghost {
            background: transparent;
            color: var(--bt-editor-ink, var(--primary-text-color));
          }

          .btn-ghost:hover:not(:disabled) { background: var(--bt-editor-neutral, var(--secondary-background-color)); }

          .btn-primary {
            background: var(--bt-editor-primary, var(--primary-color));
            color: var(--bt-editor-on-primary, var(--text-primary-color, #fff));
          }

          .btn-primary:hover:not(:disabled) { opacity: 0.85; }
        `];
      }
    }

    customElements.define("better-todo-task-dialog-v1710", BetterTodoTaskDialog);

    // ═══════════════════════════════════════════════════════════════════════════
    // BetterTodoTaskList
    // Mirrors HA's ha-todo-list behaviour; opens BetterTodoTaskDialog for
    // create/edit instead of HA's built-in dialog.
    // ═══════════════════════════════════════════════════════════════════════════
    class BetterTodoTaskList extends LitElement {
      static get properties() {
        return {
          hass:     { attribute: false },
          entityId: { type: String },
          hideCompleted: { type: Boolean },
          completionPreferences: { attribute: false },
          canConfigure: { type: Boolean },
          _items:   { state: true },
          _loading: { state: true },
          _itemsError: { state: true },
          _card:    { state: true },
          _users:   { state: true },
          _usersError: { state: true },
          _actionError: { state: true },
          _quickEntryError: { state: true },
          _dragging: { state: true },
        };
      }

      constructor() {
        super();
        this._items = [];
        this._loading = true;
        this._itemsError = false;
        this._card = null;
        this._stateKey = null;
        this._fetchSequence = 0;
        this._cardSequence = 0;
        this._users = [];
        this._usersError = false;
        this._actionError = "";
        this._usersSequence = 0;
        this._pendingItems = new Set();
        this._quickEntryPending = new Set();
        this._drag = new BoardDrag(this, (uid, assignee) => this._moveTaskToColumn(uid, assignee));
        this._refreshDeadlines = () => {
          this.requestUpdate();
          this._scheduleDeadlineRefresh();
        };
      }

      connectedCallback() {
        super.connectedCallback();
        document.addEventListener("visibilitychange", this._refreshDeadlines);
        this._refreshDeadlines();
        if (this.hasUpdated) {
          _startItemSubscription(this);
          this._fetchItems();
        }
      }

      disconnectedCallback() {
        super.disconnectedCallback();
        document.removeEventListener("visibilitychange", this._refreshDeadlines);
        this._drag.reset();
        clearTimeout(this._deadlineTimer);
        _stopItemSubscription(this);
        this._fetchSequence++;
      }

      async _fetchItems() {
        if (!this.hass || !this.entityId) return;
        const entityId = this.entityId;
        const fetchSequence = ++this._fetchSequence;
        try {
          const res = await this.hass.callWS({
            type: "todo/item/list", entity_id: entityId,
          });
          if (fetchSequence === this._fetchSequence && entityId === this.entityId) {
            this._items = res?.items || [];
            this._itemsError = false;
          }
        } catch {
          if (fetchSequence === this._fetchSequence && entityId === this.entityId) {
            this._itemsError = true;
          }
        } finally {
          if (fetchSequence === this._fetchSequence && entityId === this.entityId) {
            this._loading = false;
          }
        }
      }

      async _setupCoreCard() {
        if (!this.entityId) return;
        const entityId = this.entityId;
        const cardSequence = ++this._cardSequence;
        this._card = null;
        try {
          await _loadCoreTodoElements();
          this.hass?.loadFragmentTranslation?.("lovelace");
          const card = document.createElement("hui-card");
          card.config = {
            type: "todo-list",
            entity: entityId,
            hide_completed: this.hideCompleted,
          };
          if (cardSequence !== this._cardSequence || entityId !== this.entityId) return;
          card.hass = this.hass;
          this._card = card;
        } catch (err) {
          console.error("Unable to load Home Assistant's To-do list card", err);
        }
      }

      updated(changedProps) {
        super.updated(changedProps);
        if (changedProps.has("_items") || changedProps.has("hass") || changedProps.has("entityId") ||
          changedProps.has("hideCompleted") || changedProps.has("completionPreferences")) {
          this._scheduleDeadlineRefresh();
        }
        // Full reset when the displayed list changes.
        if (changedProps.has("entityId")) {
          this.shadowRoot?.querySelector("form.quick-entry")?.reset();
          this._quickEntryError = "";
          this._fetchSequence++;
          this._cardSequence++;
          this._card = null;
          this._items = [];
          this._loading = true;
          this._itemsError = false;
          this._stateKey = null;
          this._users = [];
          this._usersError = false;
          this._actionError = "";
          this._usersSequence++;
          this._pendingItems = new Set();
          this._drag.reset();
          if (!this._supportsAssignment) this._setupCoreCard();
        }
        if (changedProps.has("entityId") ||
          (changedProps.has("hass") && changedProps.get("hass")?.connection !== this.hass?.connection)) {
          _startItemSubscription(this);
        }
        // Re-fetch whenever the entity's state fingerprint changes (e.g. an item
        // was added / completed / deleted from outside this panel).
        if (this.hass && (changedProps.has("hass") || changedProps.has("entityId"))) {
          const s = this.hass.states[this.entityId];
          // last_changed does not move for attribute-only/item-detail updates.
          // last_updated ensures those external edits refresh the card too.
          const key = s ? `${s.last_updated}|${s.state}` : null;
          if (changedProps.has("entityId") || key !== this._stateKey) {
            this._stateKey = key;
            this._fetchItems();
          }
        }
        if (changedProps.has("hass") && this._card) {
          this._card.hass = this.hass;
        }
        if (changedProps.has("hideCompleted") && this._card) {
          this._card.config = { ...this._card.config, hide_completed: this.hideCompleted };
        }
        if (
          this._supportsAssignment &&
          (changedProps.has("entityId") || (changedProps.has("hass") &&
            !_canAssignTasks(changedProps.get("hass"), this.entityId)))
        ) {
          this._loadUsers();
        }
      }

      get _assignments() {
        return this.hass?.states?.[this.entityId]?.attributes?.task_assignees;
      }

      get _priorities() {
        return this.hass?.states?.[this.entityId]?.attributes?.task_priorities;
      }

      get _supportsAssignment() {
        return _canAssignTasks(this.hass, this.entityId);
      }

      async _loadUsers() {
        if (!this._supportsAssignment) return;
        const entityId = this.entityId;
        const request = ++this._usersSequence;
        this._usersError = false;
        try {
          const users = await this.hass.callWS({ type: "better_todo/assignees", entity_id: entityId });
          if (request === this._usersSequence && entityId === this.entityId) {
            this._users = users.sort((a, b) => a.name.localeCompare(b.name, this.hass.locale?.language));
          }
        } catch {
          if (request === this._usersSequence && entityId === this.entityId) this._usersError = true;
        }
      }

      _dialog() {
        return this.shadowRoot?.querySelector("better-todo-task-dialog-v1710");
      }

      _openCreate() {
        this._loadUsers();
        this._dialog()?.openCreate();
      }

      openCreate() {
        this._openCreate();
      }

      _openEdit(item) {
        const rrule =
          this.hass?.states[this.entityId]?.attributes?.task_recurrence?.[item.uid] || "";
        this._loadUsers();
        this._dialog()?.openEdit(
          item, rrule, this._assignments?.[item.uid], this._priorities?.[item.uid]
        );
      }

      async _runTaskAction(item, action) {
        const pending = this._pendingItems;
        if (pending.has(item.uid)) return;
        const entityId = this.entityId;
        pending.add(item.uid);
        this._actionError = "";
        this.requestUpdate();
        try {
          await action({ entity_id: entityId, item: item.uid });
          if (entityId === this.entityId) await this._fetchItems();
        } catch (err) {
          if (entityId === this.entityId) this._actionError = err?.message || "Could not update task";
        } finally {
          pending.delete(item.uid);
          this.requestUpdate();
        }
      }

      _toggleTask(item) {
        const status = item.status === "completed" ? "needs_action" : "completed";
        return this._runTaskAction(item, (data) =>
          this.hass.callService("todo", "update_item", { ...data, status }));
      }

      _deleteTask(item) {
        if (this._pendingItems.has(item.uid) || !_confirmItemDeletion(this.hass, item)) return;
        return this._runTaskAction(item, (data) =>
          this.hass.callService("todo", "remove_item", data));
      }

      _moveTaskToColumn(uid, assignee) {
        if (!this._supportsAssignment || this._unavailable ||
          (assignee && !this._users.some(({ id }) => id === assignee))) return;
        const item = this._items.find((candidate) => candidate.uid === uid);
        if (!item || (this._assignments?.[uid] || "") === assignee) return;
        return this._runTaskAction(item, (data) =>
          this.hass.callService("better_todo", "set_task_assignee", {
            ...data, user_id: assignee || null,
          }));
      }

      _scheduleDeadlineRefresh() {
        clearTimeout(this._deadlineTimer);
        if (!this.isConnected || document.hidden || !this._supportsAssignment) return;
        const now = Date.now();
        // Refresh at a clock minute boundary for calendar-day rollovers, or
        // sooner if a task reaches its exact timed deadline.
        let next = now + 60_000 - (now % 60_000);
        let hasDatedTasks = false;
        for (const item of this._items) {
          const due = _parseDue(item.due);
          if (!due) continue;
          hasDatedTasks = true;
          if (!_isComplete(item) && !due.dateOnly && due.timestamp > now) {
            next = Math.min(next, due.timestamp);
          }
        }
        next = Math.min(hasDatedTasks ? next : Infinity, _nextCompletionRefresh(this, now));
        if (Number.isFinite(next)) {
          this._deadlineTimer = setTimeout(this._refreshDeadlines, Math.min(next - now, 2_147_483_647));
        }
      }

      _deadlineContext() {
        const timeZone = this.hass?.locale?.time_zone === "local"
          ? undefined : this.hass?.config?.time_zone;
        const formatter = new Intl.DateTimeFormat("en-CA", {
          year: "numeric", month: "2-digit", day: "2-digit", timeZone,
        });
        const now = Date.now();
        return { formatter, now, today: _calendarDay(formatter, now), timeZone };
      }

      _renderAssignmentColumn(assignee, title, items, index, deadlineContext) {
        const L = (key, fallback) => this.hass?.localize(key) || fallback;
        const completed = items.filter((item) => _isComplete(item) && _showCompleted(item, this, deadlineContext.now));
        const sections = new Map(_dueSections.map((section) => [section, []]));
        for (const item of items) {
          if (_isComplete(item)) continue;
          const due = _parseDue(item.due);
          sections.get(_dueSection(due, deadlineContext)).push({ item, due });
        }
        const locale = this.hass?.locale?.language;
        const priorityOf = (item) => this._priorities?.[item.uid] || 6;
        const compareTasks = (left, right) => priorityOf(left) - priorityOf(right) ||
          (left.summary || "").localeCompare(right.summary || "", locale, { sensitivity: "base" });
        for (const entries of sections.values()) {
          entries.sort((left, right) => compareTasks(left.item, right.item));
        }
        completed.sort(compareTasks);
        const remove = L("ui.common.delete", "Delete");
        const labels = _dueLabels[locale?.split("-")[0]] || _dueLabels.en;
        const renderRow = (item, due) => {
          const done = _isComplete(item);
          const notes = item.description;
          const attributes = this.hass?.states[this.entityId]?.attributes;
          const location = attributes?.task_locations?.[item.uid];
          const rrule = attributes?.task_recurrence?.[item.uid];
          const priority = this._priorities?.[item.uid];
          const recurrence = rrule && _parseRrule(rrule).preset;
          const disabled = this._unavailable || this._pendingItems.has(item.uid);
          return html`
            <li class="task-row ${done ? "completed" : ""}" .draggable=${!disabled}
              @dragstart=${(event) => this._drag.start(event, item, disabled)}
              @dragend=${() => this._drag.reset()}>
              ${_taskCheck(item, disabled, () => this._toggleTask(item))}
              <button type="button" class="task-summary" ?disabled=${disabled} @click=${() => this._openEdit(item)}>
                <span class="task-title">${item.summary}</span>
                ${!done && notes ? html`<small class="task-notes">${notes}</small>` : ""}
                ${location || (!done && (due || rrule || priority)) ? html`
                  <span class="task-tags">
                    ${location ? html`<span class="task-tag">@${location}</span>` : ""}
                    ${!done && priority ? html`<span class="task-tag priority">!${priority}</span>` : ""}
                    ${!done && due ? html`<span class="task-tag">${_icon("calendarDays")}
                      ${new Date(due.timestamp).toLocaleString(locale, {
                        day: "numeric", month: "short", year: "numeric",
                        timeZone: due.dateOnly ? "UTC" : deadlineContext.timeZone,
                        ...(!due.dateOnly ? { hour: "numeric", minute: "2-digit" } : {}),
                      })}
                    </span>` : ""}
                    ${!done && rrule ? html`<span class="task-tag repeat">${_icon("repeat")}
                      ${L(`ui.components.calendar.event.recurrence.${recurrence}`,
                        L("ui.components.calendar.event.recurrence.repeat", "Repeat"))}
                    </span>` : ""}
                  </span>
                ` : ""}
              </button>
              <div class="row-actions">
                ${this._drag.handleFor(item, disabled)}
                <button type="button" aria-label=${remove} title=${remove} ?disabled=${disabled}
                  @click=${() => this._deleteTask(item)}>${_icon("trash")}</button>
              </div>
            </li>
          `;
        };
        return html`
          <section class="assignment-column ${index ? (index % 2 ? "lilac" : "peach") : ""}" aria-label=${title}
            data-drop-target=${assignee}
            ?data-drop-disabled=${Boolean(assignee && !this._users.some(({ id }) => id === assignee))}
            @dragover=${(event) => this._drag.over(event)}
            @dragleave=${(event) => this._drag.leave(event)}
            @drop=${(event) => this._drag.drop(event)}>
            <h2>
              ${index ? html`<span class="avatar" aria-hidden="true">${Array.from(title.trim())[0]?.toLocaleUpperCase(locale)}</span>`
                : _icon("inbox")}
              ${title}
            </h2>
            ${_dueSections.map((key, position) => {
              const entries = sections.get(key);
              return entries.length ? html`
                <div class="due-section" data-due-status=${key}>
                  <h3>${labels[position]}</h3>
                  <ul>${entries.map(({ item, due }) => renderRow(item, due))}</ul>
                </div>
              ` : "";
            })}
            ${completed.length ? html`<ul>${completed.map((item) => renderRow(item))}</ul>` : ""}
            ${!items.some((item) => !_isComplete(item)) && !completed.length
              ? html`<p>${_boardText(this.hass)[7]}</p>` : ""}
          </section>
        `;
      }

      _renderAssignmentColumns(deadlineContext) {
        const [, unassigned, unavailableUser] = _assignmentText(this.hass);
        const groups = new Map();
        const unassignedItems = [];
        for (const item of this._items) {
          const assignee = this._assignments?.[item.uid];
          if (!assignee) {
            unassignedItems.push(item);
            continue;
          }
          if (!groups.has(assignee)) groups.set(assignee, []);
          groups.get(assignee).push(item);
        }
        const names = new Map(this._users.map((user) => [user.id, user.name]));
        const columns = [...groups].map(([id, items]) => [id, names.get(id) || unavailableUser, items]);
        columns.sort(([, a], [, b]) => a.localeCompare(b, this.hass.locale?.language));
        // Append empty assignees without moving the dragged row in the DOM.
        if (this._dragging) {
          for (const { id, name } of this._users) {
            if (!groups.has(id)) columns.push([id, name, []]);
          }
        }
        return html`
          <div class="assignment-columns">
            ${this._renderAssignmentColumn("", unassigned, unassignedItems, 0, deadlineContext)}
            ${columns.map(([id, name, items], index) =>
              this._renderAssignmentColumn(id, name, items, index + 1, deadlineContext))}
          </div>
        `;
      }

      get _unavailable() {
        return ["unknown", "unavailable"].includes(this.hass?.states?.[this.entityId]?.state);
      }

      render() {
        const own = this._supportsAssignment;
        const loading = this.hass?.localize("ui.common.loading") || "Loading…";
        const ready = !this._loading && !this._itemsError;
        const deadlineContext = own && ready ? this._deadlineContext() : undefined;
        return html`
          ${_boardHeading(this.hass, this.entityId, this.hideCompleted,
            () => this.dispatchEvent(new Event("toggle-completed")),
            this.canConfigure ? () => this.dispatchEvent(new Event("configure-list")) : null)}
          ${ready ? _boardProgress(this.hass, this.entityId, this._items, deadlineContext) : ""}
          ${own ? _quickEntry(this, _boardText(this.hass)[2], _quickTagText(this.hass).task,
            () => this.openCreate(), this._unavailable) : ""}
          ${own
            ? (ready ? this._renderAssignmentColumns(deadlineContext)
              : html`<p role="status">${this._itemsError ? _boardText(this.hass)[9] : loading}</p>`)
            : (this._card || html`<p role="status">${loading}</p>`)}
          ${this._actionError ? html`<p role="alert">${this._actionError}</p>` : ""}
          <better-todo-task-dialog-v1710
            .hass=${this.hass}
            .entityId=${this.entityId}
            .supportsAssignment=${own}
            .users=${this._users}
            .usersError=${this._usersError}
            @item-saved=${() => this._fetchItems()}
          ></better-todo-task-dialog-v1710>
        `;
      }

      static get styles() {
        return [_boardStyles, _quickTagHelpStyles, css`
          .assignment-columns {
            display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 230px), 1fr));
            align-items: start; gap: 12px;
          }
          .assignment-column {
            background: var(--bt-neutral); border: 1px solid var(--bt-border);
            border-radius: 16px; min-width: 0; overflow: hidden;
          }
          .assignment-column h2 {
            margin: 0; padding: 12px; display: flex; align-items: center;
            gap: 10px; font-size: 1.2rem; min-height: 38px; overflow-wrap: anywhere;
          }
          .assignment-column.lilac h2 { background: var(--bt-lilac); }
          .assignment-column.peach h2 { background: var(--bt-peach); }
          .avatar {
            display: grid; place-items: center; width: 34px; height: 34px; flex: 0 0 auto;
            border-radius: 50%; background: var(--bt-avatar); color: var(--bt-ink);
          }
          .peach .avatar { background: var(--bt-avatar-warm); }
          .assignment-column ul {
            display: grid; gap: 8px; list-style: none; margin: 0; padding: 8px;
          }
          .due-section h3 {
            margin: 9px 9px 0; padding: 4px 8px; border-radius: 7px;
            width: fit-content; color: var(--bt-muted); font-size: .86em;
          }
          [data-due-status="overdue"] h3 { color: var(--bt-overdue, var(--error-color, #bd3232)); background: var(--bt-surface); }
          [data-due-status="today"] h3 { color: var(--bt-ink); background: var(--bt-peach); }
          [data-due-status="soon"] h3 { color: var(--bt-ink); background: var(--bt-lilac); }
          .assignment-column p { margin: 8px 12px 16px; color: var(--bt-muted); }
          .task-row {
            display: grid; grid-template-columns: auto minmax(0, 1fr) auto; align-items: start;
            min-height: 54px; background: var(--bt-surface); border: 1px solid var(--bt-border);
            border-radius: 12px; padding: 4px 3px 4px 1px;
          }
          .task-row.completed { background: var(--bt-neutral); }
          .task-summary {
            font: inherit; border: 0; background: transparent; color: inherit; cursor: pointer;
          }
          .task-summary { text-align: start; overflow-wrap: anywhere; padding: 11px 3px 8px; }
          .task-title { font-weight: 650; }
          .completed .task-title { text-decoration: line-through; color: var(--bt-muted); }
          .task-notes { display: block; color: var(--bt-muted); margin-top: 4px; white-space: pre-line; }
          .task-tags { display: flex; flex-wrap: wrap; gap: 5px; margin-top: 6px; }
          .task-tag {
            display: inline-flex; align-items: center; gap: 5px; background: var(--bt-peach);
            padding: 4px 7px; border-radius: 7px; font-size: .82em;
          }
          .task-tag.repeat { background: var(--bt-lilac); }
          .task-tag.priority { background: var(--bt-avatar-warm); font-weight: 700; }
          .task-summary:disabled { cursor: default; }
        `];
      }
    }

    customElements.define("better-todo-task-list-v1710", BetterTodoTaskList);

    // ═══════════════════════════════════════════════════════════════════════════
    // BetterTodoShoppingList
    // Displays shopping-list items in a responsive category grid.
    // ═══════════════════════════════════════════════════════════════════════════
    class BetterTodoShoppingList extends LitElement {
      static get properties() {
        return {
          hass:     { attribute: false },
          entityId: { type: String },
          hideCompleted: { type: Boolean },
          completionPreferences: { attribute: false },
          canConfigure: { type: Boolean },
          _actionError: { state: true },
          _categoryCompletion: { state: true },
          _quickEntryError: { state: true },
          _itemsError: { state: true },
          _addError: { state: true },
          _editingCategories: { state: true },
          _suggestionToDismiss: { state: true },
          _saving: { state: true },
          _editingUid: { state: true },
          _editDraft: { state: true },
          _dragging: { state: true },
          _items:   { state: true },
          _loading: { state: true },
        };
      }

      constructor() {
        super();
        this._items    = [];
        this._loading  = true;
        this._pendingItems = new Set();
        this._quickEntryPending = new Set();
        this._stateKey = null;
        this._fetchSequence = 0;
        this._editingUid = "";
        this._editDraft = null;
        this._drag = new BoardDrag(this, (uid, category) => this._moveProductToCategory(uid, category));
        this._categoryGrid = null;
        this._observedCategories = new Set();
        this._masonryFrame = null;
        this._categoryObserver = new ResizeObserver(() => this._scheduleCategoryLayout());
        this._refreshCompleted = () => {
          this.requestUpdate();
          this._scheduleCompletionRefresh();
        };
      }

      connectedCallback() {
        super.connectedCallback();
        document.addEventListener("visibilitychange", this._refreshCompleted);
        this._refreshCompleted();
        if (this.hasUpdated) {
          this._observeCategories();
          _startItemSubscription(this);
          this._fetchItems();
        }
      }

      disconnectedCallback() {
        super.disconnectedCallback();
        document.removeEventListener("visibilitychange", this._refreshCompleted);
        clearTimeout(this._completionTimer);
        this._categoryObserver.disconnect();
        this._observedCategories.clear();
        this._categoryGrid = null;
        if (this._masonryFrame !== null) cancelAnimationFrame(this._masonryFrame);
        this._masonryFrame = null;
        _stopItemSubscription(this);
        this._drag.reset();
        this._fetchSequence++;
      }

      _scheduleCompletionRefresh() {
        clearTimeout(this._completionTimer);
        if (!this.isConnected || document.hidden) return;
        const now = Date.now();
        const next = _nextCompletionRefresh(this, now);
        if (Number.isFinite(next)) {
          this._completionTimer = setTimeout(this._refreshCompleted, Math.min(next - now, 2_147_483_647));
        }
      }

      _observeCategories() {
        const grid = this.shadowRoot?.querySelector(".shopping-categories");
        const observed = grid ? new Set([grid, ...grid.children]) : new Set();
        for (const element of this._observedCategories) {
          if (!observed.has(element)) this._categoryObserver.unobserve(element);
        }
        for (const element of observed) {
          if (!this._observedCategories.has(element)) this._categoryObserver.observe(element);
        }
        this._observedCategories = observed;
        this._categoryGrid = grid;
        this._scheduleCategoryLayout();
      }

      _scheduleCategoryLayout() {
        if (!this._categoryGrid || this._masonryFrame !== null) return;
        this._masonryFrame = requestAnimationFrame(() => {
          this._masonryFrame = null;
          this._layoutCategories();
        });
      }

      _layoutCategories() {
        const grid = this._categoryGrid;
        if (!grid) return;
        const style = getComputedStyle(grid);
        const columns = Number(style.getPropertyValue("--shopping-column-limit") ||
          style.getPropertyValue("--category-columns"));
        if (columns < 2 || !grid.children.length) {
          grid.removeAttribute("data-masonry");
          grid.style.removeProperty("--masonry-height");
          return;
        }

        const gap = Number.parseFloat(style.rowGap);
        const columnCount = String(columns);
        if (grid.getAttribute("data-masonry") !== columnCount) grid.removeAttribute("data-masonry");
        // Measure the cards at their responsive grid widths. The same tracks
        // are used for the packed layout, so positioning doesn't change widths.
        const cards = [...grid.children];
        const heights = cards.map((card) => card.getBoundingClientRect().height);
        const nextTop = Array(columns).fill(0);
        for (const [index, card] of cards.entries()) {
          const column = nextTop.indexOf(Math.min(...nextTop));
          card.style.setProperty("--masonry-column", String(column + 1));
          card.style.setProperty("--masonry-top", `${nextTop[column]}px`);
          nextTop[column] += heights[index] + gap;
        }
        grid.style.setProperty("--masonry-height", `${Math.max(...nextTop) - gap}px`);
        grid.setAttribute("data-masonry", columnCount);
      }

      async _fetchItems() {
        if (!this.hass || !this.entityId) return;
        const entityId = this.entityId;
        const fetchSequence = ++this._fetchSequence;
        this._loading = true;
        try {
          const res = await this.hass.callWS({
            type: "todo/item/list", entity_id: entityId,
          });
          if (fetchSequence === this._fetchSequence && entityId === this.entityId) {
            this._items = res?.items || [];
            this._itemsError = false;
          }
        } catch {
          if (fetchSequence === this._fetchSequence && entityId === this.entityId) {
            this._itemsError = true;
          }
        } finally {
          if (fetchSequence === this._fetchSequence) {
            this._loading = false;
          }
        }
      }

      updated(changedProps) {
        super.updated(changedProps);
        if (this.isConnected) this._observeCategories();
        if (changedProps.has("_items") || changedProps.has("hideCompleted") ||
          changedProps.has("completionPreferences")) this._scheduleCompletionRefresh();
        if (changedProps.has("entityId") ||
          (changedProps.has("hass") && changedProps.get("hass")?.connection !== this.hass?.connection)) {
          _startItemSubscription(this);
        }
        if (changedProps.has("entityId")) {
          this.shadowRoot?.querySelector("form.quick-entry")?.reset();
          this._quickEntryError = "";
          this._fetchSequence++;
          this._items    = [];
          this._stateKey = null;
          this._pendingItems = new Set();
          this._actionError = "";
          this._closeAdd();
          this._editingCategories = false;
          this._closeSuggestionDismissal();
          this._editingUid = "";
          this._editDraft = null;
          this._drag.reset();
          this._fetchItems();
          return;
        }
        if (changedProps.has("hass") && this.hass) {
          const s   = this.hass.states[this.entityId];
          const key = s ? `${s.last_updated}|${s.state}` : null;
          if (key !== this._stateKey) {
            this._stateKey = key;
            this._fetchItems();
          }
        }
      }

      async _toggle(item) {
        const pending = this._pendingItems;
        if (this._saving || pending.has(item.uid)) return;
        const entityId = this.entityId;
        pending.add(item.uid);
        this._actionError = "";
        this.requestUpdate();
        try {
          const status = _isComplete(item) ? "needs_action" : "completed";
          await this.hass.callService("todo", "update_item", {
            entity_id: entityId, item: item.uid, status,
          });
          if (entityId === this.entityId) await this._fetchItems();
        } catch (err) {
          if (entityId === this.entityId) this._actionError = err?.message || _boardText(this.hass)[9];
        } finally {
          pending.delete(item.uid);
          this.requestUpdate();
        }
      }

      _closeCategoryCompletion() {
        const input = this._categoryCompletion?.input;
        if (input) {
          input.setAttribute("aria-expanded", "false");
          input.removeAttribute("aria-activedescendant");
        }
        this._categoryCompletion = null;
      }

      _completeCategory(event) {
        this._closeCategoryCompletion();
        const input = event.currentTarget;
        const caret = input.selectionStart ?? input.value.length;
        const before = input.value.slice(0, caret);
        // Notes are prose: never offer categories inside // notes.
        if (/(?:^|\s)\/\//.test(before)) return;
        const match = /(?:^|\s)@(?:"([^"]*)|([^\s"@]*))$/.exec(before);
        if (!match) return;
        const normalize = (text) => this._categoryTag(text);
        const query = normalize(match[1] ?? match[2]);
        const attrs = this.hass?.states[this.entityId]?.attributes || {};
        const translations = _shoppingText(this.hass).categories;
        const options = (attrs.shopping_categories || Object.keys(translations)).map((id) => ({
          id, label: attrs.shopping_category_labels?.[id] ?? translations[id] ?? id,
        })).filter(({ id, label }) => normalize(label).includes(query) || normalize(id).includes(query));
        if (!options.length) return;
        const start = before.lastIndexOf("@");
        const suffix = input.value.slice(caret);
        const tail = match[1] !== undefined ? /^[^"]*"?/.exec(suffix)[0] : /^[^\s]*/.exec(suffix)[0];
        const context = input.closest(".shopping-create") ? "dialog" : "quick";
        this._categoryCompletion = { input, start, end: caret + tail.length, options, index: 0, context };
        input.setAttribute("role", "combobox");
        input.setAttribute("aria-autocomplete", "list");
        input.setAttribute("aria-expanded", "true");
        input.setAttribute("aria-controls", `category-options-${context}`);
        input.setAttribute("aria-activedescendant", `category-option-${context}-0`);
      }

      _categoryTag(label) {
        return label.normalize("NFKD").replace(/\p{M}/gu, "").toLowerCase()
          .replace(/[^\p{L}\p{N}]+/gu, "-").replace(/^-+|-+$/g, "");
      }

      _chooseCategory(index) {
        const state = this._categoryCompletion;
        if (!state) return;
        const { input, start, end, options } = state;
        const tag = `@${this._categoryTag(options[index].label)}`;
        const suffix = input.value.slice(end);
        input.value = input.value.slice(0, start) + tag + (suffix.startsWith(" ") ? suffix : ` ${suffix}`);
        const caret = start + tag.length + 1;
        this._closeCategoryCompletion();
        input.focus();
        input.setSelectionRange(caret, caret);
      }

      _categoryKeydown(event) {
        const state = this._categoryCompletion;
        if (!state) return;
        if (["ArrowDown", "ArrowUp"].includes(event.key)) {
          event.preventDefault();
          const step = event.key === "ArrowDown" ? 1 : -1;
          const index = (state.index + step + state.options.length) % state.options.length;
          this._categoryCompletion = { ...state, index };
          state.input.setAttribute("aria-activedescendant", `category-option-${state.context}-${index}`);
        } else if (event.key === "Enter") {
          event.preventDefault();
          event.stopPropagation();
          this._chooseCategory(state.index);
        } else if (event.key === "Escape") {
          event.preventDefault();
          event.stopPropagation();
          this._closeCategoryCompletion();
        } else if (event.key === "Tab") {
          this._closeCategoryCompletion();
        }
      }

      _renderCategoryCompletion(context) {
        const state = this._categoryCompletion;
        if (!state || state.context !== context) return "";
        return html`<div class="category-options" role="listbox" id=${`category-options-${context}`}
          aria-label=${_shoppingText(this.hass).category}>
          ${state.options.map((option, index) => html`<button type="button" role="option"
            id=${`category-option-${context}-${index}`} aria-selected=${index === state.index ? "true" : "false"}
            tabindex="-1" @mousedown=${(event) => event.preventDefault()}
            @click=${() => this._chooseCategory(index)}>${option.label}</button>`)}
        </div>`;
      }

      _showAdd() {
        this._closeCategoryCompletion();
        this._editingCategories = false;
        this._addError = "";
        const dialog = this.shadowRoot.querySelector(".shopping-create");
        dialog.querySelector("form").reset();
        dialog.showModal();
      }

      _closeAdd() {
        this._closeCategoryCompletion();
        this.shadowRoot?.querySelector(".shopping-create")?.close();
      }

      async _showCategoryForm() {
        this._editingCategories = true;
        this._actionError = "";
        await this.updateComplete;
        this.shadowRoot.querySelector('.shopping-category-editor select')?.focus();
      }

      async _saveCategory(event, categoryLabels) {
        event.preventDefault();
        const form = event.currentTarget;
        const category = form.elements.namedItem("category")?.value;
        const name = form.elements.namedItem("name").value.trim();
        if (!name || this._saving) return;
        const locale = this.hass?.locale?.language;
        if ([...categoryLabels].some(([id, label]) => id !== category &&
          name.localeCompare(label, locale, { sensitivity: "base" }) === 0)) {
          this._actionError = _shoppingText(this.hass).duplicateCategory;
          return;
        }
        const entityId = this.entityId;
        this._saving = true;
        this._actionError = "";
        try {
          await this.hass.callService("better_todo",
            category ? "rename_shopping_category" : "add_shopping_category", {
            entity_id: entityId, name, ...(category ? { category } : {}),
          });
          if (entityId === this.entityId && !category) form.reset();
        } catch (err) {
          if (entityId === this.entityId) {
            this._actionError = err?.message || this.hass.localize("ui.common.error") || "Error";
          }
        } finally {
          this._saving = false;
        }
      }

      async _addItem(event) {
        event.preventDefault();
        const fields = event.currentTarget.elements;
        const summary = fields.namedItem("summary").value.trim();
        const quantity = fields.namedItem("quantity").value.trim();
        const unit = fields.namedItem("unit")?.value;
        const category = fields.namedItem("category")?.value;
        const notes = fields.namedItem("notes")?.value.trim();
        const details = _shoppingDescription({ quantity, unit, category, manual: Boolean(category) });
        if (!summary || !quantity || this._saving) return;
        const entityId = this.entityId;
        this._saving = true;
        this._addError = "";
        try {
          // The Shopping List entity assigns the category and unit on creation.
          await this.hass.callService("todo", "add_item", {
            entity_id: entityId,
            item: summary,
            description: notes ? `${details}\n\n${notes}` : details,
          });
          if (entityId === this.entityId) {
            this._closeAdd();
            await this._fetchItems();
          }
        } catch (err) {
          if (entityId === this.entityId) this._addError = err?.message || this.hass.localize("ui.common.error");
        } finally {
          this._saving = false;
        }
      }

      _editItem(item, detailsForItem) {
        this._editingUid = item.uid;
        this._editDraft = {
          summary: detailsForItem.summary ?? item.summary,
          quantity: detailsForItem.quantity_value || "1",
          unit: detailsForItem.unit || "",
          category: detailsForItem.category || "other",
        };
        this._actionError = "";
      }

      async _updateShoppingItem(item, { summary, quantity, unit, category }) {
        const entityId = this.entityId;
        const details = this.hass?.states[entityId]?.attributes?.task_details?.[item.uid] || {};
        const currentSummary = details.summary ?? item.summary;
        const nextSummary = (summary ?? currentSummary).trim();
        const nextQuantity = (quantity ?? details.quantity_value ?? "1").trim();
        const nextCategory = category ?? details.category ?? "other";
        if (!nextSummary || !nextQuantity || this._saving) return;
        this._saving = true;
        this._actionError = "";
        try {
          await this.hass.callService("todo", "update_item", {
            entity_id: entityId,
            item: item.uid,
            ...(nextSummary !== currentSummary ? { rename: nextSummary } : {}),
            description: _shoppingDescription({
              quantity: nextQuantity,
              unit: unit ?? details.unit,
              category: nextCategory,
              manual: details.category_mode === "manual" ||
                (category !== undefined && category !== (details.category || "other")),
            }),
          });
          if (entityId === this.entityId) {
            this._editingUid = "";
            this._editDraft = null;
            await this._fetchItems();
          }
        } catch (err) {
          if (entityId === this.entityId) {
            this._actionError = err?.message || this.hass.localize("ui.common.error");
          }
        } finally {
          this._saving = false;
        }
      }

      async _saveEdit(event, item) {
        event.preventDefault();
        await this._updateShoppingItem(item, this._editDraft);
      }

      async _deleteItem(item) {
        if (this._saving || this._pendingItems.has(item.uid) || !_confirmItemDeletion(this.hass, item)) return;
        const entityId = this.entityId;
        this._saving = true;
        this._actionError = "";
        try {
          await this.hass.callService("todo", "remove_item", { entity_id: entityId, item: item.uid });
          if (entityId === this.entityId) {
            if (item.uid === this._editingUid) {
              this._editingUid = "";
              this._editDraft = null;
            }
            await this._fetchItems();
          }
        } catch (err) {
          if (entityId === this.entityId) this._actionError = err?.message || _boardText(this.hass)[9];
        } finally {
          this._saving = false;
        }
      }

      _moveProductToCategory(uid, category) {
        if (this._saving || this._pendingItems.has(uid) ||
          ["unknown", "unavailable"].includes(this.hass?.states[this.entityId]?.state)) return;
        const item = this._items.find((candidate) => candidate.uid === uid);
        const current = this.hass?.states[this.entityId]?.attributes?.task_details?.[uid]?.category;
        if (item && category && category !== current) {
          return this._updateShoppingItem(item, { category });
        }
      }

      async _resolveSuggestion(suggestion, accept) {
        if (this._saving) return;
        const entityId = this.entityId;
        this._saving = true;
        this._actionError = "";
        try {
          await this.hass.callService("better_todo", "resolve_shopping_suggestion", {
            entity_id: entityId, suggestion_id: suggestion.id, accept,
          });
          if (accept && entityId === this.entityId) await this._fetchItems();
        } catch (err) {
          if (entityId === this.entityId) this._actionError = err?.message || _boardText(this.hass)[9];
        } finally {
          this._saving = false;
        }
      }

      async _openSuggestionDismissal(suggestion) {
        if (this._saving || this._suggestionToDismiss) return;
        this._suggestionToDismiss = suggestion;
        await this.updateComplete;
        if (this._suggestionToDismiss === suggestion) {
          this.shadowRoot.querySelector(".suggestion-dismissal").showModal();
        }
      }

      _closeSuggestionDismissal() {
        this.shadowRoot?.querySelector(".suggestion-dismissal")?.close();
        this._suggestionToDismiss = null;
      }

      _confirmSuggestionDismissal(event) {
        event.preventDefault();
        const suggestion = this._suggestionToDismiss;
        this._closeSuggestionDismissal();
        if (suggestion) return this._resolveSuggestion(suggestion, false);
      }

      _renderSuggestionDismissal() {
        const [, , title, detail, dismiss] = this._suggestionToDismiss?.uid
          ? _shoppingEditSuggestionText(this.hass) : _shoppingSuggestionText(this.hass);
        return html`
          <dialog class="suggestion-dismissal" aria-labelledby="suggestion-dismissal-title"
            aria-describedby="suggestion-dismissal-detail" @close=${({ currentTarget }) => {
              if (!currentTarget.open) this._suggestionToDismiss = null;
            }}>
            <form @submit=${this._confirmSuggestionDismissal}>
              <h2 id="suggestion-dismissal-title">${title}</h2>
              <p id="suggestion-dismissal-detail"><strong>${this._suggestionToDismiss?.summary}</strong><br>${detail}</p>
              <div class="dismissal-actions">
                <button type="button" class="board-button" @click=${this._closeSuggestionDismissal}>
                  ${this.hass?.localize("ui.common.cancel") || "Cancel"}
                </button>
                <button type="submit" class="board-button primary">${dismiss}</button>
              </div>
            </form>
          </dialog>
        `;
      }

      _renderAddDialog(text, categoryLabels) {
        const language = this.hass?.locale?.language?.split("-")[0];
        const [automatic, notes] = ({
          es: ["Automática", "Notas"], de: ["Automatisch", "Notizen"],
          fr: ["Automatique", "Notes"], pt: ["Automática", "Notas"],
        })[language] || ["Automatic", "Notes"];
        return html`
          <dialog class="shopping-create" aria-labelledby="shopping-create-title" @cancel=${(event) => {
            if (this._saving) event.preventDefault();
          }}>
            <h2 id="shopping-create-title">${text.add}</h2>
            <form @submit=${this._addItem}>
              <div class="quick-tag-field">
                <label>${text.product}<input name="summary" required ?disabled=${this._saving}
                  @input=${(event) => this._completeCategory(event)}
                  @click=${(event) => this._completeCategory(event)}
                  @keydown=${(event) => this._categoryKeydown(event)}
                  @blur=${() => this._closeCategoryCompletion()}></label>
                ${this._renderCategoryCompletion("dialog")}
                ${_quickTagHelp(this.hass, "shopping-create-help", _quickTagText(this.hass).shopping)}
              </div>
              <div class="shopping-amount">
                <label>${text.quantity}<input name="quantity" value="1" inputmode="decimal"
                  pattern=${_shoppingQuantityPattern} required ?disabled=${this._saving}></label>
                <label>${text.unit}<select name="unit" ?disabled=${this._saving}>
                  <option value=""></option>
                  ${_shoppingUnits.map((unit) => html`<option value=${unit}>${unit}</option>`)}
                </select></label>
              </div>
              <label>${text.category}<select name="category" ?disabled=${this._saving}>
                <option value="">${automatic}</option>
                ${[...categoryLabels].map(([id, label]) => html`<option value=${id}>${label}</option>`)}
              </select></label>
              <label>${notes}<textarea name="notes" rows="3" ?disabled=${this._saving}></textarea></label>
              ${this._addError ? html`<p role="alert">${this._addError}</p>` : ""}
              <div class="dismissal-actions">
                <button type="button" class="board-button" ?disabled=${this._saving} @click=${this._closeAdd}>
                  ${this.hass?.localize("ui.common.cancel") || "Cancel"}
                </button>
                <button type="submit" class="board-button primary" ?disabled=${this._saving}>${text.add}</button>
              </div>
            </form>
          </dialog>
        `;
      }

      _renderSuggestions(suggestions, disabled, editing = false) {
        if (!suggestions?.length) return "";
        const [title, accept, dismiss] = editing
          ? _shoppingEditSuggestionText(this.hass) : _shoppingSuggestionText(this.hass);
        return html`
          <section class="shopping-category shopping-suggestions" aria-label=${title}>
            <h2>${title}</h2>
            <ul>${suggestions.map((suggestion) => html`
              <li>
                <span class="shop-name suggestion-name">
                  ${suggestion.summary}
                  ${editing ? html`<small>${suggestion.current_quantity}${suggestion.current_unit ? ` ${suggestion.current_unit}` : ""} →</small>` : ""}
                  ${suggestion.quantity ? html`<small>(${suggestion.quantity}${suggestion.unit ? ` ${suggestion.unit}` : ""})</small>` : ""}
                </span>
                <div class="row-actions">
                  <button type="button" class="suggestion-accept" aria-label=${`${accept}: ${suggestion.summary}`}
                    title=${accept} ?disabled=${disabled} @click=${() => this._resolveSuggestion(suggestion, true)}>
                    ${_icon("outlinedCircleCheck")}
                  </button>
                  <button type="button" aria-label=${`${dismiss}: ${suggestion.summary}`} title=${dismiss}
                    ?disabled=${disabled} @click=${() => this._openSuggestionDismissal(suggestion)}>
                    ${_icon("outlinedCircleX")}
                  </button>
                </div>
              </li>
            `)}</ul>
          </section>
        `;
      }

      render() {
        const text = _boardText(this.hass);
        const shoppingText = _shoppingText(this.hass);
        const remove = this.hass?.localize("ui.common.delete") || "Delete";
        const attributes = this.hass?.states[this.entityId]?.attributes || {};
        const details = attributes.task_details || {};
        const unavailable = ["unknown", "unavailable"].includes(this.hass?.states[this.entityId]?.state);
        const groups = new Map();
        const now = Date.now();
        for (const item of this._items) {
          if (_isComplete(item) && !_showCompleted(item, this, now)) continue;
          const category = details[item.uid]?.category || "";
          if (!groups.has(category)) groups.set(category, []);
          groups.get(category).push(item);
        }
        const locale = this.hass?.locale?.language;
        const predefined = attributes.shopping_categories || Object.keys(shoppingText.categories);
        const categories = predefined.filter((category) => groups.has(category));
        const predefinedSet = new Set(predefined);
        categories.push(...[...groups.keys()]
          .filter((category) => category && !predefinedSet.has(category))
          .sort((a, b) => a.localeCompare(b, locale)));
        if (groups.has("")) categories.push("");
        // Append temporary drop targets so the dragged row keeps its DOM position.
        if (this._dragging) categories.push(...predefined.filter((category) => !groups.has(category)));
        const labels = attributes.shopping_category_labels || {};
        const categoryLabel = (key) => Object.hasOwn(labels, key)
          ? labels[key] : (Object.hasOwn(shoppingText.categories, key)
            ? shoppingText.categories[key] : key || text[8]);
        const categoryLabels = new Map(predefined.map((key) => [key, categoryLabel(key)]));

        return html`
          ${_boardHeading(this.hass, this.entityId, this.hideCompleted,
            () => this.dispatchEvent(new Event("toggle-completed")),
            this.canConfigure ? () => this.dispatchEvent(new Event("configure-list")) : null,
            html`
              <button type="button" class="board-button" ?disabled=${unavailable || this._saving}
                aria-expanded=${String(Boolean(this._editingCategories))}
                @click=${() => {
                  if (this._editingCategories) this._editingCategories = false;
                  else this._showCategoryForm();
                }}>${shoppingText.editCategories}</button>
            `)}
          ${this._editingCategories ? html`
            <div class="shopping-category-editor">
              <form class="shopping-add" @submit=${(event) => this._saveCategory(event, categoryLabels)}>
                <select name="category" aria-label=${shoppingText.category} required ?disabled=${this._saving}
                  @change=${({ currentTarget }) => {
                    currentTarget.form.elements.namedItem("name").value =
                      categoryLabels.get(currentTarget.value) || "";
                  }}>
                  <option value="">${shoppingText.category}</option>
                  ${[...categoryLabels].map(([key, label]) => html`<option value=${key}>${label}</option>`)}
                </select>
                <input name="name" aria-label=${shoppingText.categoryName}
                  placeholder=${shoppingText.categoryName} required maxlength="60" ?disabled=${this._saving}>
                <button type="submit" class="board-button primary" ?disabled=${this._saving}>
                  ${shoppingText.renameCategory}
                </button>
              </form>
              <form class="shopping-add" @submit=${(event) => this._saveCategory(event, categoryLabels)}>
                <input name="name" aria-label=${shoppingText.categoryName}
                  placeholder=${shoppingText.categoryName} required maxlength="60" ?disabled=${this._saving}>
                <button type="submit" class="board-button primary" ?disabled=${this._saving}>
                  ${shoppingText.addCategory}
                </button>
              </form>
            </div>
          ` : ""}
          ${!this._loading && !this._itemsError ? _boardProgress(this.hass, this.entityId, this._items) : ""}
          ${_quickEntry(this, shoppingText.add, _quickTagText(this.hass).shopping,
            () => this._showAdd(), unavailable || this._saving)}
          ${this._renderAddDialog(shoppingText, categoryLabels)}
          ${this._renderSuggestions(attributes.shopping_suggestions, unavailable || this._saving)}
          ${this._renderSuggestions(attributes.shopping_edit_suggestions, unavailable || this._saving, true)}
          ${this._renderSuggestionDismissal()}
          ${this._loading || this._itemsError || !categories.length ? html`
            <p role="status">${this._loading ? this.hass?.localize("ui.common.loading") || "Loading…"
              : this._itemsError ? text[9] : text[7]}</p>` : ""}
          <div class="shopping-categories">
            ${categories.map((category) => {
              const items = groups.get(category) || [];
              const ordered = [...items.filter((item) => !_isComplete(item)), ...items.filter(_isComplete)];
              return html`
                <section class="shopping-category" data-drop-target=${category}
                  ?data-drop-disabled=${!category}
                  @dragover=${(event) => this._drag.over(event)}
                  @dragleave=${(event) => this._drag.leave(event)}
                  @drop=${(event) => this._drag.drop(event)}>
                  <h2>${_icon("cartShopping")}
                    ${categoryLabel(category)}</h2>
                  <ul>${ordered.map((item) => {
                    const detailsForItem = details[item.uid] || {};
                    const { quantity_value: quantity, unit } = detailsForItem;
                    if (this._editingUid === item.uid) return html`
                      <li class="editing">
                        <form class="shopping-edit" @submit=${(event) => this._saveEdit(event, item)}>
                          <input aria-label=${shoppingText.product} .value=${this._editDraft.summary}
                            required ?disabled=${this._saving}
                            @input=${(event) => { this._editDraft = { ...this._editDraft, summary: event.target.value }; }}>
                          <div class="shopping-amount">
                            <input aria-label=${shoppingText.quantity} .value=${this._editDraft.quantity}
                              inputmode="decimal" pattern=${_shoppingQuantityPattern} required ?disabled=${this._saving}
                              @input=${(event) => { this._editDraft = { ...this._editDraft, quantity: event.target.value }; }}>
                            <select aria-label=${shoppingText.unit} .value=${this._editDraft.unit}
                              ?disabled=${this._saving}
                              @change=${(event) => { this._editDraft = { ...this._editDraft, unit: event.target.value }; }}>
                              ${[...new Set(["", ..._shoppingUnits, unit || ""])].map((value) => html`
                                <option value=${value} ?selected=${value === this._editDraft.unit}>${value}</option>
                              `)}
                            </select>
                          </div>
                          <select aria-label=${shoppingText.category} .value=${this._editDraft.category}
                            ?disabled=${this._saving}
                            @change=${(event) => { this._editDraft = { ...this._editDraft, category: event.target.value }; }}>
                            ${predefined.map((key) => html`
                              <option value=${key} ?selected=${key === this._editDraft.category}>${categoryLabel(key)}</option>
                            `)}
                          </select>
                          <div class="shopping-edit-actions">
                            <button type="button" class="board-button delete-item"
                              ?disabled=${unavailable || this._saving || this._pendingItems.has(item.uid)}
                              @click=${() => this._deleteItem(item)}>
                              ${this.hass.localize("ui.common.delete") || "Delete"}
                            </button>
                            <button type="button" class="board-button" ?disabled=${this._saving}
                              @click=${() => { this._editingUid = ""; this._editDraft = null; }}>
                              ${this.hass.localize("ui.common.cancel") || "Cancel"}
                            </button>
                            <button type="submit" class="board-button primary" ?disabled=${this._saving}>
                              ${this.hass.localize("ui.common.save") || "Save"}
                            </button>
                          </div>
                        </form>
                      </li>
                    `;
                    const disabled = unavailable || this._saving || this._pendingItems.has(item.uid);
                    return html`
                      <li class=${_isComplete(item) ? "completed" : ""}
                        .draggable=${!disabled}
                        @dragstart=${(event) => this._drag.start(event, item, disabled)}
                        @dragend=${() => this._drag.reset()}>
                        ${_taskCheck(item, disabled, () => this._toggle(item))}
                        <button type="button" class="shop-name" ?disabled=${this._saving}
                          @click=${() => this._editItem(item, detailsForItem)}>${detailsForItem.summary ?? item.summary}${quantity ? html` <small>(${quantity})${unit ? ` ${unit}` : ""}</small>` : ""}${detailsForItem.notes ? html`<small class="shopping-note">${detailsForItem.notes}</small>` : ""}</button>
                        <div class="row-actions">
                          ${this._drag.handleFor(item, disabled)}
                          <button type="button" aria-label=${remove} title=${remove} ?disabled=${disabled}
                            @click=${() => this._deleteItem(item)}>${_icon("trash")}</button>
                        </div>
                      </li>
                    `;
                  })}</ul>
                </section>
              `;
            })}
          </div>
          ${this._actionError ? html`<p role="alert">${this._actionError}</p>` : ""}
        `;
      }

      static get styles() {
        return [_boardStyles, _quickTagHelpStyles, css`
          :host { container: shopping-list / inline-size; }
          .category-options { grid-column: 1 / -1; display: grid; max-height: 12rem; overflow: auto;
            border: 1px solid var(--bt-border); border-radius: 8px; background: var(--bt-surface); }
          .category-options button { text-align: start; padding: 8px; border: 0;
            background: transparent; color: var(--primary-text-color); cursor: pointer; }
          .category-options button[aria-selected="true"] { background: var(--secondary-background-color); }
          .shopping-categories {
            --category-columns: 1;
            display: grid;
            grid-template-columns: repeat(var(--shopping-column-limit, var(--category-columns)), minmax(0, 1fr));
            gap: 12px; align-items: start;
          }
          .shopping-categories[data-masonry] {
            block-size: var(--masonry-height); grid-template-rows: minmax(0, 1fr);
          }
          .shopping-categories[data-masonry] > .shopping-category {
            grid-row: 1; grid-column: var(--masonry-column);
            margin-block-start: var(--masonry-top);
          }
          @container shopping-list (min-width: 400px) {
            .shopping-categories { --category-columns: 2; }
          }
          @container shopping-list (min-width: 620px) {
            .shopping-categories { --category-columns: 3; }
          }
          @container shopping-list (min-width: 840px) {
            .shopping-categories { --category-columns: 4; }
          }
          .shopping-category {
            min-inline-size: 0; box-sizing: border-box;
            border-radius: 16px; background: var(--bt-neutral); border: 1px solid var(--bt-border);
          }
          .shopping-suggestions { margin-block-end: 12px; }
          .shopping-category h2 { display: flex; align-items: center; gap: 8px; font-size: 1.1rem; margin: 0; padding: 12px; overflow-wrap: anywhere; }
          ul { list-style: none; margin: 0; padding: 8px; display: grid; gap: 8px; }
          li { display: flex; align-items: center; gap: 6px; padding: 4px; background: var(--bt-surface); border-radius: 10px; border: 1px solid var(--bt-border); }
          .shop-name { flex: 1; min-width: 0; overflow-wrap: anywhere; border: 0; padding: 6px 2px; background: transparent; color: inherit; text-align: start; font: inherit; cursor: pointer; }
          .suggestion-name { cursor: inherit; }
          .shopping-note { display: block; white-space: pre-wrap; }
          .row-actions .suggestion-accept { color: var(--bt-done); }
          .suggestion-dismissal {
            box-sizing: border-box; inline-size: min(380px, calc(100% - 32px)); padding: 20px;
            color: var(--bt-ink); background: var(--bt-surface);
            border: 1px solid var(--bt-border); border-radius: 16px;
          }
          .suggestion-dismissal::backdrop { background: #0004; }
          .suggestion-dismissal h2 { margin: 0; font-size: 1.15rem; }
          .suggestion-dismissal p { overflow-wrap: anywhere; }
          .dismissal-actions { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: 8px; }
          li small { color: var(--bt-muted); }
          .completed { background: var(--bt-neutral); }
          .completed .shop-name, .completed small { color: var(--bt-muted); text-decoration: line-through; }
          .editing { padding: 8px; }
          .shopping-edit { display: grid; grid-template-columns: minmax(0, 2fr) minmax(0, 1fr); gap: 8px; width: 100%; }
          .shopping-edit > input, .shopping-edit > select, .shopping-amount { grid-column: 1 / -1; }
          .shopping-edit-actions { grid-column: 1 / -1; display: flex; flex-wrap: wrap; gap: 8px; }
          .shopping-edit-actions .delete-item {
            margin-inline-end: auto; color: var(--bt-overdue, var(--error-color, #b00020));
          }
          .shopping-amount { display: grid; grid-template-columns: minmax(0, 2fr) minmax(0, 1fr); gap: 8px; }
          .shopping-add { display: flex; flex-wrap: wrap; gap: 8px; margin-block-end: 12px; }
          .shopping-create {
            box-sizing: border-box; inline-size: min(460px, calc(100% - 32px)); padding: 20px;
            color: var(--bt-ink); background: var(--bt-surface);
            border: 1px solid var(--bt-border); border-radius: 16px;
          }
          .shopping-create::backdrop { background: #0004; }
          .shopping-create h2, .shopping-create p { margin: 0 0 8px; }
          .shopping-create form, .shopping-create label { display: grid; gap: 7px; }
          .shopping-create input, .shopping-create select, .shopping-create textarea {
            box-sizing: border-box; inline-size: 100%; min-inline-size: 0;
            padding: 8px 12px; border: 1px solid var(--bt-border); border-radius: 10px;
            background: var(--bt-surface); color: inherit; font: inherit;
          }
          .shopping-create input[name="quantity"] { max-inline-size: 6rem; }
          .shopping-category-editor {
            padding: 12px; margin-block-end: 12px; border-radius: 12px; background: var(--bt-neutral);
          }
          .shopping-category-editor .shopping-add:last-child { margin-block-end: 0; }
          .shopping-add input, .shopping-add select, .shopping-edit input, .shopping-edit select {
            flex: 1 1 140px; min-width: 0; border: 1px solid var(--bt-border);
            border-radius: 10px; background: var(--bt-surface); color: inherit;
            padding: 8px 12px; font: inherit;
          }
          @media (max-width: 520px) {
            .shopping-edit { grid-template-columns: 1fr; }
          }
        `];
      }
    }

    customElements.define("better-todo-shopping-list-v1710", BetterTodoShoppingList);

    // ═══════════════════════════════════════════════════════════════════════════
    // BetterTodoPanel
    // ═══════════════════════════════════════════════════════════════════════════

    const _panelThemes = [
      "default", "orange", "red", "pink", "purple", "deep-purple", "indigo", "blue",
      "blue-grey", "cyan", "green", "teal", "grey", "brown", "high-contrast",
    ];
    const _legacyPanelThemes = new Map([["ocean", "teal"], ["forest", "green"], ["sunset", "orange"]]);
    const _panelThemeKey = "better-todo-panel-theme";
    const _panelPreferencesErrors = {
      en: ["Could not load panel preferences.", "Could not save panel preferences."],
      es: ["No se pudieron cargar las preferencias del panel.", "No se pudieron guardar las preferencias del panel."],
      de: ["Panel-Einstellungen konnten nicht geladen werden.", "Panel-Einstellungen konnten nicht gespeichert werden."],
      fr: ["Impossible de charger les préférences du panneau.", "Impossible d’enregistrer les préférences du panneau."],
      pt: ["Não foi possível carregar as preferências do painel.", "Não foi possível salvar as preferências do painel."],
    };
    const _panelPreferencesText = (hass) =>
      _panelPreferencesErrors[hass?.locale?.language?.split("-")[0]] || _panelPreferencesErrors.en;

    function _legacyPanelPreferences() {
      const read = (key, session = false, json = false) => {
        try {
          const value = (session ? sessionStorage : localStorage).getItem(key);
          return json ? JSON.parse(value) : value;
        } catch {
          return null;
        }
      };
      const legacy = {};
      const theme = read(_panelThemeKey);
      const resolvedTheme = _legacyPanelThemes.get(theme) ?? theme;
      if (_panelThemes.includes(resolvedTheme)) legacy.theme = resolvedTheme;
      const hidden = read(_hiddenListsKey, false, true);
      if (Array.isArray(hidden)) {
        legacy.hidden_lists = hidden.filter((id) => typeof id === "string" && /^todo\.[a-z0-9_]+$/.test(id));
      }
      const completion = read(_completionPreferencesKey, false, true);
      if (typeof completion?.enabled === "boolean") legacy.completion_enabled = completion.enabled;
      if (Number.isSafeInteger(completion?.minutes) && completion.minutes > 0) {
        legacy.completion_minutes = completion.minutes;
      }
      const hideCompleted = read("better-todo-hide-completed", true);
      if (hideCompleted === "true" || hideCompleted === "false") legacy.hide_completed = hideCompleted === "true";
      return legacy;
    }

    const _appearanceLabels = {
      en: ["Appearance", "Default", "Orange", "Red", "Pink", "Purple", "Deep purple", "Indigo",
        "Blue", "Blue grey", "Cyan", "Green", "Teal", "Grey", "Brown", "High contrast"],
      es: ["Apariencia", "Predeterminado", "Naranja", "Rojo", "Rosa", "Púrpura", "Púrpura profundo", "Índigo",
        "Azul", "Gris azulado", "Cian", "Verde", "Verde azulado", "Gris", "Marrón", "Alto contraste"],
      de: ["Erscheinungsbild", "Standard", "Orange", "Rot", "Rosa", "Purpur", "Dunkelviolett", "Indigo",
        "Blau", "Blaugrau", "Cyan", "Grün", "Blaugrün", "Grau", "Braun", "Hoher Kontrast"],
      fr: ["Apparence", "Par défaut", "Orange", "Rouge", "Rose", "Violet", "Violet profond", "Indigo",
        "Bleu", "Gris bleuté", "Cyan", "Vert", "Bleu canard", "Gris", "Marron", "Contraste élevé"],
      pt: ["Aparência", "Padrão", "Laranja", "Vermelho", "Rosa", "Roxo", "Roxo intenso", "Índigo",
        "Azul", "Cinza azulado", "Ciano", "Verde", "Verde azulado", "Cinza", "Marrom", "Alto contraste"],
    };
    const _isColorPalette = (theme) => theme !== "default" && theme !== "high-contrast";

    class BetterTodoPanel extends LitElement {
      static get properties() {
        return {
          hass: { attribute: false },
          narrow: { type: Boolean },
          _compact: { state: true },
          _selectedEntityId: { state: true },
          _hideCompleted: { state: true },
          _completionPreferences: { state: true },
          _creatingList: { state: true },
          _savingList: { state: true },
          _listError: { state: true },
          _listSettings: { state: true },
          _externalLists: { state: true },
          _externalSync: { state: true },
          _nativeSidebar: { state: true },
          _hiddenLists: { state: true },
          _panelTheme: { state: true },
          _themePreview: { state: true },
          _preferencesError: { state: true },
        };
      }

      constructor() {
        super();
        this._compact = false;
        this._selectedEntityId = null;
        this._hideCompleted = false;
        this._completionPreferences = _defaultCompletionPreferences;
        this._creatingList = false;
        this._savingList = false;
        this._listError = "";
        this._listSettings = null;
        this._externalLists = null;
        this._externalSync = null;
        this._onIntegrationFocus = () => this._refreshIntegrationSettings();
        this._hiddenLists = new Set();
        this._panelTheme = "default";
        this._themePreview = null;
        this._preferencesError = "";
        this._preferenceSession = null;
        try {
          this._selectedEntityId = sessionStorage.getItem("better-todo-selected-entity");
        } catch {
          // The active list can still be selected without browser storage.
        }
        this._todoListsCache = [];
        this._todoStateRefs = new Map();
        this._entityRegistryRef = null;
        this._resizeObserver = new ResizeObserver(([entry]) => {
          this._compact = entry.contentRect.width < 760;
        });
      }

      /** Returns all todo-domain state objects, sorted alphabetically with the
       *  Better To-do Shopping List pinned to the end of the list. */
      _getTodoLists() {
        if (!this.hass) return [];
        const entities = Object.values(this.hass.states).filter(
          (s) => s.entity_id.startsWith("todo.")
        );
        const registryChanged = this.hass.entities !== this._entityRegistryRef;
        const statesChanged =
          entities.length !== this._todoStateRefs.size ||
          entities.some((state) => this._todoStateRefs.get(state.entity_id) !== state);

        if (!registryChanged && !statesChanged) {
          return this._todoListsCache;
        }

        entities.sort((a, b) => {
          const aShop = this._isShoppingList(a.entity_id);
          const bShop = this._isShoppingList(b.entity_id);
          if (aShop && !bShop) return 1;
          if (!aShop && bShop) return -1;
          return _computeStateName(a).localeCompare(_computeStateName(b));
        });
        this._todoListsCache = entities;
        this._todoStateRefs = new Map(
          entities.map((state) => [state.entity_id, state])
        );
        this._entityRegistryRef = this.hass.entities;
        return this._todoListsCache;
      }

      /** Returns true if the given entity_id belongs to the built-in Better
       *  To-do Shopping List (identified via the entity registry unique_id). */
      _isShoppingList(entityId) {
        return _isBetterTodoShoppingList(this.hass, entityId);
      }

      _getVisibleLists() {
        return this._getTodoLists().filter((list) =>
          !this._hiddenLists.has(list.entity_id)
          || this._isShoppingList(list.entity_id)
          || (this.hass?.entities?.[list.entity_id]?.platform === "better_todo"
            && !_isDirectAlexa(this.hass, list.entity_id))
        );
      }

      async _openPanelSettings() {
        this.shadowRoot.querySelector(".panel-settings").showModal();
        if (!this.hass?.user?.is_admin || this._nativeSidebar?.saving) return;
        const request = { loading: true };
        this._nativeSidebar = request;
        try {
          const { visible } = await this.hass.callWS({ type: "better_todo/native_todo_sidebar" });
          if (this._nativeSidebar === request) this._nativeSidebar = { visible };
        } catch {
          if (this._nativeSidebar === request) this._nativeSidebar = { error: _nativeSidebarText(this.hass)[1] };
        }
      }

      async _saveNativeSidebar(visible) {
        const current = this._nativeSidebar;
        if (!this.hass?.user?.is_admin || typeof current?.visible !== "boolean" || current.saving) return;
        const request = { visible, saving: true };
        this._nativeSidebar = request;
        try {
          const result = await this.hass.callWS({ type: "better_todo/native_todo_sidebar", visible });
          this._nativeSidebar = { visible: result.visible };
        } catch {
          this._nativeSidebar = { visible: current.visible, error: _nativeSidebarText(this.hass)[2] };
        }
      }

      _renderNativeSidebar() {
        if (!this.hass?.user?.is_admin || !this._nativeSidebar) return "";
        const { loading, visible, saving, error } = this._nativeSidebar;
        return html`
          ${loading ? html`<p class="settings-help" role="status">
            ${this.hass.localize("ui.common.loading") || "Loading…"}
          </p>` : ""}
          ${typeof visible === "boolean" ? html`
            <label class="cleanup-toggle">
              <input type="checkbox" .checked=${visible} ?disabled=${saving}
                @change=${(event) => this._saveNativeSidebar(event.target.checked)}>
              ${_nativeSidebarText(this.hass)[0]}
            </label>
          ` : ""}
          ${error ? html`<p class="settings-help" role="alert">${error}</p>` : ""}
        `;
      }

      async _openIntegrationSettings() {
        if (!this.hass?.user?.is_admin || this._externalSync) return;
        this._externalSync = { drafts: {}, loading: true };
        await this.updateComplete;
        if (!this._externalSync) return;
        this.shadowRoot.querySelector(".integration-settings").showModal();
        await this._refreshIntegrationSettings();
      }

      _closeIntegrationSettings() {
        if (this._externalSync?.saving) return;
        this.shadowRoot?.querySelector(".integration-settings")?.close();
        this._externalSync = null;
      }

      async _refreshIntegrationSettings() {
        const request = this._externalSync;
        if (!request || request.saving) return;
        try {
          const inventory = await this.hass.callWS({ type: "better_todo/external_integrations" });
          if (this._externalSync === request) {
            this._externalSync = { ...request, inventory, loading: false, error: "" };
          }
        } catch {
          if (this._externalSync === request) {
            this._externalSync = { ...request, loading: false, error: _listSettingsText(this.hass)[8] };
          }
        }
      }

      _setIntegrationDraft(domain, changes) {
        const current = this._externalSync;
        this._externalSync = {
          ...current,
          drafts: { ...current.drafts, [domain]: { ...current.drafts[domain], ...changes } },
          notice: "",
        };
      }

      async _updateExternalLink(domain, entityId, externalId, mode, enabled) {
        const current = this._externalSync;
        if (!current || current.saving || !entityId) return;
        const request = { ...current, saving: true, notice: "", error: "" };
        this._externalSync = request;
        try {
          await this.hass.callWS({
            type: "better_todo/list_settings", entity_id: entityId,
            sync_link: { external_id: externalId, mode, enabled },
          });
        } catch {
          if (this._externalSync === request) {
            this._externalSync = { ...current, error: _listSettingsText(this.hass)[9] };
          }
          return;
        }
        if (this._externalSync !== request) return;
        const drafts = { ...current.drafts };
        delete drafts[domain];
        this._externalSync = {
          ...current, drafts, saving: false, changedProvider: domain,
          notice: enabled ? _externalIntegrationText(this.hass).saved : _externalIntegrationText(this.hass).removed,
          inventory: null, loading: true,
        };
        await this._refreshIntegrationSettings();
      }

      _integrationName(domain) {
        return this.hass.localize(`component.${domain}.title`) || _integrationNames.get(domain)
          || domain.split("_").map((part) => part.charAt(0).toUpperCase() + part.slice(1)).join(" ");
      }

      _renderExternalLinkForm(domain, lists, localLists, current, labels) {
        const { externalLabel, localLabel, choose, save, twoWay, importLabel, unavailable } = labels;
        const compatibleLists = (external) => localLists.filter((list) => !external.kind ||
          (external.kind === "shopping") === list.shopping);
        const choices = lists.filter((external) => {
          if (external.links.length) return false;
          const eligible = compatibleLists(external);
          return (external.can_link && eligible.length > 0)
            || (external.can_import && eligible.some((list) => list.shopping));
        });
        if (!choices.length) {
          return lists.some((list) => list.links.length) ? "" : html`<p class="settings-help">${unavailable}</p>`;
        }
        const draft = current.drafts[domain] || {};
        const external = choices.find((list) => list.id === draft.external) || choices[0];
        const eligible = compatibleLists(external);
        const modes = [];
        if (external.can_link && eligible.length) modes.push(["two_way", twoWay]);
        if (external.can_import && eligible.some((list) => list.shopping)) modes.push(["import", importLabel]);
        const mode = modes.some(([value]) => value === draft.mode) ? draft.mode : modes[0][0];
        const destinations = mode === "import" ? eligible.filter((list) => list.shopping) : eligible;
        const local = destinations.some((list) => list.id === draft.local) ? draft.local : "";
        return html`
          <form class="external-link-form" @submit=${(event) => {
            event.preventDefault();
            this._updateExternalLink(domain, local, external.id, mode, true);
          }}>
            <fieldset ?disabled=${current.saving}>
              <div class="external-link-fields">
                <label>${externalLabel}<select @change=${(event) =>
                  this._setIntegrationDraft(domain, { external: event.target.value, mode: "", local: "" })}>
                  ${choices.map((list) => html`<option value=${list.id} .selected=${list.id === external.id}>${list.name}</option>`)}
                </select></label>
                <label>${localLabel}<select @change=${(event) =>
                  this._setIntegrationDraft(domain, { local: event.target.value })}>
                  <option value="" .selected=${!local}>${choose}</option>
                  ${destinations.map((list) => html`<option value=${list.id} .selected=${list.id === local}>${list.name}</option>`)}
                </select></label>
              </div>
              ${modes.length > 1 ? html`
                <select aria-label=${twoWay} @change=${(event) =>
                  this._setIntegrationDraft(domain, { mode: event.target.value, local: "" })}>
                  ${modes.map(([value, label]) => html`<option value=${value} .selected=${value === mode}>${label}</option>`)}
                </select>
              ` : html`<small class="settings-help">${modes[0][1]}</small>`}
              <div class="settings-actions"><button type="submit" class="board-button primary" ?disabled=${!local}>${save}</button></div>
            </fieldset>
          </form>
        `;
      }

      _renderExternalProvider(domain, lists, localLists, current, labels) {
        const { unlink, twoWay, importLabel } = labels;
        const links = lists.flatMap((list) => list.links.map((link) => ({ list, link })));
        return html`
          <details class="external-provider"
            ?open=${!links.length || current.changedProvider === domain || current.firstConfigured === domain}>
            <summary>${this._integrationName(domain)}${links.length ? html`<small>${links.length}</small>` : ""}</summary>
            <div class="external-provider-body">
              ${domain === "alexa_direct" && current.inventory.direct_paused
                ? html`<p class="settings-help">${labels.paused}</p>` : ""}
              ${links.map(({ list, link }) => html`
                <div class="external-provider-link">
                  <div><strong>${list.name}</strong> ${link.mode === "import" ? "→" : "↔"} ${link.local_name}
                    <small class="settings-help">${link.mode === "import" ? importLabel : twoWay}</small>
                  </div>
                  <button type="button" class="board-button" ?disabled=${current.saving}
                    @click=${() => this._updateExternalLink(domain, link.local_id, list.id, link.mode, false)}>${unlink}</button>
                </div>
              `)}
              ${this._renderExternalLinkForm(domain, lists, localLists, current, labels)}
            </div>
          </details>
        `;
      }

      _renderExternalInstall({ integration, internal }, current, labels) {
        const { official, direct, next } = labels;
        const directSelected = current.drafts[integration]?.route === "direct";
        const domain = directSelected ? "better_todo" : integration;
        return html`
          <details class="external-provider" ?open=${internal}>
            <summary>${internal ? "Amazon Alexa" : this._integrationName(integration)}</summary>
            <div class="external-provider-body">
              ${internal ? html`
                <fieldset aria-label="Amazon Alexa">
                  <label class="cleanup-toggle">
                    <input type="radio" name="better-todo-alexa-route" .checked=${!directSelected}
                      @change=${() => this._setIntegrationDraft(integration, { route: "official" })}>
                    ${official} · Alexa Devices
                  </label>
                  <label class="cleanup-toggle">
                    <input type="radio" name="better-todo-alexa-route" .checked=${directSelected}
                      @change=${() => this._setIntegrationDraft(integration, { route: "direct" })}>
                    ${direct}
                  </label>
                </fieldset>
              ` : ""}
              <div class="settings-actions">
                <a class="board-button primary" target="_blank" rel="noopener noreferrer"
                  href=${`/config/integrations/dashboard/add?domain=${domain}`}>${internal ? next : official}</a>
              </div>
            </div>
          </details>
        `;
      }

      _renderIntegrationSettings(title) {
        const current = this._externalSync;
        const labels = _externalIntegrationText(this.hass);
        const L = (key, fallback) => this.hass?.localize(key) || fallback;
        const configured = [];
        const pending = [];
        const inventory = current?.inventory;
        if (inventory) {
          const byProvider = new Map(inventory.detected.map((domain) => [domain, []]));
          for (const list of inventory.external_lists) {
            if (!byProvider.has(list.integration)) byProvider.set(list.integration, []);
            byProvider.get(list.integration).push(list);
          }
          const providers = [...byProvider].sort(([a], [b]) =>
            this._integrationName(a).localeCompare(this._integrationName(b)));
          const firstConfigured = providers.find(([, lists]) => lists.some((list) => list.links.length))?.[0];
          for (const [domain, lists] of providers) {
            const group = lists.some((list) => list.links.length) ? configured : pending;
            group.push(this._renderExternalProvider(domain, lists, inventory.local_lists, { ...current, firstConfigured }, labels));
          }
        }
        const groups = [
          { title: labels.configured, empty: labels.noConfigured, providers: configured },
          { title: labels.pending, empty: labels.noPending, providers: pending },
          {
            title: labels.available,
            empty: labels.noAvailable,
            providers: inventory?.catalog.map((entry) => this._renderExternalInstall(entry, current, labels)) || [],
          },
        ];
        return html`
          <dialog class="integration-settings" aria-labelledby="better-todo-integrations-title" @cancel=${(event) => {
            event.preventDefault();
            this._closeIntegrationSettings();
          }}>
            <h2 id="better-todo-integrations-title">${title}</h2>
            ${current?.loading ? html`<p role="status">${L("ui.common.loading", "Loading…")}</p>` : ""}
            ${current?.error ? html`<p role="alert">${current.error}</p>` : ""}
            ${current?.notice ? html`<p role="status">${current.notice}</p>` : ""}
            ${inventory ? groups.map(({ title: heading, empty, providers }) => html`
              <details class="external-provider-group" open>
                <summary><span>${heading}</span><small>${providers.length}</small></summary>
                ${providers.length ? providers : html`<p class="settings-help">${empty}</p>`}
              </details>
            `) : ""}
            <div class="settings-actions">
              <button type="button" class="board-button" ?disabled=${current?.saving} @click=${() => {
                this._closeIntegrationSettings();
                this._openExternalLists();
              }}>${labels.visibility}</button>
              <button type="button" class="board-button" ?disabled=${current?.saving}
                @click=${this._closeIntegrationSettings}>${L("ui.common.close", "Close")}</button>
            </div>
          </dialog>
        `;
      }

      _openSettingsSection(open) {
        this.shadowRoot.querySelector(".panel-settings").close();
        return open.call(this);
      }

      async _openExternalLists() {
        if (this._externalLists) return;
        const byIntegration = new Map();
        for (const state of this._getTodoLists()) {
          const platform = _isDirectAlexa(this.hass, state.entity_id)
            ? "alexa_direct" : this.hass.entities?.[state.entity_id]?.platform;
          if (platform === "better_todo" || this._isShoppingList(state.entity_id)) continue;
          const domain = platform || "";
          if (!byIntegration.has(domain)) byIntegration.set(domain, []);
          byIntegration.get(domain).push(state);
        }
        const groups = Array.from(byIntegration, ([domain, lists]) => ({
          name: domain && this._integrationName(domain),
          lists,
        })).sort((a, b) => a.name.localeCompare(b.name));
        const request = { groups, hidden: new Set(this._hiddenLists) };
        this._externalLists = request;
        await this.updateComplete;
        if (this._externalLists === request) {
          this.shadowRoot.querySelector(".external-lists").showModal();
        }
      }

      _closeExternalLists() {
        this.shadowRoot?.querySelector(".external-lists")?.close();
        this._externalLists = null;
      }

      _changeExternalVisibility(entityId, visible) {
        const hidden = new Set(this._externalLists.hidden);
        if (visible) hidden.delete(entityId);
        else hidden.add(entityId);
        this._externalLists = { ...this._externalLists, hidden };
      }

      _saveExternalLists(event) {
        event.preventDefault();
        if (!this._externalLists) return;
        const saved = this._savePanelPreferences({ hidden_lists: [...this._externalLists.hidden] });
        this._closeExternalLists();
        return saved;
      }

      _setCompletionPreferences(changes) {
        const preferences = {};
        if ("enabled" in changes) preferences.completion_enabled = changes.enabled;
        if ("minutes" in changes) preferences.completion_minutes = changes.minutes;
        return this._savePanelPreferences(preferences);
      }

      _applyPanelPreferences(session) {
        const preferences = { ...session.saved, ...Object.assign({}, ...session.pending) };
        this._panelTheme = preferences.theme ?? "default";
        this._hiddenLists = new Set(preferences.hidden_lists);
        this._hideCompleted = preferences.hide_completed ?? false;
        this._completionPreferences = {
          enabled: preferences.completion_enabled ?? _defaultCompletionPreferences.enabled,
          minutes: preferences.completion_minutes ?? _defaultCompletionPreferences.minutes,
        };
      }

      _loadPanelPreferences() {
        const hass = this.hass;
        const userId = hass?.user?.id;
        if (!userId) return;
        const current = this._preferenceSession;
        if (current?.userId === userId && current.connection === hass.connection) return current;
        const session = { userId, connection: hass.connection, saved: {}, pending: [] };
        this._preferenceSession = session;
        this._preferencesError = "";
        this._applyPanelPreferences(session);
        const legacy = _legacyPanelPreferences();
        session.queue = (async () => {
          try {
            const saved = await hass.callWS({ type: "better_todo/panel_preferences", legacy });
            if (this._preferenceSession !== session) return;
            session.saved = saved;
            this._applyPanelPreferences(session);
          } catch {
            if (this._preferenceSession === session) this._preferencesError = _panelPreferencesText(hass)[0];
          }
        })();
        return session;
      }

      _savePanelPreferences(changes) {
        const session = this._loadPanelPreferences();
        if (!session) return;
        const hass = this.hass;
        session.pending.push(changes);
        this._applyPanelPreferences(session);
        session.queue = session.queue.then(async () => {
          if (this._preferenceSession !== session) return;
          try {
            const saved = await hass.callWS({ type: "better_todo/panel_preferences", changes });
            if (this._preferenceSession !== session) return;
            session.saved = saved;
            this._preferencesError = "";
          } catch {
            if (this._preferenceSession === session) this._preferencesError = _panelPreferencesText(hass)[1];
          } finally {
            session.pending.shift();
            if (this._preferenceSession === session) this._applyPanelPreferences(session);
          }
        });
        return session.queue;
      }

      _renderCompletionPreferences() {
        const language = this.hass?.locale?.language?.split("-")[0];
        const [enabledLabel, minutesLabel, help] = _completionLabels[language] || _completionLabels.en;
        const { enabled, minutes } = this._completionPreferences;
        return html`
          <div class="completion-preferences">
            <label class="cleanup-toggle">
              <input type="checkbox" .checked=${enabled}
                @change=${(event) => this._setCompletionPreferences({ enabled: event.target.checked })}>
              ${enabledLabel}
            </label>
            ${enabled ? html`
              <label class="completion-minutes">
                ${minutesLabel}
                <input type="number" min="1" step="1" required .value=${String(minutes)}
                  @change=${(event) => {
                    const input = event.target;
                    if (!input.validity.valid || !Number.isSafeInteger(input.valueAsNumber)) {
                      input.value = String(this._completionPreferences.minutes);
                      return;
                    }
                    this._setCompletionPreferences({ minutes: input.valueAsNumber });
                  }}>
              </label>
              <p class="settings-help">${help}</p>
            ` : ""}
          </div>
        `;
      }

      _renderPanelSettings(appearance, labels) {
        const [settings, external, visible, visibilityHelp, empty] = labels;
        const cancel = this.hass?.localize("ui.common.cancel") || "Cancel";
        const save = this.hass?.localize("ui.common.save") || "Save";
        const current = this._externalLists;
        return html`
          <dialog class="panel-settings" aria-labelledby="better-todo-settings-title">
            <h2 id="better-todo-settings-title">${settings}</h2>
            <div class="settings-sections">
              <button type="button" class="board-button"
                @click=${() => this._openSettingsSection(this._openAppearance)}>${appearance}</button>
              <button type="button" class="board-button"
                @click=${() => this._openSettingsSection(
                  this.hass?.user?.is_admin ? this._openIntegrationSettings : this._openExternalLists,
                )}>${external}</button>
              ${this._renderNativeSidebar()}
              ${this._renderCompletionPreferences()}
              <button type="button" class="board-button"
                @click=${() => this.shadowRoot.querySelector(".panel-settings").close()}>${cancel}</button>
            </div>
          </dialog>
          ${this._renderIntegrationSettings(external)}
          <dialog class="external-lists" aria-labelledby="better-todo-external-lists-title"
            @cancel=${(event) => {
              event.preventDefault();
              this._closeExternalLists();
            }}>
            <h2 id="better-todo-external-lists-title">${_externalIntegrationText(this.hass).visibility}</h2>
            <form @submit=${this._saveExternalLists}>
              ${current?.groups.length ? html`
                <p class="settings-help">${visibilityHelp}</p>
                ${current.groups.map((group) => html`
                    <fieldset class="external-list-options">
                      <legend>${group.name || external}</legend>
                      ${group.lists.map((list) => html`
                        <div class="external-list-option" role="group" aria-label=${_computeStateName(list)}>
                          <strong>${_computeStateName(list)}</strong> <small>${list.entity_id}</small>
                          <label><input type="checkbox" .checked=${!current.hidden.has(list.entity_id)}
                            @change=${(event) => this._changeExternalVisibility(list.entity_id, event.target.checked)}>${visible}</label>
                        </div>
                      `)}
                    </fieldset>
                `)}
              ` : current ? html`<p>${empty}</p>` : ""}
              <div class="settings-actions">
                <button type="button" class="board-button"
                  @click=${this._closeExternalLists}>${cancel}</button>
                ${current?.groups.length ? html`<button type="submit" class="board-button primary">${save}</button>` : ""}
              </div>
            </form>
          </dialog>
        `;
      }

      get _canConfigureList() {
        const entityId = this._selectedEntityId;
        return Boolean(this.hass?.user?.is_admin && entityId &&
          (_canAssignTasks(this.hass, entityId) || this._isShoppingList(entityId)));
      }

      _openListSettings() {
        if (!this._canConfigureList || this._listSettings) return;
        return this._loadListSettings(this._selectedEntityId);
      }

      async _loadListSettings(entityId) {
        const request = { entityId, loading: true };
        this._listSettings = request;
        await this.updateComplete;
        if (this._listSettings !== request) return;
        const dialog = this.shadowRoot.querySelector(".list-settings");
        if (!dialog.open) dialog.showModal();
        if (!entityId) return;
        try {
          const result = await this.hass.callWS({
            type: "better_todo/list_settings", entity_id: request.entityId,
          });
          if (this._listSettings !== request) return;
          this._listSettings = {
            entityId,
            original: result,
            name: result.name,
            enabled: result.cleanup_enabled,
            period: result.retention_weeks ?? result.retention_months,
            unit: result.retention_weeks !== undefined ? "weeks" : "months",
            custom: result.retention_weeks !== undefined || result.retention_months !== 1,
            sharedCleanup: result.shared_cleanup,
            targets: new Set(result.sync_targets || []),
            sources: new Set((result.external_lists || []).filter((list) => list.enabled)
              .map((list) => list.entity_id)),
          };
          await this.updateComplete;
          this.shadowRoot.querySelector("#better-todo-list-name")?.focus();
        } catch {
          if (this._listSettings === request) {
            this._listSettings = { entityId, error: _listSettingsText(this.hass)[8] };
          }
        }
      }

      _closeListSettings() {
        this.shadowRoot?.querySelector(".list-settings")?.close();
        this._listSettings = null;
      }

      _syncSettingsChanges(current) {
        if (!current?.original) return {};
        const settings = {};
        const previousTargets = new Set(current.original.sync_targets || []);
        if (current.targets.size !== previousTargets.size ||
          [...current.targets].some((id) => !previousTargets.has(id))) {
          settings.sync_targets = [...current.targets];
        }
        if (current.sharedCleanup) {
          const lists = current.original.external_lists || [];
          const sources = new Set(lists.filter(
            (list) => current.sources.has(list.entity_id) && !current.targets.has(list.id),
          ).map((list) => list.entity_id));
          if (lists.some((list) => Boolean(list.enabled) !== sources.has(list.entity_id))) {
            settings.shopping_sync_sources = [...sources];
          }
        }
        return settings;
      }

      async _saveListSettings(event) {
        event.preventDefault();
        const current = this._listSettings;
        if (!current?.original || current.saving) return;
        const settings = this._syncSettingsChanges(current);
        const name = current.name.trim();
        const period = current.custom ? current.period : 1;
        const unit = current.custom ? current.unit : "months";
        if (!name || (current.enabled && (!Number.isInteger(period) || period < 1))) return;
        if (name !== current.original.name) settings.name = name;
        if (current.enabled !== current.original.cleanup_enabled) settings.cleanup_enabled = current.enabled;
        const originalUnit = current.original.retention_weeks !== undefined ? "weeks" : "months";
        const originalPeriod = current.original.retention_weeks ?? current.original.retention_months;
        if (current.enabled && (unit !== originalUnit || period !== originalPeriod)) {
          settings[unit === "weeks" ? "retention_weeks" : "retention_months"] = period;
        }
        if (!Object.keys(settings).length) {
          this._closeListSettings();
          return;
        }
        const request = { ...current, saving: true, error: "" };
        this._listSettings = request;
        try {
          await this.hass.callWS({
            type: "better_todo/list_settings", entity_id: current.entityId, settings,
          });
          if (this._listSettings === request) this._closeListSettings();
        } catch {
          if (this._listSettings === request) {
            this._listSettings = { ...current, error: _listSettingsText(this.hass)[9] };
          }
        }
      }

      _renderListSettings() {
        const [title, name, cleanup, retention, defaultPeriod, customPeriod, months, shared] = _listSettingsText(this.hass);
        const [weeks, unitLabel] = _retentionUnitText(this.hass);
        const current = this._listSettings;
        const L = (key, fallback) => this.hass?.localize(key) || fallback;
        const language = this.hass?.locale?.language?.split("-")[0];
        const syncLabel = ({
          es: "Sincronización bidireccional", de: "Bidirektionale Synchronisierung",
          fr: "Synchronisation bidirectionnelle", pt: "Sincronização bidirecional",
        })[language] || "Two-way sync";
        const syncHelp = ({
          es: "Las compras o tareas pendientes de Better ToDo se envían a todos los destinos seleccionados.",
          de: "Offene Einträge aus Better ToDo werden an alle ausgewählten Listen gesendet.",
          fr: "Les éléments en attente de Better ToDo sont envoyés à toutes les listes sélectionnées.",
          pt: "Os itens pendentes do Better ToDo são enviados para todas as listas selecionadas.",
        })[language] || "Open Better ToDo items are sent to every selected list.";
        const [noDestinations, inUse, notWritable] = ({
          es: ["No hay listas externas compatibles para vincular.",
            "Ya se usa en otra lista o para importar compras.", "Home Assistant no permite agregar y editar elementos en esta lista."],
          de: ["Keine kompatiblen externen Listen zum Verknüpfen.",
            "Wird bereits in einer anderen Liste oder für den Einkaufsimport verwendet.", "Home Assistant kann hier keine Einträge erstellen und bearbeiten."],
          fr: ["Aucune liste externe compatible à associer.",
            "Déjà utilisée par une autre liste ou pour l’importation des achats.", "Home Assistant ne permet pas d’ajouter et de modifier des éléments dans cette liste."],
          pt: ["Não há listas externas compatíveis para vincular.",
            "Já usada em outra lista ou para importar compras.", "O Home Assistant não permite adicionar e editar itens nesta lista."],
        })[language] || ["No compatible external lists to link.",
          "Already used by another list or for shopping import.", "Home Assistant cannot add and edit items in this list."];
        const movesFromShopping = ({
          es: "Al vincularla aquí, dejará de importar elementos a Compras.",
          de: "Durch das Verknüpfen hier endet der Import in die Einkaufsliste.",
          fr: "L’association ici arrêtera l’importation vers la liste de courses.",
          pt: "Vincular aqui interromperá a importação para a lista de compras.",
        })[language] || "Linking here will stop importing items into Shopping.";
        const destinations = (current?.original?.external_lists || []).filter(
          (list) => list.can_link || list.link_blocked,
        );
        const shoppingSources = current?.sharedCleanup
          ? (current.original.external_lists || []).filter(
            (list) => list.can_sync && !current.targets.has(list.id),
          ) : [];
        const [importLabel, importHelp] = _shoppingImportLabels[language] || _shoppingImportLabels.en;
        return html`
          <dialog class="list-settings" aria-labelledby="better-todo-list-settings-title"
            @cancel=${(event) => {
              event.preventDefault();
              if (!this._listSettings?.saving) this._closeListSettings();
            }}>
            ${current ? html`
              <h2 id="better-todo-list-settings-title">${title}</h2>
              <form @submit=${this._saveListSettings}>
                ${current.loading ? html`<p role="status">${L("ui.common.loading", "Loading…")}</p>` : ""}
                ${current.name !== undefined ? html`
                  <fieldset ?disabled=${current.saving}>
                    <label for="better-todo-list-name">${name}</label>
                    <input id="better-todo-list-name" name="name" .value=${current.name} required
                      @input=${(event) => { this._listSettings = { ...current, name: event.target.value }; }}>
                    <label class="cleanup-toggle">
                      <input type="checkbox" .checked=${current.enabled}
                        @change=${(event) => { this._listSettings = { ...current, enabled: event.target.checked }; }}>
                      ${cleanup}
                    </label>
                    ${current.enabled ? html`
                      <label for="better-todo-list-retention">${retention}</label>
                      <select id="better-todo-list-retention" .value=${current.custom ? "custom" : "default"}
                        @change=${(event) => { this._listSettings = {
                          ...current, custom: event.target.value === "custom", period: 1, unit: "weeks",
                        }; }}>
                        <option value="default">${defaultPeriod}</option>
                        <option value="custom">${customPeriod}</option>
                      </select>
                      ${current.custom ? html`
                        <label for="better-todo-list-period">${retention}</label>
                        <input id="better-todo-list-period" type="number" min="1" step="1" required
                          .value=${Number.isNaN(current.period) ? "" : String(current.period)}
                          @input=${(event) => { this._listSettings = { ...current, period: event.target.valueAsNumber }; }}>
                        <label for="better-todo-list-unit">${unitLabel}</label>
                        <select id="better-todo-list-unit" .value=${current.unit}
                          @change=${(event) => { this._listSettings = { ...current, unit: event.target.value }; }}>
                          <option value="weeks">${weeks}</option>
                          <option value="months">${months}</option>
                        </select>
                      ` : ""}
                    ` : ""}
                    ${current.sharedCleanup ? html`<p class="settings-help">${shared}</p>` : ""}
                  </fieldset>
                ` : ""}
                ${current.original ? html`
                  <fieldset ?disabled=${current.saving}>
                    <legend>${syncLabel}</legend>
                    <p class="settings-help">${syncHelp}</p>
                    ${destinations.length ? destinations.map((list) => html`
                      <label class="cleanup-toggle">
                        <input type="checkbox" .checked=${current.targets.has(list.id)} ?disabled=${!list.can_link}
                          @change=${({ target }) => {
                            const targets = new Set(current.targets);
                            if (target.checked) targets.add(list.id);
                            else targets.delete(list.id);
                            this._listSettings = { ...current, targets };
                          }}>
                        <span>
                          ${list.name} (${list.entity_id})
                          ${list.link_blocked ? html`<small class="settings-help sync-blocked">
                            ${list.link_blocked === "in_use" ? inUse : notWritable}
                          </small>` : ""}
                          ${list.moves_from_shopping ? html`<small class="settings-help sync-blocked">
                            ${movesFromShopping}
                          </small>` : ""}
                        </span>
                      </label>
                    `) : html`<p class="settings-help">${noDestinations}</p>`}
                  </fieldset>
                  ${shoppingSources.length ? html`
                    <fieldset ?disabled=${current.saving}>
                      <legend>${importLabel}</legend>
                      <p class="settings-help">${importHelp}</p>
                      ${shoppingSources.map((list) => html`
                        <label class="cleanup-toggle">
                          <input type="checkbox" .checked=${current.sources.has(list.entity_id)}
                            @change=${({ target }) => {
                              const sources = new Set(current.sources);
                              if (target.checked) sources.add(list.entity_id);
                              else sources.delete(list.entity_id);
                              this._listSettings = { ...current, sources };
                            }}>
                          ${list.name} (${list.entity_id})
                        </label>
                      `)}
                    </fieldset>
                  ` : ""}
                ` : ""}
                ${current.error ? html`<p role="alert">${current.error}</p>` : ""}
                <div class="settings-actions">
                  <button type="button" class="board-button" ?disabled=${current.saving}
                    @click=${this._closeListSettings}>${L("ui.common.cancel", "Cancel")}</button>
                  ${current.original ? html`
                    <button type="submit" class="board-button primary"
                      ?disabled=${current.saving || !current.name.trim()}>
                      ${L("ui.common.save", "Save")}
                    </button>
                  ` : ""}
                </div>
              </form>
            ` : ""}
          </dialog>
        `;
      }

      _setSelectedEntity(entityId) {
        if (entityId === this._selectedEntityId) return;
        this._selectedEntityId = entityId;
        const workspace = this.shadowRoot?.querySelector(".workspace");
        if (workspace) workspace.scrollTop = 0;
        try {
          sessionStorage.setItem("better-todo-selected-entity", entityId);
        } catch {
          // The current selection still works without browser storage.
        }
      }

      _toggleCompleted() {
        return this._savePanelPreferences({ hide_completed: !this._hideCompleted });
      }

      async _openAppearance() {
        if (this._themePreview !== null) return;
        this._themePreview = this._panelTheme;
        await this.updateComplete;
        if (this.isConnected && this._themePreview !== null) {
          this.shadowRoot.querySelector(".appearance-dialog").showModal();
        }
      }

      _closeAppearance() {
        this.shadowRoot?.querySelector(".appearance-dialog")?.close();
        this._themePreview = null;
      }

      _saveAppearance(event) {
        event.preventDefault();
        if (!_panelThemes.includes(this._themePreview)) return;
        const saved = this._savePanelPreferences({ theme: this._themePreview });
        this._closeAppearance();
        return saved;
      }

      _renderAppearance(appearance, themeNames) {
        const L = (key, fallback) => this.hass?.localize(key) || fallback;
        return html`
          <dialog class="appearance-dialog" aria-labelledby="better-todo-appearance-title"
            @cancel=${(event) => { event.preventDefault(); this._closeAppearance(); }}>
            <h2 id="better-todo-appearance-title">${appearance}</h2>
            <form @submit=${this._saveAppearance}>
              <div class="theme-options" role="radiogroup" aria-labelledby="better-todo-appearance-title">
                ${_panelThemes.map((theme, index) => html`
                  <label class="theme-option">
                    <input type="radio" name="theme" value=${theme}
                      .checked=${theme === (this._themePreview ?? this._panelTheme)}
                      @change=${() => { this._themePreview = theme; }}>
                    <span>${themeNames[index]}</span>
                    <span class="theme-swatches" aria-hidden="true" data-theme=${theme}
                      ?data-palette=${_isColorPalette(theme)}>
                      <span></span><span></span><span></span>
                    </span>
                  </label>
                `)}
              </div>
              <div class="settings-actions">
                <button type="button" class="board-button" @click=${this._closeAppearance}>
                  ${L("ui.common.cancel", "Cancel")}
                </button>
                <button type="submit" class="board-button primary">${L("ui.common.save", "Save")}</button>
              </div>
            </form>
          </dialog>
        `;
      }

      async _revealNewList() {
        this._creatingList = true;
        this._listError = "";
        await this.updateComplete;
        this.shadowRoot.querySelector(".new-list-form input")?.focus();
      }

      async _createList(event) {
        event.preventDefault();
        const input = event.currentTarget.elements.namedItem("name");
        const name = input.value.trim();
        if (!name || this._savingList) return;
        this._savingList = true;
        this._listError = "";
        const url = "config/config_entries/flow";
        let flowId;
        const L = (key, fallback) => this.hass.localize(key) || fallback;
        try {
          let flow = await this.hass.callApi("POST", url, { handler: "better_todo" });
          flowId = flow.flow_id;
          if (flow.type === "menu") {
            flow = await this.hass.callApi("POST", `${url}/${flowId}`, { next_step_id: "task_list" });
          }
          if (flow.type !== "form" || !["task_list", "user"].includes(flow.step_id)) {
            throw new Error(L("ui.common.error", "Could not create list"));
          }
          const result = await this.hass.callApi("POST", `${url}/${flowId}`, { todo_list_name: name });
          if (result.type !== "create_entry") {
            throw new Error(result.reason === "already_configured"
              ? L("ui.panel.config.integrations.config_flow.abort.already_configured", "A list with this name already exists")
              : L("ui.common.error", "Could not create list"));
          }
          flowId = undefined;
          this._creatingList = false;
        } catch (err) {
          this._listError = err?.body?.message || err?.message || L("ui.common.error", "Could not create list");
        } finally {
          if (flowId) this.hass.callApi("DELETE", `${url}/${flowId}`).catch(() => {});
          this._savingList = false;
        }
      }

      connectedCallback() {
        super.connectedCallback();
        this._resizeObserver.observe(this);
        window.addEventListener("focus", this._onIntegrationFocus);
      }

      disconnectedCallback() {
        super.disconnectedCallback();
        this._resizeObserver.disconnect();
        window.removeEventListener("focus", this._onIntegrationFocus);
        this._externalSync = null;
        if (this._listSettings) this._closeListSettings();
        if (this._externalLists) this._closeExternalLists();
        if (this._themePreview !== null) this._closeAppearance();
      }

      willUpdate(changedProps) {
        super.willUpdate(changedProps);
        if (changedProps.has("hass")) this._loadPanelPreferences();
        if (this.hass && (!this.hass.states?.[this._selectedEntityId] || this._hiddenLists.has(this._selectedEntityId))) {
          this._selectedEntityId = this._getVisibleLists()[0]?.entity_id ?? null;
        }
      }

      render() {
        const lists = this._getVisibleLists();
        const [myLists, newList] = _boardText(this.hass);
        const isShopping = this._isShoppingList(this._selectedEntityId);
        const language = this.hass?.locale?.language?.split("-")[0];
        const [appearance, ...themeNames] = _appearanceLabels[language] || _appearanceLabels.en;
        const theme = this._themePreview ?? this._panelTheme;
        const externalLabels = _externalListLabels[language] || _externalListLabels.en;
        return html`
          <div class="shell ${this._compact ? "compact" : ""}" ?data-dark=${this.hass?.themes?.darkMode}
            data-theme=${theme} ?data-palette=${_isColorPalette(theme)}>
            <aside class="sidebar">
              <div class="panel-heading">
                <div class="brand">
                  ${(this.narrow || this.hass?.dockedSidebar === "always_hidden") &&
                    !this.hass?.kioskMode && !this.hass?.auth?.external?.config?.hasSidebar
                    ? html`
                      <button type="button" class="menu-toggle"
                        aria-label=${this.hass?.localize("ui.sidebar.sidebar_toggle") || "Toggle sidebar"}
                        @click=${() => this.dispatchEvent(new Event("hass-toggle-menu", { bubbles: true, composed: true }))}>
                        ${_icon("bars")}
                      </button>
                    ` : ""}
                  <span class="brand-mark">${_icon("squareCheck")}</span>
                  <span>Better ToDo</span>
                </div>
                <button type="button" class="appearance-button" aria-haspopup="dialog" @click=${this._openPanelSettings}>
                  ${_icon("gear")} ${externalLabels[0]}
                </button>
              </div>
              <div class="list-links">
                <h2>${myLists}</h2>
                <nav aria-label=${myLists}>
                  ${lists.map((list) => html`
                    <button type="button" aria-current=${list.entity_id === this._selectedEntityId ? "true" : "false"}
                      @click=${() => this._setSelectedEntity(list.entity_id)}>
                      ${_icon(_listIcon(list))}<span>${_computeStateName(list)}</span>
                    </button>
                  `)}
                </nav>
              </div>
              ${this._compact && lists.length ? html`
                <select class="list-picker" aria-label=${myLists} @change=${(event) => this._setSelectedEntity(event.target.value)}>
                  ${lists.map((list) => html`<option value=${list.entity_id} .selected=${list.entity_id === this._selectedEntityId}>
                    ${_computeStateName(list)}
                  </option>`)}
                </select>
              ` : ""}
              ${this.hass?.user?.is_admin ? html`
                <div class="list-create">
                  ${this._creatingList ? html`
                    <form class="new-list-form" @submit=${this._createList}>
                      <input name="name" aria-label=${newList} placeholder=${newList} required ?disabled=${this._savingList}>
                      <div>
                        <button type="button" ?disabled=${this._savingList}
                          @click=${() => { this._creatingList = false; }}>
                          ${this.hass.localize("ui.common.cancel") || "Cancel"}
                        </button>
                        <button type="submit" ?disabled=${this._savingList}>${newList}</button>
                      </div>
                      ${this._listError ? html`<p role="alert">${this._listError}</p>` : ""}
                    </form>
                  ` : html`<button type="button" class="new-list" @click=${this._revealNewList}>${_icon("plus")} ${newList}</button>`}
                </div>
              ` : ""}
            </aside>
            <main class="workspace">
              ${this._preferencesError ? html`<p role="alert">${this._preferencesError}</p>` : ""}
              ${this._selectedEntityId ? isShopping ? html`
                <better-todo-shopping-list-v1710 .hass=${this.hass} .entityId=${this._selectedEntityId}
                  .hideCompleted=${this._hideCompleted} .canConfigure=${this._canConfigureList}
                  .completionPreferences=${this._completionPreferences}
                  @toggle-completed=${this._toggleCompleted} @configure-list=${this._openListSettings}>
                </better-todo-shopping-list-v1710>
              ` : html`
                <better-todo-task-list-v1710 .hass=${this.hass} .entityId=${this._selectedEntityId}
                  .hideCompleted=${this._hideCompleted} .canConfigure=${this._canConfigureList}
                  .completionPreferences=${this._completionPreferences}
                  @toggle-completed=${this._toggleCompleted} @configure-list=${this._openListSettings}>
                </better-todo-task-list-v1710>
              ` : html`<p>${this.hass?.localize("ui.panel.todo.no_lists") || "No lists found."}</p>`}
            </main>
            ${this._renderListSettings()}
            ${this._renderPanelSettings(appearance, externalLabels)}
            ${this._renderAppearance(appearance, themeNames)}
          </div>
        `;
      }

      static get styles() {
        return [_boardStyles, css`
          :host { display: block; }
          .shell, .theme-swatches {
            --bt-canvas: #fbf5ef; --bt-surface: #fffcf9; --bt-ink: #271629; --bt-muted: #685a69;
            --bt-neutral: #f2eae4; --bt-border: #e9dcd9; --bt-accent: #5b2167;
            --bt-primary: #732487; --bt-lilac: #eadaf6; --bt-peach: #fbe3d0;
            --bt-avatar: #d3a5ee; --bt-avatar-warm: #ffc59c; --bt-done: #628723;
            --bt-on-primary: #fff;
            --bt-sidebar: #35123e; --bt-sidebar-ink: #fff6ff; --bt-sidebar-muted: #e8cbed;
            --bt-sidebar-mark: #e1bdff; --bt-sidebar-focus: #d6eb77;
            --bt-sidebar-active: #81468c; --bt-sidebar-hover: #53265e; --bt-sidebar-action: #ecd6f9;
            --bt-progress-ink: #303900; --bt-progress-badge: #c6ed33;
            --bt-progress-accent: #a6c522; --bt-progress-fill: #b4da26;
          }
          .shell[data-dark], .shell[data-dark] .theme-swatches {
            --bt-canvas: #211b25; --bt-surface: #33283a; --bt-ink: #f8eefb; --bt-muted: #d4c4d5;
            --bt-neutral: #2c2231; --bt-border: #55465c; --bt-accent: #e3b0f3;
            --bt-primary: #8734a0; --bt-lilac: #48304f; --bt-peach: #573a34;
            --bt-avatar: #755089; --bt-avatar-warm: #8e5544; --bt-done: #c0ed5e;
          }
          /* Homebridge UI palette seeds adapted to Better ToDo's panel tokens. */
          [data-theme="orange"]      { --bt-hue: #ff9800; --bt-shade: #ef6c00; --bt-night-hue: #ffa000; }
          [data-theme="red"]         { --bt-hue: #f44336; --bt-shade: #d32f2f; --bt-night-hue: #d32f2f; }
          [data-theme="pink"]        { --bt-hue: #e91e63; --bt-shade: #c2185b; --bt-night-hue: #c2185b; }
          [data-theme="purple"]      { --bt-hue: #9c27b0; --bt-shade: #421367; --bt-night-hue: #9c27b0; }
          [data-theme="deep-purple"] { --bt-hue: #673ab7; --bt-shade: #4527a0; --bt-night-hue: #673ab7; }
          [data-theme="indigo"]      { --bt-hue: #3f51b5; --bt-shade: #303f9f; --bt-night-hue: #3f51b5; }
          [data-theme="blue"]        { --bt-hue: #4949af; --bt-shade: #000070; --bt-night-hue: #2196f3; }
          [data-theme="blue-grey"]   { --bt-hue: #607d8b; --bt-shade: #455a64; --bt-night-hue: #607d8b; }
          [data-theme="cyan"]        { --bt-hue: #00bcd4; --bt-shade: #00838f; --bt-night-hue: #00838f; }
          [data-theme="green"]       { --bt-hue: #4caf50; --bt-shade: #388e3c; --bt-night-hue: #388e3c; }
          [data-theme="teal"]        { --bt-hue: #009688; --bt-shade: #00695c; --bt-night-hue: #009688; }
          [data-theme="grey"]        { --bt-hue: #9e9e9e; --bt-shade: #616161; --bt-night-hue: #9e9e9e; }
          [data-theme="brown"]       { --bt-hue: #795548; --bt-shade: #4e342e; --bt-night-hue: #795548; }
          [data-palette] {
            --bt-canvas: #f3f4f6; --bt-surface: #fff; --bt-ink: #20242c; --bt-muted: #4b5563;
            --bt-neutral: #eceef2; --bt-border: #c6ccd5; --bt-done: #28703f;
            --bt-primary: color-mix(in srgb, var(--bt-shade) 72%, black);
            --bt-accent: var(--bt-primary);
            --bt-lilac: color-mix(in srgb, var(--bt-hue) 15%, white);
            --bt-peach: color-mix(in srgb, var(--bt-hue) 9%, white);
            --bt-sidebar: color-mix(in srgb, var(--bt-shade) 62%, black);
            --bt-sidebar-hover: color-mix(in srgb, var(--bt-hue) 16%, var(--bt-sidebar));
            --bt-sidebar-active: color-mix(in srgb, var(--bt-hue) 24%, var(--bt-sidebar));
          }
          :is(.shell[data-dark], .shell[data-dark] .theme-swatches)[data-palette] {
            --bt-canvas: #141414; --bt-surface: #242424; --bt-ink: #f5f5f5; --bt-muted: #c1c1c1;
            --bt-neutral: #2b2b2b; --bt-border: #5d5d5d; --bt-done: #a4dfb2;
            --bt-primary: color-mix(in srgb, var(--bt-night-hue) 57%, white);
            --bt-lilac: color-mix(in srgb, var(--bt-night-hue) 27%, #242424);
            --bt-peach: color-mix(in srgb, var(--bt-night-hue) 15%, #242424);
            --bt-sidebar: #191919;
            --bt-sidebar-hover: color-mix(in srgb, var(--bt-night-hue) 18%, var(--bt-sidebar));
            --bt-sidebar-active: color-mix(in srgb, var(--bt-night-hue) 36%, var(--bt-sidebar));
          }
          [data-theme="high-contrast"] {
            --bt-canvas: #fff; --bt-surface: #fff; --bt-ink: #000; --bt-muted: #222;
            --bt-neutral: #f3f3f3; --bt-border: #000; --bt-accent: #003fca;
            --bt-primary: #003fca; --bt-lilac: #e5eeff; --bt-peach: #fff3b3; --bt-done: #003fca;
            --bt-sidebar: #000; --bt-sidebar-active: #003fca; --bt-sidebar-hover: #333;
          }
          :is(.shell[data-dark], .shell[data-dark] .theme-swatches)[data-theme="high-contrast"] {
            --bt-canvas: #000; --bt-surface: #131313; --bt-ink: #fff; --bt-muted: #eee;
            --bt-neutral: #080808; --bt-border: #fff; --bt-accent: #ffea00;
            --bt-primary: #ffea00; --bt-lilac: #292929; --bt-peach: #353000; --bt-done: #ffea00;
            --bt-sidebar: #1d1d1d; --bt-sidebar-active: #443e00; --bt-sidebar-hover: #343434;
          }
          .shell:not([data-theme="default"]) {
            --bt-editor-ink: var(--bt-ink); --bt-editor-muted: var(--bt-muted);
            --bt-editor-border: var(--bt-border); --bt-editor-neutral: var(--bt-neutral);
            --bt-editor-accent: var(--bt-accent); --bt-editor-primary: var(--bt-primary);
            --bt-editor-on-primary: var(--bt-on-primary);
            --bt-sidebar-ink: #fff; --bt-sidebar-muted: #fff;
            --bt-sidebar-mark: var(--bt-sidebar-action); --bt-sidebar-focus: var(--bt-sidebar-action);
            --bt-sidebar-action: var(--bt-lilac);
            --bt-progress-ink: var(--bt-on-primary); --bt-progress-badge: var(--bt-primary);
            --bt-progress-accent: var(--bt-primary); --bt-progress-fill: var(--bt-primary);
            --bt-avatar: var(--bt-lilac); --bt-avatar-warm: var(--bt-peach);
            --bt-overdue: #a30000;
          }
          .shell[data-dark]:not([data-theme="default"]) {
            --bt-on-primary: #151515;
            --bt-sidebar-action: var(--bt-primary);
            --bt-overdue: #ffb3a7;
          }
          .shell {
            min-height: 100dvh; box-sizing: border-box; display: grid;
            grid-template-columns: clamp(165px, 19%, 248px) minmax(0, 1fr);
            background: var(--bt-canvas); color: var(--bt-ink);
          }
          .shell:not(.compact) {
            --available-height: calc(100dvh - var(--safe-area-inset-top, 0px) - var(--safe-area-inset-bottom, 0px));
            block-size: var(--available-height);
            min-height: 0;
            grid-template-rows: minmax(0, 1fr);
          }
          .shell:not(.compact) .workspace {
            min-block-size: 0;
            overflow-y: auto;
            overscroll-behavior-y: contain;
          }
          .shell:not(.compact) .list-links {
            min-block-size: 0;
            overflow-y: auto;
          }
          .sidebar {
            display: flex; flex-direction: column; gap: 22px; min-width: 0; padding: 20px 12px;
            color: var(--bt-sidebar-ink); background: var(--bt-sidebar);
            border-start-end-radius: 16px; border-end-end-radius: 16px;
          }
          .panel-heading { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px; }
          .brand { display: flex; align-items: center; gap: 8px; font-size: clamp(1rem, 2vw, 1.4rem); font-weight: 750; }
          .brand-mark { display: grid; place-items: center; color: var(--bt-sidebar-mark); font-size: 1.25em; }
          .list-links h2 { margin: 0 0 9px 8px; font-size: .95rem; color: var(--bt-sidebar-muted); }
          nav { display: grid; gap: 5px; }
          .sidebar button, .sidebar input, .list-picker {
            font: inherit; color: inherit; border: 0; background: transparent; border-radius: 9px;
          }
          .sidebar button { cursor: pointer; min-height: 42px; }
          .sidebar button:disabled { opacity: .65; cursor: default; }
          .sidebar button:focus-visible, .sidebar input:focus-visible, .list-picker:focus-visible {
            outline: 2px solid var(--bt-sidebar-focus); outline-offset: 2px;
          }
          nav button {
            display: flex; align-items: center; gap: 10px; padding: 8px; width: 100%;
            text-align: start; font-weight: 550;
          }
          nav button span { min-width: 0; overflow-wrap: anywhere; }
          nav button svg { flex: 0 0 auto; }
          nav button[aria-current="true"] { background: var(--bt-sidebar-active); font-weight: 700; }
          .shell[data-theme="high-contrast"] nav button[aria-current="true"] {
            box-shadow: inset 0 0 0 2px var(--bt-sidebar-focus);
          }
          nav button:hover:not([aria-current="true"]), .sidebar .appearance-button:hover { background: var(--bt-sidebar-hover); }
          .menu-toggle { padding-inline: 8px; }
          .sidebar .appearance-button {
            display: inline-flex; align-items: center; gap: 7px;
            padding: 6px 8px; min-width: 0; text-align: start; overflow-wrap: anywhere;
          }
          .appearance-button svg { flex: 0 0 auto; }
          .list-create { margin-block-start: auto; }
          .new-list {
            display: flex; align-items: center; justify-content: center; gap: 8px;
            width: 100%; padding: 8px;
          }
          .sidebar .new-list, .new-list-form button[type="submit"] {
            background: var(--bt-sidebar-action); color: var(--bt-sidebar); font-weight: 700;
          }
          .new-list-form { display: grid; gap: 8px; }
          .new-list-form input, .list-picker {
            min-width: 0; width: 100%; box-sizing: border-box; padding: 9px; background: var(--bt-sidebar-hover);
          }
          .new-list-form div { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: 4px; }
          .new-list-form p { margin: 0; overflow-wrap: anywhere; }
          .sidebar input::placeholder { color: var(--bt-sidebar-muted); }
          .workspace {
            width: 100%; max-width: 1480px; min-width: 0; box-sizing: border-box; margin-inline: auto;
            padding: clamp(14px, 3vw, 36px) clamp(12px, 2.5vw, 30px) 36px;
          }
          .list-settings, .appearance-dialog, .panel-settings, .external-lists, .integration-settings {
            width: min(430px, calc(100% - 28px)); max-height: calc(100dvh - 28px);
            box-sizing: border-box; padding: clamp(16px, 5vw, 24px); overflow: auto;
            border: 1px solid var(--bt-border); border-radius: 16px;
            background: var(--bt-surface); color: var(--bt-ink); box-shadow: 0 20px 60px #0004;
          }
          .list-settings::backdrop { background: #160b1a99; }
          .appearance-dialog::backdrop, .panel-settings::backdrop, .external-lists::backdrop, .integration-settings::backdrop { background: #0004; }
          .list-settings h2, .appearance-dialog h2, .panel-settings h2, .external-lists h2, .integration-settings h2 { margin: 0 0 16px; font-size: 1.25rem; }
          .appearance-dialog form, .theme-options { display: grid; gap: 8px; }
          .appearance-dialog { width: min(560px, calc(100% - 28px)); }
          .theme-options { grid-template-columns: repeat(auto-fit, minmax(min(100%, 205px), 1fr)); }
          .settings-sections { display: grid; gap: 8px; }
          .completion-preferences { display: grid; gap: 6px; }
          .completion-preferences p { margin: 0; }
          .completion-minutes { display: flex; align-items: center; flex-wrap: wrap; gap: 8px; }
          .completion-minutes input {
            inline-size: 5rem; padding: 6px; border: 1px solid var(--bt-border); border-radius: 8px;
            background: var(--bt-neutral); color: inherit; font: inherit;
          }
          .integration-settings { width: min(590px, calc(100% - 28px)); }
          .integration-settings p { margin: 6px 0; }
          .external-provider-group { border-top: 1px solid var(--bt-border); padding-block: 4px; }
          .external-provider { border-radius: 8px; background: var(--bt-neutral); margin-bottom: 6px; }
          .integration-settings summary { cursor: pointer; padding: 8px; font-weight: 700; }
          .external-provider-group > summary { padding-inline: 0; }
          .integration-settings summary small { float: right; padding-inline: 6px; color: var(--bt-muted); }
          .external-provider-body { padding: 0 10px 10px; display: grid; gap: 6px; }
          .external-provider-link { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 6px; }
          .external-provider-link small { display: block; }
          .integration-settings fieldset { border: 0; padding: 0; margin: 0; min-width: 0; display: grid; gap: 6px; }
          .external-link-fields { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 155px), 1fr)); gap: 8px; }
          .external-link-fields label { display: grid; gap: 4px; min-width: 0; }
          .integration-settings select { box-sizing: border-box; min-width: 0; width: 100%; padding: 7px; font: inherit;
            border: 1px solid var(--bt-border); border-radius: 8px; background: var(--bt-surface); color: var(--bt-ink); }
          .integration-settings a.board-button { text-decoration: none; }
          .external-list-options { border: 1px solid var(--bt-border); border-radius: 10px; padding: 0 12px; margin: 0 0 12px; min-width: 0; }
          .external-list-options legend { font-weight: 700; }
          .external-list-option { display: grid; gap: 4px; border-top: 1px solid var(--bt-border); padding: 10px 0; }
          .external-list-option:first-of-type { border-top: 0; }
          .external-list-option small { color: var(--secondary-text-color); overflow-wrap: anywhere; }
          .external-list-option label { display: flex; align-items: center; gap: 6px; }
          .theme-option {
            display: grid; grid-template-columns: auto minmax(0, 1fr) auto; gap: 8px; align-items: center;
            min-height: 44px; box-sizing: border-box; padding: 6px 8px; cursor: pointer;
            border: 1px solid var(--bt-border); border-radius: 8px; overflow-wrap: anywhere;
          }
          .theme-option:has(:checked) { background: var(--bt-neutral); border-color: var(--bt-accent); }
          .theme-option input { margin: 0; accent-color: var(--bt-primary); }
          .theme-option:focus-within { outline: 2px solid var(--bt-accent); }
          .theme-swatches { display: flex; gap: 2px; }
          .theme-swatches span {
            width: 14px; height: 14px; border-radius: 50%; border: 1px solid var(--bt-border);
          }
          .theme-swatches span:nth-child(1) { background: var(--bt-canvas); }
          .theme-swatches span:nth-child(2) { background: var(--bt-sidebar); }
          .theme-swatches span:nth-child(3) { background: var(--bt-accent); }
          .list-settings form, .list-settings fieldset { display: grid; gap: 8px; }
          .list-settings fieldset { min-width: 0; border: 0; margin: 0; padding: 0; }
          .list-settings p { margin: 0; }
          .list-settings label { font-weight: 600; }
          .list-settings input:not([type="checkbox"]), .list-settings select {
            box-sizing: border-box; width: 100%; padding: 9px; font: inherit;
            border: 1px solid var(--bt-border); border-radius: 8px;
            background: var(--bt-neutral); color: var(--bt-ink);
          }
          .cleanup-toggle { display: flex; align-items: center; gap: 8px; padding-block: 6px; }
          .cleanup-toggle input { inline-size: 1.1em; block-size: 1.1em; accent-color: var(--bt-primary); }
          .settings-help { color: var(--bt-muted); font-size: .9rem; }
          .sync-blocked { display: block; }
          .settings-actions { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: 8px; margin-top: 8px; }
          .compact { grid-template-columns: minmax(0, 1fr); grid-template-rows: auto 1fr; }
          .compact .sidebar {
            display: grid; grid-template-columns: minmax(0, 1fr) auto;
            align-items: center; gap: 8px; border-radius: 0; padding: 10px 12px;
          }
          .compact .list-links { display: none; }
          .compact .workspace { --shopping-column-limit: 1; }
          .compact .panel-heading { grid-column: 1 / -1; }
          .compact .list-picker { grid-column: 1; }
          .compact .list-create { grid-column: 2; grid-row: 2; margin-block-start: 0; }
          .compact .list-create:has(.new-list-form) { grid-column: 1 / -1; grid-row: auto; }
          .list-picker option { color: var(--bt-sidebar-ink); background: var(--bt-sidebar); }
        `];
      }
    }

    customElements.define("better-todo-panel-v1710", BetterTodoPanel);
  }

  // ── Registration entry point ────────────────────────────────────────────────
  // Prefer any already-defined Lit host. Unlike ha-card, the application root
  // is present even when a custom panel is the first route after a cold boot.
  if (
    customElements.get("ha-card") ||
    customElements.get("home-assistant") ||
    customElements.get("hc-main") ||
    customElements.get("ha-panel-lovelace")
  ) {
    _definePanel();
  } else {
    Promise.race([
      customElements.whenDefined("home-assistant"),
      customElements.whenDefined("hc-main"),
      customElements.whenDefined("ha-card"),
      customElements.whenDefined("ha-panel-lovelace"),
    ]).then(_definePanel);
  }
})();

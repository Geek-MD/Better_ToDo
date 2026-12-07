(() => {
  // Monochrome version of brand/icon.png for Home Assistant's themed sidebar.
  const path = [
    "M12 1a11 11 0 1 1 0 22 11 11 0 0 1 0-22Z",
    "M7 19.5h10a1.5 1.5 0 0 0 1.5-1.5V7.5A1.5 1.5 0 0 0 17 6h-3",
    "a2.2 2.2 0 0 0-4 0H7a1.5 1.5 0 0 0-1.5 1.5V18A1.5 1.5 0 0 0 7 19.5Z",
    "M7 7.5h1.5v1.35h7V7.5H17V18H7Z",
    "M12 5.9a.75.75 0 1 1 0 1.5.75.75 0 0 1 0-1.5Z",
    "M8.6 13.85l2.6 2.6 4.75-4.75-1.05-1.05-3.7 3.7-1.55-1.55Z",
  ].join(" ");

  window.customIcons ??= {};
  window.customIcons["better-todo"] = {
    getIcon: async (name) => ({ path: name === "logo" ? path : "", viewBox: "0 0 24 24" }),
  };
})();

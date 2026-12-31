(function () {
  const root = document.documentElement;
  const buttons = Array.from(document.querySelectorAll("[data-lang-switch]"));
  const stored = window.localStorage.getItem("preferred-language");
  const initial = stored === "zh" || stored === "en" ? stored : "en";

  function setLanguage(language) {
    root.dataset.lang = language;
    root.lang = language === "zh" ? "zh-CN" : "en";
    window.localStorage.setItem("preferred-language", language);

    buttons.forEach((button) => {
      const isActive = button.dataset.langSwitch === language;
      button.setAttribute("aria-pressed", String(isActive));
    });
  }

  buttons.forEach((button) => {
    button.addEventListener("click", () => setLanguage(button.dataset.langSwitch));
  });

  setLanguage(initial);
})();

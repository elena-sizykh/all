const themeButtons = document.querySelectorAll("[data-theme-option]");

const setTheme = (theme) => {
  document.body.dataset.theme = theme;

  themeButtons.forEach((button) => {
    button.classList.toggle("is-active", button.dataset.themeOption === theme);
  });
};

themeButtons.forEach((button) => {
  button.addEventListener("click", () => setTheme(button.dataset.themeOption));
});

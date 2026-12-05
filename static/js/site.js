(() => {
  const syncActiveNavigation = () => {
    const path = window.location.pathname.replace(/\/$/, "") || "/";
    const current = path === "/dashboard" ? "dashboard"
      : path === "/lector-fichas" ? "images"
      : path === "/sobre-proyecto" ? "about"
      : window.location.hash === "#predictor" ? "predictor"
      : window.location.hash === "#como-funciona" ? "how"
      : "home";

    document.querySelectorAll("[data-nav-key]").forEach((link) => {
      const active = link.dataset.navKey === current;
      link.classList.toggle("active", active);
      if (active) link.setAttribute("aria-current", "page");
      else link.removeAttribute("aria-current");
    });
  };

  syncActiveNavigation();
  window.addEventListener("hashchange", syncActiveNavigation);

  const menuButton = document.querySelector("[data-menu-toggle]");
  const mobileMenu = document.querySelector("#mobile-menu");

  if (menuButton && mobileMenu) {
    const setMenuOpen = (open) => {
      menuButton.setAttribute("aria-expanded", String(open));
      menuButton.setAttribute("aria-label", open ? "Cerrar menú de navegación" : "Abrir menú de navegación");
      mobileMenu.classList.toggle("is-open", open);
      document.body.classList.toggle("menu-is-open", open);
    };

    menuButton.addEventListener("click", () => {
      setMenuOpen(menuButton.getAttribute("aria-expanded") !== "true");
    });
    mobileMenu.querySelectorAll("a").forEach((link) => {
      link.addEventListener("click", () => setMenuOpen(false));
    });
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape") setMenuOpen(false);
    });
    document.addEventListener("click", (event) => {
      if (!mobileMenu.contains(event.target) && !menuButton.contains(event.target)) setMenuOpen(false);
    });
  }

  const initCarousel = (scope = document) => {
    const slides = [...scope.querySelectorAll("[data-hero-slide]")];
    const dots = [...scope.querySelectorAll("[data-hero-dot]")];
    if (!slides.length) return;

    let current = 0;
    const showSlide = (index) => {
      current = (index + slides.length) % slides.length;
      slides.forEach((slide, slideIndex) => {
        const active = slideIndex === current;
        slide.classList.toggle("active", active);
        slide.setAttribute("aria-hidden", String(!active));
      });
      dots.forEach((dot, dotIndex) => {
        const active = dotIndex === current;
        dot.classList.toggle("active", active);
        dot.setAttribute("aria-pressed", String(active));
      });
    };

    scope.querySelector("[data-hero-previous]")?.addEventListener("click", () => showSlide(current - 1));
    scope.querySelector("[data-hero-next]")?.addEventListener("click", () => showSlide(current + 1));
    dots.forEach((dot) => dot.addEventListener("click", () => showSlide(Number(dot.dataset.heroDot))));
    showSlide(0);
  };

  initCarousel();
})();

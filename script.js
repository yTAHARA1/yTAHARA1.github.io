

document.addEventListener("DOMContentLoaded", () => {


    const observerOptions = {
        root: null,
        rootMargin: "0px",
        threshold: 0.1
    };

    const revealObserver = new IntersectionObserver((entries, observer) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add("active");

                observer.unobserve(entry.target);
            }
        });
    }, observerOptions);

    const revealElements = document.querySelectorAll(".reveal");
    revealElements.forEach(el => {
        revealObserver.observe(el);
    });


    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            const target = this.getAttribute('href');
            if (!target || target === '#') return;

            const targetElement = document.querySelector(target);

            if (targetElement) {
                e.preventDefault();
                targetElement.scrollIntoView({
                    behavior: 'smooth'
                });
            }
        });
    });


    // ====== WINDOW CONTROL ACTIONS (CLOSE DOT & ESCAPE) ======
    document.querySelectorAll(".control-dot").forEach((dot) => {
        const isCloseAction = dot.classList.contains("close") && dot.closest(".spa-section");
        if (isCloseAction) {
            dot.setAttribute("role", "button");
            dot.setAttribute("tabindex", "0");
            dot.setAttribute("aria-label", "Fechar painel");
            dot.addEventListener("keydown", (event) => {
                if (event.key === "Enter" || event.key === " ") {
                    event.preventDefault();
                    dot.click();
                }
            });
        } else {
            dot.setAttribute("aria-hidden", "true");
        }
    });

    document.addEventListener("click", (e) => {
        if (e.target.classList.contains("close") && e.target.closest(".window-pane")) {
            const pane = e.target.closest(".window-pane");
            const parentSection = pane.closest(".spa-section");
            if (parentSection && ["login", "admin", "perguntas"].includes(parentSection.id)) {
                parentSection.style.display = "none";
                window.location.hash = "home";
                const homeSec = document.getElementById("home");
                if (homeSec) homeSec.scrollIntoView({ behavior: 'smooth' });
            }
        }
    });

    document.addEventListener("keydown", (e) => {
        if (e.key === "Escape") {
            const activeSections = document.querySelectorAll(".spa-section");
            activeSections.forEach(sec => {
                if (sec.style.display === "block" || sec.style.display === "") {
                    if (sec.id === "login" || sec.id === "admin" || sec.id === "perguntas") {
                        sec.style.display = "none";
                        window.location.hash = "home";
                        const homeSec = document.getElementById("home");
                        if (homeSec) homeSec.scrollIntoView({ behavior: 'smooth' });
                    }
                }
            });
        }
    });


    // ====== MENU BAR (MOBILE) ======
    const menuToggle = document.getElementById("menu-toggle");
    const navLinksContainer = document.getElementById("nav-links");

    if (menuToggle && navLinksContainer) {
        const mobileMenu = window.matchMedia("(max-width: 960px)");

        const setMenuState = (open) => {
            navLinksContainer.classList.toggle("active", open);
            menuToggle.setAttribute("aria-expanded", String(open));
            menuToggle.setAttribute("aria-label", open ? "Fechar menu" : "Abrir menu");
            menuToggle.textContent = open ? "×" : "☰";
            document.body.classList.toggle("nav-open", open && mobileMenu.matches);
        };

        menuToggle.addEventListener("click", () => {
            setMenuState(!navLinksContainer.classList.contains("active"));
        });

        // Delegação: também fecha ao clicar nos links que só aparecem depois do login.
        navLinksContainer.addEventListener("click", (event) => {
            if (event.target.closest("a") && mobileMenu.matches) setMenuState(false);
        });

        document.addEventListener("keydown", (event) => {
            if (event.key === "Escape" && navLinksContainer.classList.contains("active")) {
                setMenuState(false);
                menuToggle.focus();
            }
        });

        document.addEventListener("click", (event) => {
            if (mobileMenu.matches && navLinksContainer.classList.contains("active") &&
                !event.target.closest(".nav-content")) {
                setMenuState(false);
            }
        });

        mobileMenu.addEventListener("change", () => setMenuState(false));
    }

    const siteHeader = document.querySelector(".header");
    const updateHeader = () => siteHeader?.classList.toggle("scrolled", window.scrollY > 12);
    window.addEventListener("scroll", updateHeader, { passive: true });
    updateHeader();


    // ====== FIREBASE SOB DEMANDA ======
    // O app.js (login, Q&A, admin, cases e certificados) só é baixado depois que a página aparece,
    // ou na hora, se o visitante pedir o login ou abrir um link direto para essas áreas.
    let appPromise = null;
    function loadApp() {
        if (!appPromise) {
            appPromise = import("./app.js?v=14").catch((error) => {
                appPromise = null;
                console.error("Não foi possível carregar o módulo do site.", error);
                throw error;
            });
        }
        return appPromise;
    }

    const ctaLogin = document.getElementById("cta-login");
    // Espera a sessão ser conhecida: quem já está logado vai para o Q&A, não para o login.
    ctaLogin?.addEventListener("click", () => {
        loadApp()
            .then(() => window.portfolioApp?.ready)
            .then(() => window.portfolioApp?.showSection(ctaLogin.dataset.target || "login"));
    });

    // Cases e certificados vêm do Firebase: carrega antes quando o visitante vai até eles.
    const contentSections = ["projeto", "certificados"]
        .map((id) => document.getElementById(id))
        .filter(Boolean);
    if ("IntersectionObserver" in window && contentSections.length) {
        const contentObserver = new IntersectionObserver((entries) => {
            if (entries.some((entry) => entry.isIntersecting)) {
                contentObserver.disconnect();
                loadApp();
            }
        }, { rootMargin: "600px 0px" });
        contentSections.forEach((section) => contentObserver.observe(section));
    }

    if (["#login", "#perguntas", "#admin", "#projeto", "#certificados"].includes(window.location.hash)) {
        loadApp();
    } else {
        window.addEventListener("load", () => {
            if ("requestIdleCallback" in window) {
                window.requestIdleCallback(() => loadApp(), { timeout: 2000 });
            } else {
                window.setTimeout(loadApp, 1500);
            }
        });
    }


    console.log("%c>>> Inicializando ambiente Emilio Tahara", "color: #00ff7f; font-weight: bold; font-family: 'JetBrains Mono', monospace; font-size: 14px;");
    console.log("%c[OK] Infraestrutura pronta.", "color: #00ff7f; font-family: 'JetBrains Mono', monospace;");
    console.log("%c[OK] Segurança validada.", "color: #00ff7f; font-family: 'JetBrains Mono', monospace;");
    console.log("%c[OK] Python rodando nos bastidores.", "color: #00ff7f; font-family: 'JetBrains Mono', monospace;");
    console.log("%cQue bom ter você por aqui. Procure os lugares certos para a pessoa certa.", "color: #9ca3af; font-family: 'JetBrains Mono', monospace;");
});

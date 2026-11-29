
document.addEventListener("DOMContentLoaded", () => {

    // =========================================
    // 1. ICONOS LUCIDE
    // =========================================

    function refreshIcons() {
        if (window.lucide) {
            window.lucide.createIcons();
        }
    }

    refreshIcons();


    // =========================================
    // 2. PANTALLA DE INTRODUCCIÓN
    // =========================================

    const splash = document.getElementById("splash");

    if (splash) {
        window.setTimeout(() => {
            splash.classList.add("hide");
        }, 1800);
    }


    // =========================================
    // 3. NOTIFICACIONES
    // =========================================

    const toast = document.getElementById("toast");
    const toastMessage = document.getElementById("toastMessage");

    let toastTimeout = null;

    function showToast(message) {

        if (!toast || !toastMessage) {
            return;
        }

        toastMessage.textContent = message;
        toast.classList.add("show");

        window.clearTimeout(toastTimeout);

        toastTimeout = window.setTimeout(() => {
            toast.classList.remove("show");
        }, 3500);
    }


    // =========================================
    // 4. MENÚ FLOTANTE DE ACCESO
    // =========================================

    const accessButton = document.getElementById("accessButton");
    const accessMenu = document.getElementById("accessMenu");

    function closeAccessMenu() {

        accessMenu?.classList.remove("open");

        accessButton?.setAttribute(
            "aria-expanded",
            "false"
        );
    }

    accessButton?.addEventListener("click", (event) => {

        event.stopPropagation();

        if (!accessMenu) {
            return;
        }

        const isOpen = accessMenu.classList.toggle("open");

        accessButton.setAttribute(
            "aria-expanded",
            String(isOpen)
        );
    });


    document.addEventListener("click", (event) => {

        if (
            accessMenu &&
            accessButton &&
            !accessMenu.contains(event.target) &&
            !accessButton.contains(event.target)
        ) {
            closeAccessMenu();
        }

    });


    // =========================================
    // 5. MENÚ PARA DISPOSITIVOS MÓVILES
    // =========================================

    const mobileMenuButton = document.getElementById("mobileMenuButton");
    const mainNav = document.getElementById("mainNav");

    function closeMobileMenu() {

        mainNav?.classList.remove("open");

        mobileMenuButton?.setAttribute(
            "aria-expanded",
            "false"
        );
    }

    mobileMenuButton?.addEventListener("click", () => {

        if (!mainNav) {
            return;
        }

        const isOpen = mainNav.classList.toggle("open");

        mobileMenuButton.setAttribute(
            "aria-expanded",
            String(isOpen)
        );

        closeAccessMenu();
    });


    mainNav?.querySelectorAll("a").forEach((link) => {

        link.addEventListener("click", () => {
            closeMobileMenu();
        });

    });


    // Cerrar el menú móvil al volver a escritorio.

    window.addEventListener("resize", () => {

        if (window.innerWidth > 680) {
            closeMobileMenu();
        }

    });


    // =========================================
    // 6. BUSCADOR DINÁMICO
    // =========================================

    const searchButton = document.getElementById("searchButton");

    let searchOverlay = null;
    let previousFocus = null;


    function getSearchConfiguration() {

        const accountLabel = accessButton
            ?.querySelector("span")
            ?.textContent
            .trim()
            .toLowerCase();

        // Cliente autenticado.
        if (accountLabel === "mi cuenta") {

            return {
                type: "customer",
                title: "Buscar en OLIMPO",
                description: "Encuentra componentes, marcas y referencias.",
                action: "/catalogo/",
                placeholder: "Ej. NVIDIA RTX, Ryzen, memoria RAM..."
            };

        }


        // Empleado autenticado.
        if (accountLabel === "mi equipo") {

            const canManageProducts = Boolean(
                accessMenu?.querySelector(
                    'a[href*="/gestion/productos/"]'
                )
            );

            if (canManageProducts) {

                return {
                    type: "manager",
                    title: "Buscar productos",
                    description: "Busca productos registrados en la administración.",
                    action: "/gestion/productos/",
                    placeholder: "Nombre, marca o referencia..."
                };

            }

            return {
                type: "employee",
                title: "Buscador OLIMPO",
                description: "El catálogo de compra está disponible para cuentas de cliente."
            };

        }


        // Visitante sin sesión.
        return {
            type: "visitor",
            title: "Explora OLIMPO",
            description: "Inicia sesión como cliente para buscar componentes y consultar nuestro catálogo."
        };
    }


    function closeSearchDialog() {

        if (!searchOverlay) {
            return;
        }

        searchOverlay.remove();
        searchOverlay = null;

        document.body.style.overflow = "";

        previousFocus?.focus();

        previousFocus = null;
    }


    function createSearchDialog() {

        const configuration = getSearchConfiguration();

        previousFocus = document.activeElement;

        searchOverlay = document.createElement("div");

        searchOverlay.className = "search-overlay";

        searchOverlay.setAttribute(
            "role",
            "presentation"
        );


        const dialog = document.createElement("section");

        dialog.className = "search-dialog";

        dialog.setAttribute("role", "dialog");
        dialog.setAttribute("aria-modal", "true");
        dialog.setAttribute("aria-labelledby", "searchTitle");


        // Encabezado.

        const header = document.createElement("div");

        header.className = "search-dialog-header";


        const titleGroup = document.createElement("div");


        const eyebrow = document.createElement("span");

        eyebrow.className = "search-eyebrow";
        eyebrow.textContent = "OLIMPO HARDWARE STORE";


        const title = document.createElement("h2");

        title.id = "searchTitle";
        title.textContent = configuration.title;


        titleGroup.append(eyebrow, title);


        const closeButton = document.createElement("button");

        closeButton.type = "button";
        closeButton.className = "search-close";
        closeButton.setAttribute("aria-label", "Cerrar buscador");
        closeButton.textContent = "×";

        closeButton.addEventListener("click", closeSearchDialog);


        header.append(titleGroup, closeButton);


        const description = document.createElement("p");

        description.className = "search-description";
        description.textContent = configuration.description;


        dialog.append(header, description);


        // Formulario para clientes y administradores.

        if (
            configuration.type === "customer" ||
            configuration.type === "manager"
        ) {

            const form = document.createElement("form");

            form.method = "GET";
            form.action = configuration.action;
            form.className = "search-dialog-form";


            const input = document.createElement("input");

            input.type = "search";
            input.name = "q";
            input.placeholder = configuration.placeholder;
            input.autocomplete = "off";
            input.required = true;
            input.setAttribute(
                "aria-label",
                "Buscar productos"
            );


            const submitButton = document.createElement("button");

            submitButton.type = "submit";
            submitButton.className = "search-submit";
            submitButton.textContent = "BUSCAR";


            form.append(input, submitButton);

            dialog.append(form);

            window.setTimeout(() => input.focus(), 50);

        } else {

            const message = document.createElement("p");

            message.className = "search-access-message";

            if (configuration.type === "visitor") {

                const loginLink = document.createElement("a");

                loginLink.href =
                    accessMenu
                        ?.querySelector('a[href*="acceso/cliente"]')
                        ?.getAttribute("href")
                    || "/acceso/cliente/";

                loginLink.className = "search-login-link";
                loginLink.textContent = "INICIAR SESIÓN COMO CLIENTE";

                message.textContent =
                    "Para consultar componentes y precios necesitas acceder como cliente. ";

                message.appendChild(loginLink);

            } else {

                message.textContent =
                    "Tu cuenta de empleado no tiene acceso al buscador del catálogo de clientes.";

            }

            dialog.append(message);

            window.setTimeout(() => closeButton.focus(), 50);
        }


        // Cerrar modal haciendo clic en el fondo.

        searchOverlay.addEventListener("click", (event) => {

            if (event.target === searchOverlay) {
                closeSearchDialog();
            }

        });


        // Evitar que los clics interiores cierren el modal.

        dialog.addEventListener("click", (event) => {
            event.stopPropagation();
        });


        searchOverlay.appendChild(dialog);

        document.body.appendChild(searchOverlay);

        document.body.style.overflow = "hidden";

        refreshIcons();
    }


    searchButton?.addEventListener("click", () => {

        if (searchOverlay) {
            closeSearchDialog();
            return;
        }

        closeAccessMenu();
        closeMobileMenu();

        createSearchDialog();

    });


    // =========================================
    // 7. BOTONES CON MENSAJES PENDIENTES
    // =========================================

    document.querySelectorAll("[data-message]").forEach((element) => {

        element.addEventListener("click", (event) => {

            event.preventDefault();

            const message = element.dataset.message;

            showToast(message);

        });

    });


    // =========================================
    // 8. CERRAR MENÚS CON ESCAPE
    // =========================================

    document.addEventListener("keydown", (event) => {

        if (event.key === "Escape") {

            closeAccessMenu();

            closeMobileMenu();

            closeSearchDialog();

        }

    });

});

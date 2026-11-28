
document.addEventListener("DOMContentLoaded", () => {

    // ==================================
    // 1. ICONOS LUCIDE
    // ==================================

    if (window.lucide) {
        window.lucide.createIcons();
    }

    // ==================================
    // 2. PANTALLA DE INTRODUCCIÓN
    // ==================================

    const splash = document.getElementById("splash");

    window.setTimeout(() => {
        splash?.classList.add("hide");
    }, 1800);

    // ==================================
    // 3. MENÚ FLOTANTE DE ACCESO
    // ==================================

    const accessButton = document.getElementById("accessButton");
    const accessMenu = document.getElementById("accessMenu");

    function closeAccessMenu() {
        accessMenu?.classList.remove("open");
        accessButton?.setAttribute("aria-expanded", "false");
    }

    accessButton?.addEventListener("click", (event) => {
        event.stopPropagation();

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

    // ==================================
    // 4. MENÚ PARA DISPOSITIVOS MÓVILES
    // ==================================

    const mobileMenuButton = document.getElementById("mobileMenuButton");
    const mainNav = document.getElementById("mainNav");

    mobileMenuButton?.addEventListener("click", () => {

        const isOpen = mainNav.classList.toggle("open");

        mobileMenuButton.setAttribute(
            "aria-expanded",
            String(isOpen)
        );

    });

    mainNav?.querySelectorAll("a").forEach((link) => {

        link.addEventListener("click", () => {
            mainNav.classList.remove("open");
            mobileMenuButton?.setAttribute("aria-expanded", "false");
        });

    });

    // ==================================
    // 5. NOTIFICACIONES
    // ==================================

    const toast = document.getElementById("toast");
    const toastMessage = document.getElementById("toastMessage");

    let toastTimeout;

    function showToast(message) {

        if (!toast || !toastMessage) return;

        toastMessage.textContent = message;
        toast.classList.add("show");

        window.clearTimeout(toastTimeout);

        toastTimeout = window.setTimeout(() => {
            toast.classList.remove("show");
        }, 3500);

    }

    // ==================================
    // 6. BOTONES PENDIENTES DE CONEXIÓN
    // ==================================

    document.querySelectorAll("[data-message]").forEach((element) => {

        element.addEventListener("click", (event) => {

            event.preventDefault();

            showToast(element.dataset.message);

        });

    });

    // ==================================
    // 7. BUSCADOR
    // ==================================

    document.getElementById("searchButton")?.addEventListener("click", () => {

        showToast(
            "El buscador del catálogo estará disponible en el portal de clientes."
        );

    });

    // ==================================
    // 8. CERRAR MENÚS CON ESCAPE
    // ==================================

    document.addEventListener("keydown", (event) => {

        if (event.key === "Escape") {

            closeAccessMenu();

            mainNav?.classList.remove("open");

            mobileMenuButton?.setAttribute("aria-expanded", "false");

        }

    });

});

export function initTabs() {
    const panels = Array.from(document.querySelectorAll("[data-tab-panel]"));
    const buttons = Array.from(document.querySelectorAll("[data-tab-target]"));

    if (!panels.length || !buttons.length) return;

    const availableTabs = new Set(panels.map((panel) => panel.dataset.tabPanel));

    const activateTab = (tabName) => {
        const nextTab = availableTabs.has(tabName)
            ? tabName
            : panels.find((panel) => panel.classList.contains("is-active"))?.dataset.tabPanel
                || panels[0].dataset.tabPanel;

        buttons.forEach((button) => {
            const isActive = button.dataset.tabTarget === nextTab;
            button.classList.toggle("is-active", isActive);
            button.setAttribute("aria-selected", String(isActive));
        });

        panels.forEach((panel) => {
            panel.classList.toggle("is-active", panel.dataset.tabPanel === nextTab);
        });

        return nextTab;
    };

    buttons.forEach((button) => {
        button.addEventListener("click", () => {
            const activeTab = activateTab(button.dataset.tabTarget);
            if (activeTab) history.replaceState(null, "", `#${activeTab}`);
        });
    });

    document.querySelectorAll("a[href*='#']").forEach((link) => {
        link.addEventListener("click", (event) => {
            const url = new URL(link.href, window.location.href);
            if (url.pathname !== window.location.pathname || !url.hash) return;

            const tabName = decodeURIComponent(url.hash.slice(1));
            if (!availableTabs.has(tabName)) return;

            event.preventDefault();
            const activeTab = activateTab(tabName);
            if (activeTab) history.replaceState(null, "", `#${activeTab}`);
        });
    });

    window.addEventListener("hashchange", () => {
        activateTab(decodeURIComponent(window.location.hash.slice(1)));
    });

    activateTab(decodeURIComponent(window.location.hash.slice(1)));
}

function activateTab(tabName) {
    if (!tabName) return;

    document.querySelectorAll("[data-tab-target]").forEach((button) => {
        button.classList.toggle("is-active", button.dataset.tabTarget === tabName);
    });

    document.querySelectorAll("[data-tab-panel]").forEach((panel) => {
        panel.classList.toggle("is-active", panel.dataset.tabPanel === tabName);
    });
}

document.querySelectorAll("[data-tab-target]").forEach((button) => {
    button.addEventListener("click", () => {
        const tabName = button.dataset.tabTarget;
        activateTab(tabName);
        history.replaceState(null, "", `#${tabName}`);
    });
});

if (window.location.hash) {
    activateTab(window.location.hash.slice(1));
}

document.querySelectorAll(".flash-close").forEach((button) => {
    button.addEventListener("click", () => {
        button.closest(".flash")?.remove();
    });
});

document.querySelectorAll("[data-table-search]").forEach((input) => {
    input.addEventListener("input", () => {
        const table = document.getElementById(input.dataset.tableSearch);
        if (!table) return;
        const term = input.value.trim().toLowerCase();
        table.querySelectorAll("tbody tr").forEach((row) => {
            row.hidden = !row.innerText.toLowerCase().includes(term);
        });
    });
});

const productDialog = document.getElementById("product-dialog");

document.querySelectorAll("[data-dialog-open]").forEach((button) => {
    button.addEventListener("click", async () => {
        if (!productDialog) return;

        document.getElementById("dialog-brand").textContent = button.dataset.productBrand || "";
        document.getElementById("dialog-name").textContent = button.dataset.productName || "";
        document.getElementById("dialog-description").textContent = button.dataset.productDescription || "";
        document.getElementById("dialog-family").textContent = button.dataset.productFamily || "";
        document.getElementById("dialog-price").textContent = button.dataset.productPrice || "";
        document.getElementById("dialog-stock").textContent = button.dataset.productStock || "";
        document.getElementById("dialog-available").textContent = button.dataset.productAvailable || "";

        if (typeof productDialog.showModal === "function") {
            productDialog.showModal();
        }

        const productId = button.dataset.productId;
        if (productId) {
            try {
                await fetch(`/api/productos/${productId}/visita`, { method: "POST" });
            } catch (_error) {
                // La visita es analítica secundaria; el detalle debe abrir igual.
            }
        }
    });
});

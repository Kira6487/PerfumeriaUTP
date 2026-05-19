export function initProductDialog() {
    const productDialog = document.getElementById("product-dialog");
    if (!productDialog) return;

    document.querySelectorAll("[data-dialog-open]").forEach((button) => {
        button.addEventListener("click", () => {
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
        });
    });
}

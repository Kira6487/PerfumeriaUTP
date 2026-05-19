export function initTableSearch() {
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
}

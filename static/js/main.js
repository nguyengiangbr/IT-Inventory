document.addEventListener("DOMContentLoaded", () => {
    // Search functionality for all data tables
    const searchInput = document.getElementById("tableSearch");
    if (searchInput) {
        searchInput.addEventListener("keyup", function() {
            let filter = this.value.toLowerCase();
            let rows = document.querySelectorAll("#tableBody tr");
            rows.forEach(row => {
                let text = row.innerText.toLowerCase();
                if (text.includes(filter)) {
                    row.style.display = "";
                } else {
                    row.style.display = "none";
                }
            });
        });
    }

    // Theme toggle mapping
    const toggleBtn = document.getElementById("theme-toggle");
    const themeIcon = document.getElementById("theme-icon");
    const htmlEl = document.documentElement;

    if (toggleBtn) {
        // Init theme from localStorage
        const savedTheme = localStorage.getItem("theme") || "dark";
        htmlEl.setAttribute("data-bs-theme", savedTheme);
        themeIcon.className = savedTheme === "dark" ? "bi bi-sun" : "bi bi-moon";

        toggleBtn.addEventListener("click", () => {
            let current = htmlEl.getAttribute("data-bs-theme");
            let next = current === "dark" ? "light" : "dark";
            htmlEl.setAttribute("data-bs-theme", next);
            localStorage.setItem("theme", next);
            themeIcon.className = next === "dark" ? "bi bi-sun" : "bi bi-moon";
            
            // Re-render UI classes for dynamic components if needed
            document.querySelectorAll(".table").forEach(tbl => {
                if (next === "light") {
                    tbl.classList.remove("table-dark");
                } else {
                    tbl.classList.add("table-dark");
                }
            });
        });
    }
});

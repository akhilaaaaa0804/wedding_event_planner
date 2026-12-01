* =========================================================
   WEDDING PLANNING SYSTEM - SINGLE INTERACTIVE JAVASCRIPT
   ========================================================= */

document.addEventListener("DOMContentLoaded", function () {

    // -----------------------------------------------------
    // FEATURE 1: Add HTML Elements Dynamically (guest.html)
    // -----------------------------------------------------
    const addGuestBtn = document.getElementById("add-guest-btn");
    
    if (addGuestBtn) {
        addGuestBtn.addEventListener("click", function () {
            const nameInput = document.getElementById("new-guest-name");
            const statusInput = document.getElementById("new-guest-status");
            const tableInput = document.getElementById("new-guest-table");
            const dietInput = document.getElementById("new-guest-diet");
            const tableBody = document.querySelector("#guest-table tbody");

            if (!nameInput || nameInput.value.trim() === "") {
                alert("Please enter a guest name!");
                return;
            }

            // Create new table row dynamically
            const newRow = document.createElement("tr");
            const guestId = "G10" + (tableBody.children.length + 1);

            newRow.innerHTML = `
                <td>${guestId}</td>
                <td>${nameInput.value}</td>
                <td>${statusInput.value}</td>
                <td>${tableInput.value || "Unassigned"}</td>
                <td>${dietInput.value}</td>
            `;

            tableBody.appendChild(newRow);

            // Clear input fields
            nameInput.value = "";
            tableInput.value = "";
            alert("New guest added successfully!");
        });
    }

    // -----------------------------------------------------
    // FEATURE 2: Real-time Table Search/Filter (guest.html)
    // -----------------------------------------------------
    const searchInput = document.getElementById("guest-search");

    if (searchInput) {
        searchInput.addEventListener("keyup", function () {
            const filterValue = searchInput.value.toLowerCase();
            const tableRows = document.querySelectorAll("#guest-table tbody tr");

            tableRows.forEach(function (row) {
                const guestName = row.children[1].textContent.toLowerCase();
                if (guestName.includes(filterValue)) {
                    row.style.display = "";
                } else {
                    row.style.display = "none";
                }
            });
        });
    }

    // -----------------------------------------------------
    // FEATURE 3 & 4: Form Validation & Dynamic Cost Calculator (contact.html)
    // -----------------------------------------------------
    const bookingForm = document.getElementById("booking-form");
    const packageSelect = document.getElementById("package");
    const guestCountInput = document.getElementById("estimated-guests");
    const calcOutput = document.getElementById("calculated-cost");

    // Live Budget Calculation Function
    function calculateCost() {
        if (!packageSelect || !guestCountInput || !calcOutput) return;

        const guests = parseInt(guestCountInput.value) || 0;
        let basePackagePrice = 0;

        if (packageSelect.value === "full") basePackagePrice = 5000;
        else if (packageSelect.value === "partial") basePackagePrice = 3000;
        else if (packageSelect.value === "day-of") basePackagePrice = 1500;

        const totalCost = basePackagePrice + (guests * 25); // $25 per guest baseline
        calcOutput.textContent = "$" + totalCost.toLocaleString();
    }

    if (packageSelect && guestCountInput) {
        packageSelect.addEventListener("change", calculateCost);
        guestCountInput.addEventListener("input", calculateCost);
    }

    // Form Validation on Submit
    if (bookingForm) {
        bookingForm.addEventListener("submit", function (event) {
            event.preventDefault(); // Stop default page refresh

            const dateInput = document.getElementById("wedding-date").value;
            const selectedDate = new Date(dateInput);
            const today = new Date();

            today.setHours(0, 0, 0, 0); // Reset hours for accurate date comparison

            if (selectedDate < today) {
                alert("Validation Error: Planned wedding date cannot be in the past!");
                return;
            }

            // Display Confirmation Alert
            alert("Success! Your consultation request has been submitted. Estimated Budget: " + calcOutput.textContent);
            bookingForm.reset();
            calcOutput.textContent = "$0";
        });
    }
});
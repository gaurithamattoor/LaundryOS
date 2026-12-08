
/* ========================================
   LAUNDRY MANAGEMENT SYSTEM
   Main JavaScript
======================================== */

document.addEventListener("DOMContentLoaded", function () {

    // ========================================
    // CLOSE FLASH MESSAGES
    // ========================================

    const closeButtons = document.querySelectorAll(".flash-close");

    closeButtons.forEach(function (button) {

        button.addEventListener("click", function () {

            const message = button.closest(".flash-message");

            if (message) {
                message.remove();
            }

        });

    });


    // ========================================
    // AUTOMATICALLY HIDE FLASH MESSAGES
    // ========================================

    const flashMessages = document.querySelectorAll(".flash-message");

    flashMessages.forEach(function (message) {

        window.setTimeout(function () {

            if (message.isConnected) {

                message.style.transition = "opacity 0.4s ease";
                message.style.opacity = "0";

                window.setTimeout(function () {

                    if (message.isConnected) {
                        message.remove();
                    }

                }, 400);

            }

        }, 5000);

    });


    // ========================================
    // CONFIRM BEFORE CANCELLING AN ORDER
    // ========================================

    const cancelForms = document.querySelectorAll(
        'form[data-confirm="cancel"]'
    );

    cancelForms.forEach(function (form) {

        form.addEventListener("submit", function (event) {

            const confirmed = window.confirm(
                "Are you sure you want to cancel this order?"
            );

            if (!confirmed) {
                event.preventDefault();
            }

        });

    });


    // ========================================
    // CONFIRM BEFORE HANDING OVER AN ORDER
    // ========================================

    const handoverForms = document.querySelectorAll(
        'form[data-confirm="handover"]'
    );

    handoverForms.forEach(function (form) {

        form.addEventListener("submit", function (event) {

            const confirmed = window.confirm(
                "Confirm that this order has been handed over to the customer?"
            );

            if (!confirmed) {
                event.preventDefault();
            }

        });

    });


    // ========================================
    // SHOW SELECTED FILE NAME
    // ========================================

    const fileInputs = document.querySelectorAll('input[type="file"]');

    fileInputs.forEach(function (input) {

        input.addEventListener("change", function () {

            const file = input.files && input.files[0];

            if (file) {
                input.setAttribute("title", file.name);
            }

        });

    });


    // ========================================
    // HIGHLIGHT ACTIVE SIDEBAR LINK
    // ========================================

    const currentPath = window.location.pathname;

    const navigationLinks = document.querySelectorAll(".nav-link");

    navigationLinks.forEach(function (link) {

        const href = link.getAttribute("href");

        if (!href || href === "#") {
            return;
        }

        try {

            const linkUrl = new URL(href, window.location.origin);

            const linkPath = linkUrl.pathname;

            if (
                linkPath === currentPath ||
                (
                    linkPath !== "/" &&
                    currentPath.startsWith(linkPath + "/")
                )
            ) {

                link.classList.add("active");

            }

        } catch (error) {

            // Ignore invalid navigation URLs.

        }

    });


    // ========================================
    // PREVENT ACCIDENTAL DOUBLE SUBMISSION
    // ========================================

    const protectedForms = document.querySelectorAll(
        "form[data-prevent-double-submit]"
    );

    protectedForms.forEach(function (form) {

        form.addEventListener("submit", function () {

            if (form.dataset.submitted === "true") {
                return;
            }

            form.dataset.submitted = "true";

            const submitButtons = form.querySelectorAll(
                'button[type="submit"], input[type="submit"]'
            );

            submitButtons.forEach(function (button) {

                button.disabled = true;

            });

        });

    });


    // ========================================
    // CUSTOMER PHONE NUMBER LOOKUP
    // ========================================

    const customerPhoneInput = document.querySelector("#customer_phone");

    const customerDetails = document.querySelector("#customer-details");

    const customerSearchMessage = document.querySelector(
        "#customer-search-message"
    );

    const customerName = document.querySelector("#customer-name");

    const customerPhoneDisplay = document.querySelector(
        "#customer-phone-display"
    );

    const customerAddress = document.querySelector("#customer-address");

    let latestCustomerSearch = 0;

    if (
        customerPhoneInput &&
        customerDetails &&
        customerSearchMessage
    ) {

        customerPhoneInput.addEventListener("input", async function () {

            const phone = customerPhoneInput.value.trim();

            const searchNumber = ++latestCustomerSearch;

            customerDetails.hidden = true;

            if (!phone) {

                customerSearchMessage.textContent =
                    "Enter the customer's registered phone number.";

                return;

            }

            customerSearchMessage.textContent = "Searching...";

            try {

                const response = await fetch(
                    "/customer-lookup?phone=" +
                    encodeURIComponent(phone)
                );

                if (!response.ok) {
                    throw new Error("Customer lookup failed.");
                }

                const data = await response.json();

                // Ignore outdated search responses.
                if (searchNumber !== latestCustomerSearch) {
                    return;
                }

                if (data.found) {

                    if (customerName) {
                        customerName.textContent = data.name;
                    }

                    if (customerPhoneDisplay) {
                        customerPhoneDisplay.textContent = data.phone;
                    }

                    if (customerAddress) {
                        customerAddress.textContent =
                            data.address || "Address not available";
                    }

                    customerDetails.hidden = false;

                    customerSearchMessage.textContent =
                        "Customer found successfully.";

                } else {

                    customerDetails.hidden = true;

                    customerSearchMessage.textContent =
                        "Customer not found. Please register first.";

                }

            } catch (error) {

                if (searchNumber !== latestCustomerSearch) {
                    return;
                }

                customerDetails.hidden = true;

                customerSearchMessage.textContent =
                    "Unable to search. Please try again.";

            }

        });

    }


    // ========================================
    // ORDER PRICING AND TOTAL PREVIEW
    // ========================================
    
    /*
       Pricing calculations are handled directly
       inside new_order.html.

       This supports:

       1. Individual garment selection.
       2. Separate pricing for every garment.
       3. Multiple garment dropdowns.
       4. Per-kg laundry calculations.
       5. Express service charges.

       Do not add another pricing calculation here,
       as it may cause incorrect order totals.
    */


    // ========================================
    // PRINT BUTTONS
    // ========================================

    const printButtons = document.querySelectorAll("[data-print]");

    printButtons.forEach(function (button) {

        button.addEventListener("click", function () {

            window.print();

        });

    });

});

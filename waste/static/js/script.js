
// Get saved requests from the browser
function getRequests() {

    let requests = localStorage.getItem("requests");

    if (requests == null) {
        return [];
    }

    return JSON.parse(requests);
}


// Save requests in the browser
function saveRequests(requests) {

    localStorage.setItem("requests", JSON.stringify(requests));

}


// USER REQUEST FORM

let requestForm = document.getElementById("requestForm");

if (requestForm != null) {

    // Set today's date as the minimum pickup date
    let dateInput = document.getElementById("pickupDate");

    let today = new Date().toISOString().split("T")[0];

    dateInput.min = today;


    // Handle form submission
    requestForm.addEventListener("submit", function(event) {

        event.preventDefault();

        // Read values from input fields
        let name = document.getElementById("name").value.trim();

        let email = document.getElementById("email").value.trim();

        let address = document.getElementById("address").value.trim();

        let wasteType = document.getElementById("wasteType").value;

        let quantity = Number(document.getElementById("quantity").value);

        let pickupDate = document.getElementById("pickupDate").value;

        let description = document.getElementById("description").value.trim();


        // Validate the form
        if (name == "" || email == "" || address == "" ||
            wasteType == "" || pickupDate == "") {

            alert("Please fill in all required fields.");

            return;
        }

        if (quantity <= 0 || !Number.isFinite(quantity)) {

            alert("Please enter a valid waste quantity.");

            return;
        }

        if (pickupDate < today) {

            alert("Please select today or a future pickup date.");

            return;
        }


        // Create a new request
        let newRequest = {

            id: "CC" + Date.now(),

            name: name,

            email: email,

            address: address,

            wasteType: wasteType,

            quantity: quantity,

            pickupDate: pickupDate,

            description: description,

            status: "Pending"

        };


        // Get existing requests
        let requests = getRequests();

        // Add the new request
        requests.push(newRequest);

        // Save all requests
        saveRequests(requests);


        // Show success message
        alert("Your waste pickup request has been submitted successfully!");

        document.getElementById("message").textContent =
            "Your request has been received. Current status: Pending";


        // Clear the form
        requestForm.reset();

    });

}



// ADMIN DASHBOARD

let requestTable = document.getElementById("requestTable");

if (requestTable != null) {


    // Display all requests
    function displayRequests() {

        let requests = getRequests();

        let searchValue = document.getElementById("search").value.toLowerCase();

        requestTable.innerHTML = "";

        let count = 0;


        // Display matching requests
        requests.forEach(function(request) {

            if (request.name.toLowerCase().includes(searchValue) ||
                request.wasteType.toLowerCase().includes(searchValue)) {

                let row = document.createElement("tr");

                // Add request ID
                let idCell = document.createElement("td");
                idCell.textContent = request.id;
                row.appendChild(idCell);

                // Add user name
                let nameCell = document.createElement("td");
                nameCell.textContent = request.name;
                row.appendChild(nameCell);

                // Add waste type
                let wasteCell = document.createElement("td");
                wasteCell.textContent = request.wasteType;
                row.appendChild(wasteCell);

                // Add quantity
                let quantityCell = document.createElement("td");
                quantityCell.textContent = request.quantity + " kg";
                row.appendChild(quantityCell);

                // Add pickup date
                let dateCell = document.createElement("td");
                dateCell.textContent = request.pickupDate;
                row.appendChild(dateCell);

                // Add status dropdown
                let statusCell = document.createElement("td");

                let statusSelect = document.createElement("select");

                let statuses = ["Pending", "Scheduled", "Completed"];

                statuses.forEach(function(status) {

                    let option = document.createElement("option");

                    option.value = status;
                    option.textContent = status;

                    if (request.status == status) {
                        option.selected = true;
                    }

                    statusSelect.appendChild(option);

                });

                // Store request ID in dropdown
                statusSelect.dataset.id = request.id;

                statusCell.appendChild(statusSelect);

                row.appendChild(statusCell);

                // Add row to table
                requestTable.appendChild(row);

                count++;

            }

        });


        // Show message if no requests are found
        if (count == 0) {

            document.getElementById("noRequests").textContent =
                "No pickup requests found.";

        } else {

            document.getElementById("noRequests").textContent = "";

        }

    }


    // Update request status
    requestTable.addEventListener("change", function(event) {

        if (event.target.tagName == "SELECT") {

            let requestId = event.target.dataset.id;

            let newStatus = event.target.value;

            let requests = getRequests();

            requests.forEach(function(request) {

                if (request.id == requestId) {

                    request.status = newStatus;

                }

            });

            saveRequests(requests);

            alert("Request status updated successfully!");

            displayRequests();

            displayStatistics();

        }

    });


    // SEARCH FUNCTIONALITY
    document.getElementById("search").addEventListener("input", function() {

        displayRequests();

    });


    // CALCULATE WASTE STATISTICS
    function displayStatistics() {

        let requests = getRequests();

        let wasteTotals = {};

        let totalWaste = 0;

        // Calculate completed waste
        requests.forEach(function(request) {

            if (request.status == "Completed") {

                if (wasteTotals[request.wasteType] == undefined) {

                    wasteTotals[request.wasteType] = 0;

                }

                wasteTotals[request.wasteType] += Number(request.quantity);

                totalWaste += Number(request.quantity);

            }

        });


        // Display statistics
        let statisticsTable = document.getElementById("statisticsTable");

        statisticsTable.innerHTML = "";


        for (let type in wasteTotals) {

            let row = document.createElement("tr");

            let typeCell = document.createElement("td");
            typeCell.textContent = type;

            let quantityCell = document.createElement("td");
            quantityCell.textContent = wasteTotals[type] + " kg";

            row.appendChild(typeCell);
            row.appendChild(quantityCell);

            statisticsTable.appendChild(row);

        }


        // Show total waste collected
        document.getElementById("totalWaste").textContent =
            "Total Waste Collected: " + totalWaste + " kg";

    }


    // Load requests when admin page opens
    displayRequests();

    displayStatistics();

}

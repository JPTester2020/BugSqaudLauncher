async function pullActiveUsers() {
    const countEl = document.getElementById("active-users-count");

    // pull from Ubuntu Server API IP address and port 

    try {
        const res = await fetch("http://127.0.0.1:9000/api/get_active_users");
        if (!res.ok) throw new Error("Failed to fetch active users");
        const data = await res.json();

        // Update the count in the UI with the fetched data
        if (countEl) {
            countEl.textContent = data.active_users || "0";
        }
    } catch (err) {
        console.error("Error fetching active users:", err);
    }
}

pullActiveUsers();

// loop

setInterval(() => {
    pullActiveUsers();
}, 10000); // every 10 seconds
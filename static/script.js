document.addEventListener("DOMContentLoaded", () => {
    const citySelect = document.getElementById("city-select");
    const predictBtn = document.getElementById("predict-btn");
    const loading = document.getElementById("loading");
    const result = document.getElementById("result");
    const hotspots = document.getElementById("hotspots");

    citySelect.addEventListener("change", () => {
        predictBtn.disabled = !citySelect.value;
    });

    predictBtn.addEventListener("click", handlePredict);
    loadHotspots();

    async function handlePredict() {
        const city = citySelect.value;
        if (!city) return;

        showLoading(true);
        hideResult();
        hideHotspots();

        try {
            const [dayData, weekData] = await Promise.all([
                fetchData("/predict", { city }),
                fetchData("/weekly", { city }),
            ]);

            if (dayData.error) {
                showError(dayData.error);
                return;
            }

            renderResult(dayData);
            renderWeekly(weekData);
            showResult();
        } catch (err) {
            showError("Failed to fetch prediction. Check your connection.");
        } finally {
            showLoading(false);
            loadHotspots();
        }
    }

    async function fetchData(url, body) {
        const res = await fetch(url, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(body),
        });
        if (!res.ok) throw new Error("Request failed");
        return res.json();
    }

    function renderResult(data) {
        document.getElementById("city-name").textContent = `${data.city}, ${data.state}`;
        document.getElementById("result-date").textContent = data.date;

        document.getElementById("predicted-temp").innerHTML = `${data.predicted_temp}&deg;C`;
        document.getElementById("avg-temp").innerHTML = `${data.avg_temp}&deg;C`;
        document.getElementById("departure").innerHTML = `${data.departure > 0 ? "+" : ""}${data.departure}&deg;C`;
        document.getElementById("humidity").textContent = `${data.humidity}%`;

        const hwBanner = document.getElementById("heatwave-banner");
        const normalBanner = document.getElementById("normal-banner");

        if (data.heatwave) {
            hwBanner.classList.remove("hidden");
            normalBanner.classList.add("hidden");
            const sev = data.severity.charAt(0).toUpperCase() + data.severity.slice(1);
            document.getElementById("severity-text").textContent =
                `${sev} heat wave conditions predicted in ${data.city}`;
        } else {
            hwBanner.classList.add("hidden");
            normalBanner.classList.remove("hidden");
        }

        document.getElementById("confidence-value").textContent = `${data.confidence}%`;
        document.getElementById("confidence-fill").style.width = `${data.confidence}%`;

        document.getElementById("recommendation-text").textContent = data.recommendation;
    }

    function renderWeekly(weekData) {
        const grid = document.getElementById("weekly-grid");
        grid.innerHTML = "";
        const days = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];

        weekData.forEach((d, i) => {
            const date = new Date(d.date);
            const dayLabel = i === 0 ? "Today" : days[date.getDay()];
            const card = document.createElement("div");
            card.className = "weekly-card";

            let descClass = "safe";
            let descText = "Normal";
            if (d.heatwave) {
                if (d.severity === "severe") {
                    descClass = "danger";
                    descText = "Severe";
                } else if (d.severity === "moderate") {
                    descClass = "warning";
                    descText = "High";
                } else {
                    descClass = "warning";
                    descText = "Warm";
                }
            }

            card.innerHTML = `
                <div class="day">${dayLabel}</div>
                <div class="w-temp">${d.predicted_temp}&deg;</div>
                <span class="w-desc ${descClass}">${descText}</span>
            `;
            grid.appendChild(card);
        });
    }

    async function loadHotspots() {
        try {
            const res = await fetch("/hotspots");
            const data = await res.json();
            const container = document.getElementById("hotspot-list");

            if (data.length === 0) {
                hotspots.classList.add("hidden");
                return;
            }

            container.innerHTML = data
                .slice(0, 5)
                .map(
                    (h) => `
                        <div class="hotspot-item">
                            <span class="hotspot-city">${h.city}, ${h.state}</span>
                            <span class="hotspot-temp">${h.predicted_temp}&deg;C &middot; ${h.severity}</span>
                        </div>
                    `
                )
                .join("");

            hotspots.classList.remove("hidden");
        } catch {
            hotspots.classList.add("hidden");
        }
    }

    function showLoading(v) {
        loading.classList.toggle("hidden", !v);
    }

    function showResult() {
        result.classList.remove("hidden");
        result.scrollIntoView({ behavior: "smooth", block: "start" });
    }

    function hideResult() {
        result.classList.add("hidden");
    }

    function hideHotspots() {
        hotspots.classList.add("hidden");
    }

    function showError(msg) {
        alert(msg);
    }
});

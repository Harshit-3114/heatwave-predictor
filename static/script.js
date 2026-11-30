document.documentElement.classList.add("js");

document.addEventListener("DOMContentLoaded", () => {
    const citySelect = document.getElementById("city-select");
    const predictBtn = document.getElementById("predict-btn");
    const loading = document.getElementById("loading");
    const result = document.getElementById("result");
    const hotspots = document.getElementById("hotspots");
    const errorBox = document.getElementById("error-box");
    const errorText = document.getElementById("error-text");
    const WEEKDAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
    let busy = false;

    const revealObserver = new IntersectionObserver(
        (entries) => entries.forEach((e) => {
            if (e.isIntersecting) {
                e.target.classList.add("in");
                revealObserver.unobserve(e.target);
            }
        }),
        { threshold: 0.12, rootMargin: "0px 0px -8% 0px" }
    );
    document.querySelectorAll("[data-reveal]").forEach((el) => revealObserver.observe(el));

    // Live IST clock readout for the nav strip (real clock, Asia/Kolkata).
    const istClock = document.getElementById("ist-clock");
    const istFormat = new Intl.DateTimeFormat("en-GB", {
        hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: false,
        timeZone: "Asia/Kolkata",
    });
    const tickClock = () => { if (istClock) istClock.textContent = `IST ${istFormat.format(new Date())}`; };
    tickClock();
    setInterval(tickClock, 1000);

    citySelect.addEventListener("change", () => {
        predictBtn.disabled = busy || !citySelect.value;
    });

    predictBtn.addEventListener("click", handlePredict);
    loadHotspots();

    async function handlePredict() {
        const city = citySelect.value;
        if (!city || busy) return;
        busy = true;
        predictBtn.disabled = true;

        showLoading(true);
        hideError();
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
            if (dayData.date !== weekData[0].date) {
                // The deterministic model guarantees this; guard against stale payloads.
                console.error("Single-day and 7-day responses disagree on the date");
            }

            renderResult(dayData);
            renderWeekly(weekData);
            showResult();
        } catch (err) {
            showError("Could not reach the prediction service. Please try again.");
        } finally {
            showLoading(false);
            busy = false;
            predictBtn.disabled = !citySelect.value;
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
        document.getElementById("result-date").textContent = `${data.date} \u00B7 IST`;

        document.getElementById("predicted-temp").innerHTML = `${data.predicted_temp}&deg;C`;
        document.getElementById("avg-temp").innerHTML = `${data.avg_temp}&deg;C`;
        document.getElementById("departure").textContent = `${data.departure > 0 ? "+" : ""}${data.departure}\u00B0C`;
        document.getElementById("humidity").textContent = `${data.humidity}%`;

        // Temperature axis gauge: predicted position against this city's normal band.
        const gaugeLow = Math.round(data.avg_temp - 14);
        const gaugeHigh = Math.round(data.avg_temp + 6);
        const gaugePct = Math.max(2, Math.min(98,
            ((data.predicted_temp - gaugeLow) / (gaugeHigh - gaugeLow)) * 100));
        document.getElementById("gauge-fill").style.width = `${gaugePct}%`;
        document.getElementById("gauge-mark").style.left = `${gaugePct}%`;
        document.getElementById("gauge-low").textContent = `${gaugeLow}\u00B0`;
        document.getElementById("gauge-mid").textContent = `${Math.round(data.avg_temp)}\u00B0 normal`;
        document.getElementById("gauge-high").textContent = `${gaugeHigh}\u00B0`;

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
        document.getElementById("confidence-fill").style.transform = `scaleX(${data.confidence / 100})`;

        document.getElementById("recommendation-text").textContent = data.recommendation;

        // The "Today" card must agree with the headline prediction.
        const todayCard = document.getElementById("weekly-grid").firstElementChild;
        todayCard && (todayCard.title = `Headline prediction for today: ${data.predicted_temp}\u00B0C`);
    }

    function renderWeekly(weekData) {
        const grid = document.getElementById("weekly-grid");
        grid.replaceChildren();

        weekData.forEach((d, i) => {
            const date = new Date(`${d.date}T00:00:00`); // local-midnight safe
            const dayLabel = i === 0 ? "Today" : WEEKDAYS[date.getDay()];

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

            const card = document.createElement("div");
            card.className = "weekly-card";
            if (d.heatwave) {
                card.classList.add(`sev-${d.severity}`);
            }

            const day = document.createElement("div");
            day.className = "day";
            day.textContent = dayLabel;

            const temp = document.createElement("div");
            temp.className = "w-temp";
            temp.textContent = `${d.predicted_temp}\u00B0`;

            const desc = document.createElement("span");
            desc.className = `w-desc ${descClass}`;
            desc.textContent = descText;

            card.append(day, temp, desc);
            grid.appendChild(card);
        });
    }

    async function loadHotspots() {
        try {
            const res = await fetch("/hotspots");
            const data = await res.json();
            const container = document.getElementById("hotspot-list");

            if (data.length === 0) {
                container.replaceChildren();
                hotspots.classList.add("hidden");
                return;
            }

            container.replaceChildren(
                ...data.slice(0, 5).map((h) => {
                    const item = document.createElement("div");
                    item.className = "hotspot-item";

                    const city = document.createElement("span");
                    city.className = "hs-city";
                    city.textContent = h.city;

                    const state = document.createElement("span");
                    state.className = "hs-state";
                    state.textContent = h.state;

                    const temp = document.createElement("span");
                    temp.className = "hs-temp";
                    temp.textContent = `${h.predicted_temp}\u00B0C`;

                    const sevTitle = h.severity.charAt(0).toUpperCase() + h.severity.slice(1);
                    const sev = document.createElement("span");
                    sev.className = `hs-sev sev-${h.severity}`;
                    sev.textContent = sevTitle;

                    item.append(city, state, temp, sev);
                    return item;
                })
            );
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
        if (!errorBox) return;
        if (errorText) errorText.textContent = msg;
        else errorBox.textContent = msg;
        errorBox.classList.remove("hidden");
    }

    function hideError() {
        if (!errorBox) return;
        errorBox.classList.add("hidden");
    }
});

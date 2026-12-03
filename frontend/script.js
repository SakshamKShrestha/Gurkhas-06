
const API_BASE = "";

const zoneSelect = document.getElementById("zone-select");
const inspectButton = document.getElementById("inspect-button");
const formMessage = document.getElementById("form-message");

let pollingTimer = null;

// Check API health
async function checkAPI() {
    const connection = document.getElementById("connection-status");
    const droneSummary = document.getElementById("drone-summary");
    const droneDetail = document.getElementById("drone-detail");

    try {
        const response = await fetch(`${API_BASE}/api/health`);

        if (!response.ok) {
            throw new Error("API unavailable");
        }

        const data = await response.json();

        connection.textContent = "Connected";
        connection.style.color = "#70d99b";

        droneSummary.textContent = "Online";
        droneDetail.textContent = `AI: ${data.ai_status}`;

    } catch (error) {
        connection.textContent = "Disconnected";
        connection.style.color = "#ff9b8e";

        droneSummary.textContent = "Offline";
        droneDetail.textContent = "Could not connect to Drone API";
    }
}

// Start a virtual drone inspection
    async function startInspection() {
    const zone = zoneSelect.value;
    const flightStatus = document.getElementById("drone-flight-status");
    const flightProgress = document.getElementById("drone-flight-progress");
// Clear previous inspection results
    const previousImage = document.getElementById("captured-plant-image");
    previousImage.removeAttribute("src");
    previousImage.style.display = "none";

    document.getElementById("detections").innerHTML = "";
    document.getElementById("recommendations").innerHTML = "";
    document.getElementById("inspection-id").textContent = "Waiting...";
    document.getElementById("ai-status").textContent = "Waiting for analysis";
    document.getElementById("inspection-status").textContent = "Preparing";
    inspectButton.disabled = true;
    inspectButton.textContent = "Drone Preparing...";
    formMessage.textContent = "Dispatching virtual drone to " + zone + "...";
    flightStatus.textContent = "Drone ready for takeoff.";
    flightProgress.textContent = "Flight progress: 0%";

    clearInterval(pollingTimer);

    try {
        const response = await fetch(
            `${API_BASE}/api/zones/${zone}/inspect`,
            { method: "POST" }
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Inspection request failed.");
        }

        document.getElementById("inspection-id").textContent =
            data.inspection_id;

        document.getElementById("result-zone").textContent =
            data.zone_id;

        document.getElementById("inspection-status").textContent =
            data.status;

        document.getElementById("ai-status").textContent =
            data.ai_status || "Waiting for analysis";

        const capturedImage = document.getElementById("captured-plant-image");
        if (data.image_path) {
            capturedImage.src = data.image_path;
            capturedImage.style.display = "block";
        }

        formMessage.textContent =
            "Virtual drone inspection started successfully.";

        await getInspection(data.inspection_id);

        pollingTimer = setInterval(
            () => getInspection(data.inspection_id),
            1000
        );

    } catch (error) {
        formMessage.textContent = error.message;
        flightStatus.textContent = "Drone inspection could not start.";
        document.getElementById("inspection-status").textContent =
            "Request failed";
    } finally {
        inspectButton.disabled = false;
        inspectButton.textContent = "Start Drone Inspection";
    }
}

// Retrieve inspection and virtual flight progress
async function getInspection(inspectionId) {
    try {
        const response = await fetch(
            `${API_BASE}/api/inspections/${inspectionId}`
        );

        if (!response.ok) {
            throw new Error("Could not retrieve inspection.");
        }

        const data = await response.json();

        document.getElementById("inspection-status").textContent =
            data.status;

        document.getElementById("ai-status").textContent =
            data.ai_status || "Waiting for analysis";

        const capturedImage = document.getElementById("captured-plant-image");
        if (data.image_path) {
            capturedImage.src = data.image_path;
            capturedImage.style.display = "block";
        }

        const stages = {
            DRONE_READY: "Drone ready at base",
            TAKING_OFF: "Drone taking off",
            TRAVELING_TO_ZONE: "Drone traveling to selected zone",
            CAPTURING_IMAGE: "Drone capturing plant image",
            RETURNING_TO_BASE: "Drone returning to base",
            ANALYZING_IMAGE: "Drone returned. AI analyzing captured image",
            COMPLETED: "Inspection completed successfully",
            FAILED: "Drone inspection failed"
        };

        document.getElementById("drone-flight-status").textContent =
            stages[data.flight_status] || "Preparing virtual drone...";

        document.getElementById("drone-flight-progress").textContent =
            `Flight progress: ${data.flight_progress || 0}%`;

        const detectionsElement =
            document.getElementById("detections");

        detectionsElement.innerHTML = "";

        if (data.detections && data.detections.length > 0) {
            data.detections.forEach((detection) => {
                const item = document.createElement("p");
                item.textContent =
                    `${detection.label || detection.class} ? ${(detection.confidence * 100).toFixed(1)}% confidence`;
                detectionsElement.appendChild(item);
            });
        } else {
            detectionsElement.textContent =
                data.status === "AI_UNAVAILABLE"
                    ? "No predictions available because the AI model is not configured."
                    : "No detections returned yet.";
        }

        const recommendationsElement =
            document.getElementById("recommendations");

        recommendationsElement.innerHTML = "";

        if (data.recommendations && data.recommendations.length > 0) {
            data.recommendations.forEach((recommendation) => {
                const item = document.createElement("li");
                item.textContent = recommendation;
                recommendationsElement.appendChild(item);
            });
        }

        if (["COMPLETED", "FAILED"].includes(data.status)) {
            clearInterval(pollingTimer);
        }

    } catch (error) {
        formMessage.textContent = error.message;
        clearInterval(pollingTimer);
    }
}

// Event listeners
inspectButton.addEventListener("click", startInspection);

// Initialize dashboard
checkAPI();

// GREEN GUARDIAN BACKEND INTEGRATION
const SENSOR_API_BASE = "";

async function loadSensorDashboard() {
    const sensorSection = document.getElementById("sensors");
    const alertSection = document.getElementById("alerts");

    if (!sensorSection || !alertSection) return;

    let sensorDisplay = document.getElementById("backend-sensor-data");
    let alertDisplay = document.getElementById("backend-alert-data");

    if (!sensorDisplay) {
        sensorDisplay = document.createElement("div");
        sensorDisplay.id = "backend-sensor-data";
        sensorSection.appendChild(sensorDisplay);
    }

    if (!alertDisplay) {
        alertDisplay = document.createElement("div");
        alertDisplay.id = "backend-alert-data";
        alertSection.appendChild(alertDisplay);
    }

    try {
        const [zonesResponse, alertsResponse] = await Promise.all([
            fetch(`${SENSOR_API_BASE}/api/zones`),
            fetch(`${SENSOR_API_BASE}/api/alerts`)
        ]);

        if (!zonesResponse.ok || !alertsResponse.ok) {
            throw new Error("Backend request failed");
        }

        const zones = await zonesResponse.json();
        const alerts = await alertsResponse.json();

        document.getElementById("sensor-summary").textContent =
            `${zones.filter(z => z.sensor_id).length} zones reporting`;

        document.getElementById("alert-summary").textContent =
            `${alerts.filter(a => a.status === "OPEN").length} open alerts`;

        sensorDisplay.innerHTML = "<h3>Live Zone Monitoring</h3>";

        zones.forEach(zone => {
            const card = document.createElement("div");
            card.style.cssText =
                "padding:12px;margin:10px 0;border:1px solid #888;border-radius:8px";

            const heading = document.createElement("h3");
            heading.textContent =
                `${zone.zone_id}`;

            card.appendChild(heading);

              const status = document.createElement("span");
              status.textContent = zone.severity;
              status.style.cssText = `
                  display:inline-block;
                  padding:5px 12px;
                  border-radius:20px;
                  font-weight:700;
                  font-size:12px;
                  color:white;
                  background:${
                      zone.severity === "GREEN" ? "#16a34a" :
                      zone.severity === "YELLOW" ? "#eab308" :
                      zone.severity === "RED" ? "#dc2626" : "#64748b"
                  };
              `;
              card.appendChild(status);

            if (zone.sensor_id) {
                const details = document.createElement("p");
                details.textContent =
                    `Temperature: ${zone.temperature}° | Humidity: ${zone.humidity}% | Soil: ${zone.soil_moisture}% | Leaf wetness: ${zone.leaf_wetness}% | CO2: ${zone.co2} | Issues: ${zone.issue_count}`;
                card.appendChild(details);
            } else {
                const message = document.createElement("p");
                message.textContent = "Waiting for sensor readings";
                card.appendChild(message);
            }

            sensorDisplay.appendChild(card);
        });

        alertDisplay.innerHTML = "<h3>Backend Alerts</h3>";

        if (alerts.length === 0) {
            alertDisplay.textContent = "No alerts reported.";
        } else {
            alerts.forEach(alert => {
                const item = document.createElement("p");
                item.style.cssText =
                    "padding:10px;margin:8px 0;border-bottom:1px solid #888";
                item.textContent =
                    `${alert.zone_id} | ${alert.parameter} | ${alert.condition} | ${alert.value} | ${alert.status}`;
                alertDisplay.appendChild(item);
            });
        }

    } catch (error) {
        sensorDisplay.textContent =
            "Could not load sensor data. Check backend connection and CORS.";
        alertDisplay.textContent =
            "Could not load alerts from backend.";
    }
}

loadSensorDashboard();
setInterval(loadSensorDashboard, 5000);




#include <iostream>
#include <iomanip>
#include <random>
#include <chrono>
#include <ctime>
#include <sstream>
#include <thread>
#include <string>
#include <vector>
#include <regex>

#include "http_client.h"

using namespace std;

struct Zone {
    string sensorId;
    string zoneId;
    double temperature;
    double humidity;
    double soilMoisture;
    double leafWetness;
    double co2;
};

double randomVariation(double range) {
    static random_device rd;
    static mt19937 gen(rd());
    uniform_real_distribution<double> dist(-range, range);
    return dist(gen);
}

string getTimestamp() {
    auto now = chrono::system_clock::now();
    time_t currentTime = chrono::system_clock::to_time_t(now);

    tm utcTime{};
    gmtime_s(&utcTime, &currentTime);

    ostringstream timestamp;
    timestamp << put_time(&utcTime, "%Y-%m-%dT%H:%M:%SZ");

    return timestamp.str();
}

void applyCorrection(
    const string& response,
    const string& parameter,
    double& value,
    const string& zoneId
) {
    regex pattern(
        "\"" + parameter +
        "\"\\s*:\\s*(-?[0-9]+(?:\\.[0-9]+)?)"
    );

    smatch match;

    if (regex_search(response, match, pattern)) {
        double target = stod(match[1].str());

        if (value != target) {
            cout << "[CORRECTION] "
                 << zoneId << " | "
                 << parameter << ": "
                 << value << " -> "
                 << target << endl;

            value = target;
        }
    }
}

void applyZoneControls(Zone& zone) {
    string response = getZoneControls(zone.zoneId);

    if (response.empty()) {
        return;
    }

    applyCorrection(response, "temperature",
                    zone.temperature, zone.zoneId);

    applyCorrection(response, "humidity",
                    zone.humidity, zone.zoneId);

    applyCorrection(response, "soil_moisture",
                    zone.soilMoisture, zone.zoneId);

    applyCorrection(response, "leaf_wetness",
                    zone.leafWetness, zone.zoneId);

    applyCorrection(response, "co2",
                    zone.co2, zone.zoneId);
}

string generateJSON(const Zone& zone) {
    ostringstream json;

    json << fixed << setprecision(2);

    json << "{";
    json << "\"sensor_id\":\"" << zone.sensorId << "\",";
    json << "\"zone_id\":\"" << zone.zoneId << "\",";
    json << "\"timestamp\":\"" << getTimestamp() << "\",";
    json << "\"temperature\":"
         << zone.temperature + randomVariation(0.5) << ",";
    json << "\"humidity\":"
         << zone.humidity + randomVariation(1.0) << ",";
    json << "\"soil_moisture\":"
         << zone.soilMoisture + randomVariation(1.0) << ",";
    json << "\"leaf_wetness\":"
         << zone.leafWetness + randomVariation(0.5) << ",";
    json << "\"co2\":"
         << zone.co2 + randomVariation(10.0);
    json << "}";

    return json.str();
}

int main() {
    if (curl_global_init(CURL_GLOBAL_DEFAULT) != CURLE_OK) {
        cerr << "Failed to initialize libcurl\n";
        return 1;
    }

    vector<Zone> zones = {
        {"ESP32_001", "ZONE_A", 25, 60, 50, 15, 800},
        {"ESP32_002", "ZONE_B", 35, 60, 50, 15, 800},
        {"ESP32_003", "ZONE_C", 35, 90, 20, 15, 800}
    };

    cout << "Green Guardian Sensor Simulator Started\n";
    cout << "Monitoring 3 greenhouse zones\n\n";

    while (true) {
        for (Zone& zone : zones) {

            // Retrieve and apply corrective commands
            applyZoneControls(zone);

            // Generate updated sensor readings
            string json = generateJSON(zone);

            cout << json << endl;

            // Send readings to the backend
            sendSensorData(json);
        }

        cout << "----------------------------------------\n";

        this_thread::sleep_for(chrono::seconds(5));
    }

    return 0;
}
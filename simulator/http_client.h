
#pragma once

#include <curl/curl.h>
#include <iostream>
#include <string>
#include <cstdlib>

inline std::string getSimulatorKey() {
    const char* key = std::getenv("SIMULATOR_API_KEY");

    return key ? std::string(key) : "";
}

inline size_t discardResponse(
    char* data, size_t size, size_t count, void* userdata
) {
    return size * count;
}

inline size_t captureResponse(
    char* data, size_t size, size_t count, void* userdata
) {
    size_t total = size * count;

    std::string* response =
        static_cast<std::string*>(userdata);

    response->append(data, total);

    return total;
}

inline bool sendSensorData(const std::string& json) {
    std::string key = getSimulatorKey();

    if (key.empty()) {
        std::cerr << "[HTTP] Simulator authentication missing\n";
        return false;
    }

    CURL* curl = curl_easy_init();

    if (!curl) {
        std::cerr << "HTTP initialization failed\n";
        return false;
    }

    std::string authHeader = "X-Simulator-Key: " + key;

    curl_slist* headers = nullptr;

    headers = curl_slist_append(
        headers, "Content-Type: application/json"
    );

    headers = curl_slist_append(
        headers, authHeader.c_str()
    );

    curl_easy_setopt(curl, CURLOPT_URL,
                     "http://127.0.0.1:8000/api/sensors");

    curl_easy_setopt(curl, CURLOPT_POST, 1L);
    curl_easy_setopt(curl, CURLOPT_HTTPHEADER, headers);
    curl_easy_setopt(curl, CURLOPT_POSTFIELDS, json.c_str());
    curl_easy_setopt(curl, CURLOPT_TIMEOUT, 3L);
    curl_easy_setopt(curl, CURLOPT_WRITEFUNCTION, discardResponse);

    CURLcode result = curl_easy_perform(curl);

    long statusCode = 0;
    curl_easy_getinfo(curl, CURLINFO_RESPONSE_CODE, &statusCode);

    bool success = result == CURLE_OK &&
                   statusCode >= 200 && statusCode < 300;

    if (success) {
        std::cout << "[HTTP] Data sent successfully\n";
    } else {
        std::cerr << "[HTTP] Failed: "
                  << curl_easy_strerror(result)
                  << " | Status: " << statusCode << "\n";
    }

    curl_slist_free_all(headers);
    curl_easy_cleanup(curl);

    return success;
}

inline std::string getZoneControls(
    const std::string& zoneId
) {
    std::string key = getSimulatorKey();

    if (key.empty()) {
        return "";
    }

    CURL* curl = curl_easy_init();

    if (!curl) {
        return "";
    }

    std::string response;

    std::string url =
        "http://127.0.0.1:8000/api/zones/"
        + zoneId + "/control";

    std::string authHeader = "X-Simulator-Key: " + key;

    curl_slist* headers = nullptr;

    headers = curl_slist_append(
        headers, authHeader.c_str()
    );

    curl_easy_setopt(curl, CURLOPT_URL, url.c_str());
    curl_easy_setopt(curl, CURLOPT_HTTPGET, 1L);
    curl_easy_setopt(curl, CURLOPT_HTTPHEADER, headers);
    curl_easy_setopt(curl, CURLOPT_TIMEOUT, 3L);
    curl_easy_setopt(curl, CURLOPT_WRITEFUNCTION, captureResponse);
    curl_easy_setopt(curl, CURLOPT_WRITEDATA, &response);

    CURLcode result = curl_easy_perform(curl);

    long statusCode = 0;
    curl_easy_getinfo(curl, CURLINFO_RESPONSE_CODE, &statusCode);

    curl_slist_free_all(headers);
    curl_easy_cleanup(curl);

    if (result != CURLE_OK || statusCode != 200) {
        return "";
    }

    return response;
}

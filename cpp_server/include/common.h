#pragma once

#include <iostream>
#include <string>
#include <vector>
#include <memory>
#include <thread>
#include <mutex>
#include <condition_variable>
#include <queue>
#include <map>
#include <chrono>
#include <fstream>
#include <sstream>
#include <algorithm>
#include <functional>
#include <iomanip>
#include <ctime>

// Windows-specific headers
#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <winsock2.h>
#include <ws2tcpip.h>
#pragma comment(lib, "ws2_32.lib")
#endif

// OpenCV
#include <opencv2/opencv.hpp>
#include <opencv2/imgproc.hpp>
#include <opencv2/imgcodecs.hpp>

// Network
#include <asio.hpp>
#include <asio/ip/tcp.hpp>

// Database
#include <mysql/mysql.h>

// JSON
#include <nlohmann/json.hpp>

// 3D Processing (temporarily disabled - using Python Open3D instead)
// #include <open3d/Open3D.h>

// Logging
#include <spdlog/spdlog.h>
#include <spdlog/sinks/stdout_color_sinks.h>
#include <spdlog/sinks/basic_file_sink.h>

namespace ai3d {

// Common types
using ImageData = std::vector<uint8_t>;
using SessionID = std::string;
using Timestamp = std::chrono::system_clock::time_point;

// Message types
enum class MessageType : uint8_t {
    IMAGE_DATA = 0x01,
    REQUEST_3D = 0x02,
    RESPONSE_3D = 0x03,
    STATUS_UPDATE = 0x04,
    MSG_ERROR = 0x05,
    HEARTBEAT = 0x06,
    GET_CAMERA_FRAME = 0x07,
    START_CAPTURE = 0x08
};

// Response codes
constexpr const char* RESPONSE_OK = "OK";
constexpr const char* RESPONSE_ERROR = "ERROR";
constexpr const char* RESPONSE_PROCESSING = "PROCESSING";

// Configuration structure
struct ServerConfig {
    std::string host = "localhost";
    uint16_t port = 8888;
    std::string db_host = "localhost";
    uint16_t db_port = 3306;
    std::string db_name = "ai3d_vision";
    std::string db_user = "root";
    std::string db_password = "";
    std::string image_storage_path = "./images";
    std::string model_storage_path = "./models";
    int max_clients = 10;
    int image_quality = 95;
    bool enable_3d_reconstruction = true;
    bool enable_logging = true;
};

// Image metadata structure
struct ImageMetadata {
    SessionID session_id;
    std::string timestamp;
    cv::Size image_size;
    std::string format;
    std::map<std::string, std::string> processing_info;
    std::string file_path;
};

// 3D reconstruction parameters
struct ReconstructionParams {
    SessionID session_id;
    std::vector<std::string> image_paths;
    std::string output_format = "PLY";
    float quality_threshold = 0.5f;
    int max_iterations = 1000;
    bool enable_texture_mapping = true;
};

// 3D reconstruction result
struct ReconstructionResult {
    SessionID session_id;
    std::string status;
    std::string model_path;
    std::string error_message;
    nlohmann::json metrics;
    Timestamp completion_time;
};

// Utility functions
inline std::string timestamp_to_string(const Timestamp& ts) {
    auto time_t = std::chrono::system_clock::to_time_t(ts);
    std::tm tm_buf = {};

#ifdef _WIN32
    localtime_s(&tm_buf, &time_t);
#else
    localtime_r(&time_t, &tm_buf);
#endif

    std::stringstream ss;
    ss << std::put_time(&tm_buf, "%Y-%m-%d %H:%M:%S");
    return ss.str();
}

inline Timestamp string_to_timestamp(const std::string& str) {
    std::tm tm = {};
    std::istringstream ss(str);
    ss >> std::get_time(&tm, "%Y-%m-%d %H:%M:%S");
    return std::chrono::system_clock::from_time_t(std::mktime(&tm));
}

inline std::string generate_session_id() {
    auto now = std::chrono::system_clock::now();
    auto duration = now.time_since_epoch();
    auto millis = std::chrono::duration_cast<std::chrono::milliseconds>(duration).count();
    return "session_" + std::to_string(millis);
}

// Logging setup
inline void setup_logging(const std::string& log_file = "server.log") {
    try {
        auto console_sink = std::make_shared<spdlog::sinks::stdout_color_sink_mt>();
        auto file_sink = std::make_shared<spdlog::sinks::basic_file_sink_mt>(log_file, true);
        
        std::vector<spdlog::sink_ptr> sinks {console_sink, file_sink};
        auto logger = std::make_shared<spdlog::logger>("ai3d", sinks.begin(), sinks.end());
        
        logger->set_level(spdlog::level::info);
        logger->set_pattern("[%Y-%m-%d %H:%M:%S.%e] [%^%l%$] [%t] %v");
        
        spdlog::register_logger(logger);
        spdlog::set_default_logger(logger);
        
    } catch (const spdlog::spdlog_ex& ex) {
        std::cerr << "Log initialization failed: " << ex.what() << std::endl;
    }
}

} // namespace ai3d
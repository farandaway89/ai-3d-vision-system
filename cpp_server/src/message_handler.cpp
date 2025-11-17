#include "message_handler.h"
#include "tcp_server.h"
#include <spdlog/spdlog.h>
#include <opencv2/opencv.hpp>
#include <sstream>
#include <iomanip>

namespace ai3d {

// Base64 encoding table
static const std::string base64_chars =
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    "abcdefghijklmnopqrstuvwxyz"
    "0123456789+/";

// Simple base64 encode function
std::string base64_encode(const std::vector<uint8_t>& data) {
    std::string result;
    int i = 0;
    int j = 0;
    unsigned char char_array_3[3];
    unsigned char char_array_4[4];
    size_t len = data.size();
    size_t idx = 0;

    while (len--) {
        char_array_3[i++] = data[idx++];
        if (i == 3) {
            char_array_4[0] = (char_array_3[0] & 0xfc) >> 2;
            char_array_4[1] = ((char_array_3[0] & 0x03) << 4) + ((char_array_3[1] & 0xf0) >> 4);
            char_array_4[2] = ((char_array_3[1] & 0x0f) << 2) + ((char_array_3[2] & 0xc0) >> 6);
            char_array_4[3] = char_array_3[2] & 0x3f;

            for (i = 0; i < 4; i++)
                result += base64_chars[char_array_4[i]];
            i = 0;
        }
    }

    if (i) {
        for (j = i; j < 3; j++)
            char_array_3[j] = '\0';

        char_array_4[0] = (char_array_3[0] & 0xfc) >> 2;
        char_array_4[1] = ((char_array_3[0] & 0x03) << 4) + ((char_array_3[1] & 0xf0) >> 4);
        char_array_4[2] = ((char_array_3[1] & 0x0f) << 2) + ((char_array_3[2] & 0xc0) >> 6);

        for (j = 0; j < i + 1; j++)
            result += base64_chars[char_array_4[j]];

        while ((i++ < 3))
            result += '=';
    }

    return result;
}

// Proper base64 decode function
std::string base64_decode(const std::string& encoded_string) {
    // Build decoding table
    static const std::string base64_chars =
        "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        "abcdefghijklmnopqrstuvwxyz"
        "0123456789+/";

    auto is_base64 = [](unsigned char c) {
        return (isalnum(c) || (c == '+') || (c == '/'));
    };

    std::string decoded;
    std::vector<int> T(256, -1);
    for (int i = 0; i < 64; i++) T[base64_chars[i]] = i;

    int val = 0;
    int valb = -8;

    for (unsigned char c : encoded_string) {
        if (T[c] == -1) break;
        val = (val << 6) + T[c];
        valb += 6;
        if (valb >= 0) {
            decoded.push_back(char((val >> valb) & 0xFF));
            valb -= 8;
        }
    }

    return decoded;
}

std::string MessageHandler::handle_image_data(const std::vector<uint8_t>& data,
                                             ImageProcessor& image_processor,
                                             DatabaseManager& database_manager) {
    try {
        spdlog::info("Handling image data message");

        ImageData image_data;
        ImageMetadata metadata;

        // Deserialize the data
        if (!deserialize_image_data(data, image_data, metadata)) {
            return create_error_response("Failed to deserialize image data");
        }

        // Check if this is a preview-only session (no disk save)
        if (metadata.session_id == "preview") {
            spdlog::debug("Preview session detected - skipping disk save");

            // Create simple success response for preview
            nlohmann::json feedback_data;
            feedback_data["message"] = "Preview frame received";
            feedback_data["difference_pct"] = 0.0;
            feedback_data["can_reconstruct_3d"] = false;
            feedback_data["guidance"] = "Preview mode";

            return create_success_response(feedback_data.dump());
        }

        // Save image to disk with feedback (for actual capture sessions)
        double difference_pct = 0.0;
        bool can_reconstruct_3d = false;
        std::string guidance;

        if (!image_processor.save_image_with_feedback(image_data, metadata, difference_pct, can_reconstruct_3d, guidance)) {
            return create_error_response("Failed to save image");
        }

        // Save metadata to database
        if (!database_manager.save_image_metadata(metadata)) {
            spdlog::warn("Failed to save image metadata to database");
        }

        // Create response with feedback
        nlohmann::json feedback_data;
        feedback_data["message"] = "Image data received and processed";
        feedback_data["difference_pct"] = difference_pct;
        feedback_data["can_reconstruct_3d"] = can_reconstruct_3d;
        feedback_data["guidance"] = guidance;

        spdlog::info("Image data processed successfully for session: {} | Diff: {:.2f}% | 3D: {}",
                    metadata.session_id, difference_pct, can_reconstruct_3d);
        return create_success_response(feedback_data.dump());

    } catch (const std::exception& e) {
        spdlog::error("Error handling image data: {}", e.what());
        return create_error_response(e.what());
    }
}

std::string MessageHandler::handle_3d_request(const std::vector<uint8_t>& data,
                                             ImageProcessor& image_processor,
                                             DatabaseManager& database_manager) {
    try {
        spdlog::info("Handling 3D reconstruction request");
        
        ReconstructionParams params;
        
        // Deserialize the request
        if (!deserialize_3d_request(data, params)) {
            return create_error_response("Failed to deserialize 3D request");
        }
        
        // Get image paths for the session
        std::vector<ImageMetadata> image_metadata_list;
        if (!database_manager.get_image_metadata(params.session_id, image_metadata_list)) {
            return create_error_response("Failed to retrieve image metadata");
        }
        
        if (image_metadata_list.empty()) {
            return create_error_response("No images found for session");
        }
        
        // Extract image paths
        params.image_paths.clear();
        for (const auto& metadata : image_metadata_list) {
            params.image_paths.push_back(metadata.file_path);
        }
        
        // Perform 3D reconstruction
        ReconstructionResult result;
        if (!image_processor.reconstruct_3d_model(params, result)) {
            return create_error_response("3D reconstruction failed: " + result.error_message);
        }
        
        // Save reconstruction result to database
        if (!database_manager.save_reconstruction_result(result)) {
            spdlog::warn("Failed to save reconstruction result to database");
        }
        
        // Create response with model path and verification info
        nlohmann::json response_data;

        // Use absolute path if available, otherwise use relative path
        if (result.metrics.find("absolute_path") != result.metrics.end()) {
            response_data["model_path"] = result.metrics["absolute_path"];
        } else {
            response_data["model_path"] = result.model_path;
        }

        response_data["status"] = result.status;
        response_data["metrics"] = result.metrics;

        // Add file verification info to response
        if (result.metrics.find("file_exists") != result.metrics.end()) {
            response_data["file_exists"] = result.metrics["file_exists"];
            response_data["file_size"] = result.metrics["file_size"];
        }

        // Log the actual file path for debugging
        spdlog::info("3D reconstruction completed for session: {}", params.session_id);
        spdlog::info("Model file path: {}", result.model_path);
        if (result.metrics.find("file_size") != result.metrics.end()) {
            spdlog::info("Model file size: {} bytes", static_cast<int64_t>(result.metrics["file_size"]));
        }
        
        return create_success_response(response_data.dump());
        
    } catch (const std::exception& e) {
        spdlog::error("Error handling 3D request: {}", e.what());
        return create_error_response(e.what());
    }
}

std::string MessageHandler::handle_status_request(const std::vector<uint8_t>& data,
                                                DatabaseManager& database_manager) {
    try {
        spdlog::info("Handling status request");
        
        // Parse session ID from data
        std::string session_id(data.begin(), data.end());
        
        nlohmann::json stats;
        if (!database_manager.get_session_statistics(session_id, stats)) {
            return create_error_response("Failed to retrieve session statistics");
        }
        
        spdlog::info("Status retrieved for session: {}", session_id);
        return create_success_response(stats.dump());
        
    } catch (const std::exception& e) {
        spdlog::error("Error handling status request: {}", e.what());
        return create_error_response(e.what());
    }
}

bool MessageHandler::deserialize_image_data(const std::vector<uint8_t>& data,
                                          ImageData& image_data,
                                          ImageMetadata& metadata) {
    try {
        // Parse JSON data
        std::string json_str(data.begin(), data.end());
        nlohmann::json json_data = nlohmann::json::parse(json_str);
        
        // Extract image data (base64 encoded)
        std::string encoded_image = json_data["image_data"];
        
        // Decode base64 image data
        std::string decoded_image = base64_decode(encoded_image);
        image_data.assign(decoded_image.begin(), decoded_image.end());
        
        // Extract metadata
        metadata.session_id = json_data["metadata"]["session_id"];
        metadata.timestamp = json_data["metadata"]["timestamp"];
        metadata.image_size.width = json_data["metadata"]["image_shape"][2];
        metadata.image_size.height = json_data["metadata"]["image_shape"][1];
        metadata.format = json_data["metadata"]["format"];
        
        // Extract processing info
        if (json_data["metadata"].find("processing_info") != json_data["metadata"].end()) {
            metadata.processing_info = json_data["metadata"]["processing_info"];
        }
        
        // Generate file path
        metadata.file_path = "./captured_images/" + metadata.session_id + "_" +
                           std::to_string(std::chrono::duration_cast<std::chrono::milliseconds>(
                               std::chrono::system_clock::now().time_since_epoch()).count()) + ".jpg";
        
        return true;
        
    } catch (const std::exception& e) {
        spdlog::error("Failed to deserialize image data: {}", e.what());
        return false;
    }
}

bool MessageHandler::deserialize_3d_request(const std::vector<uint8_t>& data,
                                           ReconstructionParams& params) {
    try {
        // Parse JSON data
        std::string json_str(data.begin(), data.end());
        nlohmann::json json_data = nlohmann::json::parse(json_str);
        
        // Extract parameters
        params.session_id = json_data["session_id"];
        params.output_format = json_data.value("output_format", "PLY");
        params.quality_threshold = json_data.value("quality_threshold", 0.5f);
        params.max_iterations = json_data.value("max_iterations", 1000);
        params.enable_texture_mapping = json_data.value("enable_texture_mapping", true);
        
        return true;
        
    } catch (const std::exception& e) {
        spdlog::error("Failed to deserialize 3D request: {}", e.what());
        return false;
    }
}

std::string MessageHandler::create_success_response(const std::string& message) {
    nlohmann::json response;
    response["status"] = "SUCCESS";
    response["timestamp"] = timestamp_to_string(std::chrono::system_clock::now());
    
    if (!message.empty()) {
        response["message"] = message;
    }
    
    return response.dump();
}

std::string MessageHandler::create_error_response(const std::string& error_message) {
    nlohmann::json response;
    response["status"] = "ERROR";
    response["timestamp"] = timestamp_to_string(std::chrono::system_clock::now());
    response["error"] = error_message;

    return response.dump();
}

std::string MessageHandler::handle_camera_frame_request(const std::vector<uint8_t>& data,
                                                        TCPServer& tcp_server) {
    try {
        spdlog::info("Handling camera frame request");

        // Get latest camera frame from server cache (already base64 encoded)
        std::string image_data_base64;
        std::string timestamp;
        int width = 0;
        int height = 0;

        if (!tcp_server.get_latest_camera_frame(image_data_base64, timestamp, width, height)) {
            return create_error_response("No camera frame available");
        }

        // Create response with image data (no need to encode again, it's already base64)
        nlohmann::json response;
        response["status"] = "SUCCESS";
        response["timestamp"] = timestamp;
        response["image_data"] = image_data_base64;
        response["width"] = width;
        response["height"] = height;
        response["fps"] = "10";

        spdlog::info("Camera frame sent: {}x{}, {} base64 chars", width, height, image_data_base64.size());
        return response.dump();

    } catch (const std::exception& e) {
        spdlog::error("Error handling camera frame request: {}", e.what());
        return create_error_response(e.what());
    }
}

std::string MessageHandler::handle_start_capture(const std::vector<uint8_t>& data,
                                                  TCPServer& tcp_server) {
    try {
        spdlog::info("Handling start_capture request");

        // Parse JSON to get session_id
        std::string json_str(data.begin(), data.end());
        nlohmann::json request = nlohmann::json::parse(json_str);

        std::string session_id = request.value("session_id", "");
        std::string camera_source = request.value("camera_source", "basler");

        spdlog::info("Start capture for session: {}, camera: {}", session_id, camera_source);

        // Note: Real camera frames are streamed independently via Python script
        // which sends IMAGE_DATA messages. Server caches those frames.
        // Client will retrieve frames via GET_CAMERA_FRAME requests.

        // Return success response WITHOUT image data
        // Client's preview timer will fetch real camera frames via get_camera_frame
        nlohmann::json response;
        response["status"] = "SUCCESS";
        response["message"] = "Capture initialized. Camera frames will be available via get_camera_frame.";
        response["session_id"] = session_id;

        return response.dump();

    } catch (const std::exception& e) {
        spdlog::error("Error handling start_capture request: {}", e.what());
        return create_error_response(e.what());
    }
}

} // namespace ai3d
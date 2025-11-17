#include "message_handler.h"
#include <spdlog/spdlog.h>
#include <opencv2/opencv.hpp>
#include <sstream>
#include <iomanip>

namespace ai3d {

// Simple base64 decode function
std::string base64_decode(const std::string& encoded_string) {
    // This is a simplified implementation
    // In production, use a proper base64 library
    return encoded_string; // For now, just return the input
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
        
        // Save image to disk
        if (!image_processor.save_image(image_data, metadata)) {
            return create_error_response("Failed to save image");
        }
        
        // Save metadata to database
        if (!database_manager.save_image_metadata(metadata)) {
            spdlog::warn("Failed to save image metadata to database");
        }
        
        spdlog::info("Image data processed successfully for session: {}", metadata.session_id);
        return create_success_response("Image data received and processed");
        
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
        
        // Create response with model path
        nlohmann::json response_data;
        response_data["model_path"] = result.model_path;
        response_data["status"] = result.status;
        response_data["metrics"] = result.metrics;
        
        spdlog::info("3D reconstruction completed for session: {}", params.session_id);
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
        if (json_data["metadata"].contains("processing_info")) {
            metadata.processing_info = json_data["metadata"]["processing_info"];
        }
        
        // Generate file path
        metadata.file_path = "./images/" + metadata.session_id + "_" + 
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

} // namespace ai3d
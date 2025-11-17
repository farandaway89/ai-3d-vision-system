#pragma once

#include "common.h"
#include "image_processor.h"
#include "database_manager.h"

namespace ai3d {

class TCPServer;  // Forward declaration

class MessageHandler {
public:
    MessageHandler() = default;
    ~MessageHandler() = default;

    // Message handling methods
    std::string handle_image_data(const std::vector<uint8_t>& data, 
                                 ImageProcessor& image_processor,
                                 DatabaseManager& database_manager);
    
    std::string handle_3d_request(const std::vector<uint8_t>& data,
                                  ImageProcessor& image_processor,
                                  DatabaseManager& database_manager);
    
    std::string handle_status_request(const std::vector<uint8_t>& data,
                                     DatabaseManager& database_manager);

    std::string handle_camera_frame_request(const std::vector<uint8_t>& data,
                                            TCPServer& tcp_server);

    std::string handle_start_capture(const std::vector<uint8_t>& data,
                                     TCPServer& tcp_server);

private:
    // Helper methods
    bool deserialize_image_data(const std::vector<uint8_t>& data,
                               ImageData& image_data,
                               ImageMetadata& metadata);
    
    bool deserialize_3d_request(const std::vector<uint8_t>& data,
                               ReconstructionParams& params);
    
    std::string create_success_response(const std::string& message = "");
    std::string create_error_response(const std::string& error_message);
};

} // namespace ai3d
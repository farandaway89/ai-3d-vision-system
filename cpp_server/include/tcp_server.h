#pragma once

#include "common.h"
#include <asio.hpp>
#include <memory>
#include <unordered_map>

namespace ai3d {

class MessageHandler;
class ImageProcessor;
class DatabaseManager;

class TCPServer {
public:
    explicit TCPServer(const ServerConfig& config);
    ~TCPServer();

    // Server lifecycle
    bool start();
    void stop();
    bool is_running() const { return running_; }

    // Client management
    void handle_client(std::shared_ptr<asio::ip::tcp::socket> socket);
    void remove_client(const std::string& client_id);

    // Message handling
    void process_message(std::shared_ptr<asio::ip::tcp::socket> socket,
                       const std::vector<uint8_t>& data);

    // Camera frame management
    void update_camera_frame(const std::string& image_data_base64,
                            const std::string& timestamp,
                            int width, int height);
    bool get_latest_camera_frame(std::string& image_data_base64,
                                 std::string& timestamp,
                                 int& width, int& height);

private:
    ServerConfig config_;
    asio::io_context io_context_;
    asio::ip::tcp::acceptor acceptor_;
    std::thread server_thread_;
    std::atomic<bool> running_;
    
    // Client management
    std::unordered_map<std::string, std::shared_ptr<asio::ip::tcp::socket>> clients_;
    std::mutex clients_mutex_;

    // Latest camera frame cache (for streaming to client)
    struct CameraFrame {
        std::string image_data_base64;  // Store base64 string directly
        std::string timestamp;
        int width = 0;
        int height = 0;
    };
    CameraFrame latest_camera_frame_;
    std::mutex frame_cache_mutex_;
    
    // Components
    std::unique_ptr<MessageHandler> message_handler_;
    std::unique_ptr<ImageProcessor> image_processor_;
    std::unique_ptr<DatabaseManager> database_manager_;
    
    // Internal methods
    void start_accept();
    void handle_connection(std::shared_ptr<asio::ip::tcp::socket> socket,
                          const asio::error_code& error);
    void read_message(std::shared_ptr<asio::ip::tcp::socket> socket);
    void send_response(std::shared_ptr<asio::ip::tcp::socket> socket,
                      const std::string& response);
    
    // Message parsing
    std::pair<MessageType, std::vector<uint8_t>> parse_message(
        const std::vector<uint8_t>& data);
    std::string create_response(const std::string& status,
                               const std::string& data = "");
};

} // namespace ai3d
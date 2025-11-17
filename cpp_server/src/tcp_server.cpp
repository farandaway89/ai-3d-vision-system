#include "tcp_server.h"
#include "message_handler.h"
#include "image_processor.h"
#include "database_manager.h"
#include <spdlog/spdlog.h>
#include <thread>
#include <chrono>

namespace ai3d {

TCPServer::TCPServer(const ServerConfig& config)
    : config_(config)
    , io_context_()
    , acceptor_(io_context_)
    , running_(false)
    , message_handler_(std::make_unique<MessageHandler>())
    , image_processor_(std::make_unique<ImageProcessor>(config))
    , database_manager_(std::make_unique<DatabaseManager>(config))
{
    spdlog::info("TCP Server initialized with config: {}:{}", config_.host, config_.port);
}

TCPServer::~TCPServer() {
    stop();
}

bool TCPServer::start() {
    try {
        // Initialize database
        if (!database_manager_->connect()) {
            spdlog::error("Failed to connect to database");
            return false;
        }
        
        // Initialize image processor
        if (!image_processor_->initialize()) {
            spdlog::error("Failed to initialize image processor");
            return false;
        }
        
        // Bind acceptor to endpoint
        asio::ip::tcp::endpoint endpoint(asio::ip::address::from_string(config_.host), config_.port);
        acceptor_.open(endpoint.protocol());
        acceptor_.set_option(asio::ip::tcp::acceptor::reuse_address(true));
        acceptor_.bind(endpoint);
        acceptor_.listen(config_.max_clients);
        
        running_ = true;

        // Start accepting connections
        start_accept();

        // Start server thread to run io_context
        server_thread_ = std::thread([this]() {
            io_context_.run();
        });

        spdlog::info("TCP Server started successfully on {}:{}", config_.host, config_.port);
        return true;
        
    } catch (const std::exception& e) {
        spdlog::error("Failed to start TCP Server: {}", e.what());
        return false;
    }
}

void TCPServer::stop() {
    if (!running_) return;
    
    running_ = false;
    
    try {
        // Close acceptor
        acceptor_.close();
        
        // Close all client connections
        {
            std::lock_guard<std::mutex> lock(clients_mutex_);
            for (auto& [client_id, socket] : clients_) {
                if (socket && socket->is_open()) {
                    socket->close();
                }
            }
            clients_.clear();
        }
        
        // Stop IO context
        io_context_.stop();
        
        // Wait for server thread to finish
        if (server_thread_.joinable()) {
            server_thread_.join();
        }
        
        // Cleanup components
        database_manager_->disconnect();
        
        spdlog::info("TCP Server stopped");
        
    } catch (const std::exception& e) {
        spdlog::error("Error stopping TCP Server: {}", e.what());
    }
}

void TCPServer::start_accept() {
    if (!running_) return;

    try {
        auto socket = std::make_shared<asio::ip::tcp::socket>(io_context_);

        acceptor_.async_accept(*socket,
            [this, socket](const asio::error_code& error) {
                handle_connection(socket, error);

                // Accept next connection
                start_accept();
            });

    } catch (const std::exception& e) {
        if (running_) {
            spdlog::error("Error accepting connection: {}", e.what());
        }
    }
}

void TCPServer::handle_connection(std::shared_ptr<asio::ip::tcp::socket> socket,
                                 const asio::error_code& error) {
    if (error) {
        if (running_) {
            spdlog::error("Connection error: {}", error.message());
        }
        return;
    }
    
    // Generate client ID
    std::string client_id = generate_session_id();
    
    // Store client
    {
        std::lock_guard<std::mutex> lock(clients_mutex_);
        clients_[client_id] = socket;
    }
    
    spdlog::info("Client connected: {} from {}", client_id, 
                socket->remote_endpoint().address().to_string());
    
    // Start reading messages from this client
    read_message(socket);
}

void TCPServer::read_message(std::shared_ptr<asio::ip::tcp::socket> socket) {
    auto buffer = std::make_shared<std::vector<uint8_t>>(4); // Length header
    
    asio::async_read(*socket, asio::buffer(*buffer),
        [this, socket, buffer](const asio::error_code& error, std::size_t bytes_transferred) {
            if (error) {
                spdlog::error("Error reading message length: {}", error.message());
                return;
            }
            
            // Extract message length
            uint32_t message_length = 0;
            std::memcpy(&message_length, buffer->data(), 4);
            message_length = ntohl(message_length); // Convert from network byte order
            
            // Read message type (1 byte)
            auto type_buffer = std::make_shared<std::vector<uint8_t>>(1);
            
            asio::async_read(*socket, asio::buffer(*type_buffer),
                [this, socket, message_length, type_buffer](const asio::error_code& error, std::size_t bytes_transferred) {
                    if (error) {
                        spdlog::error("Error reading message type: {}", error.message());
                        return;
                    }
                    
                    // Read message data
                    auto data_buffer = std::make_shared<std::vector<uint8_t>>(message_length);
                    
                    asio::async_read(*socket, asio::buffer(*data_buffer),
                        [this, socket, type_buffer, data_buffer](const asio::error_code& error, std::size_t bytes_transferred) {
                            if (error) {
                                spdlog::error("Error reading message data: {}", error.message());
                                return;
                            }
                            
                            // Combine type and data for processing
                            std::vector<uint8_t> complete_message;
                            complete_message.push_back((*type_buffer)[0]); // Message type
                            complete_message.insert(complete_message.end(), data_buffer->begin(), data_buffer->end()); // Message data

                            // Process the complete message
                            process_message(socket, complete_message);

                            // Continue reading next message
                            read_message(socket);
                        });
                });
        });
}

void TCPServer::process_message(std::shared_ptr<asio::ip::tcp::socket> socket,
                               const std::vector<uint8_t>& data) {
    try {
        auto [message_type, message_data] = parse_message(data);

        std::string response;

        switch (message_type) {
            case MessageType::IMAGE_DATA:
                response = message_handler_->handle_image_data(message_data, *image_processor_, *database_manager_);

                // Update camera frame cache for streaming to clients
                try {
                    std::string json_str(message_data.begin(), message_data.end());
                    nlohmann::json json_data = nlohmann::json::parse(json_str);

                    if (json_data.find("metadata") != json_data.end()) {
                        std::string timestamp = json_data["metadata"]["timestamp"];
                        int width = json_data["metadata"]["image_shape"][2];
                        int height = json_data["metadata"]["image_shape"][1];

                        // Store base64 image data directly for caching
                        std::string encoded_image = json_data["image_data"];

                        update_camera_frame(encoded_image, timestamp, width, height);
                    }
                } catch (const std::exception& e) {
                    spdlog::warn("Failed to update camera frame cache: {}", e.what());
                }
                break;

            case MessageType::REQUEST_3D:
                response = message_handler_->handle_3d_request(message_data, *image_processor_, *database_manager_);
                break;

            case MessageType::GET_CAMERA_FRAME:
                response = message_handler_->handle_camera_frame_request(message_data, *this);
                break;

            case MessageType::START_CAPTURE:
                response = message_handler_->handle_start_capture(message_data, *this);
                break;

            case MessageType::HEARTBEAT:
                response = RESPONSE_OK;
                break;

            default:
                spdlog::warn("Unknown message type: {}", static_cast<int>(message_type));
                response = RESPONSE_ERROR;
                break;
        }

        send_response(socket, response);

    } catch (const std::exception& e) {
        spdlog::error("Error processing message: {}", e.what());
        send_response(socket, RESPONSE_ERROR);
    }
}

void TCPServer::send_response(std::shared_ptr<asio::ip::tcp::socket> socket,
                             const std::string& response) {
    try {
        // Send length header (4 bytes, big-endian)
        uint32_t length = static_cast<uint32_t>(response.length());
        uint32_t network_length = htonl(length);
        asio::write(*socket, asio::buffer(&network_length, sizeof(network_length)));

        // Send response data
        asio::write(*socket, asio::buffer(response));
    } catch (const std::exception& e) {
        spdlog::error("Error sending response: {}", e.what());
    }
}

std::pair<MessageType, std::vector<uint8_t>> TCPServer::parse_message(
    const std::vector<uint8_t>& data) {
    
    if (data.empty()) {
        throw std::runtime_error("Empty message data");
    }
    
    MessageType message_type = static_cast<MessageType>(data[0]);
    std::vector<uint8_t> message_data(data.begin() + 1, data.end());
    
    return {message_type, message_data};
}

std::string TCPServer::create_response(const std::string& status,
                                     const std::string& data) {
    nlohmann::json response;
    response["status"] = status;
    response["timestamp"] = timestamp_to_string(std::chrono::system_clock::now());
    
    if (!data.empty()) {
        response["data"] = data;
    }
    
    return response.dump();
}

void TCPServer::remove_client(const std::string& client_id) {
    std::lock_guard<std::mutex> lock(clients_mutex_);
    auto it = clients_.find(client_id);
    if (it != clients_.end()) {
        if (it->second && it->second->is_open()) {
            it->second->close();
        }
        clients_.erase(it);
        spdlog::info("Client removed: {}", client_id);
    }
}

void TCPServer::update_camera_frame(const std::string& image_data_base64,
                                   const std::string& timestamp,
                                   int width, int height) {
    std::lock_guard<std::mutex> lock(frame_cache_mutex_);
    latest_camera_frame_.image_data_base64 = image_data_base64;
    latest_camera_frame_.timestamp = timestamp;
    latest_camera_frame_.width = width;
    latest_camera_frame_.height = height;
    spdlog::debug("Camera frame updated: {}x{}, {} base64 chars", width, height, image_data_base64.size());
}

bool TCPServer::get_latest_camera_frame(std::string& image_data_base64,
                                        std::string& timestamp,
                                        int& width, int& height) {
    std::lock_guard<std::mutex> lock(frame_cache_mutex_);

    if (latest_camera_frame_.image_data_base64.empty()) {
        return false;
    }

    image_data_base64 = latest_camera_frame_.image_data_base64;
    timestamp = latest_camera_frame_.timestamp;
    width = latest_camera_frame_.width;
    height = latest_camera_frame_.height;

    return true;
}

} // namespace ai3d
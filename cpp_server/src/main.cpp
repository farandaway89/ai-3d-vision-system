#include "common.h"
#include "tcp_server.h"
#include <iostream>
#include <fstream>
#include <signal.h>

using namespace ai3d;

// Global server instance for signal handling
std::unique_ptr<TCPServer> g_server = nullptr;

void signal_handler(int signal) {
    std::cout << "\nReceived signal " << signal << ". Shutting down server..." << std::endl;
    if (g_server) {
        g_server->stop();
    }
    exit(0);
}

ServerConfig load_config(const std::string& config_file) {
    ServerConfig config;
    
    try {
        std::ifstream file(config_file);
        if (file.is_open()) {
            nlohmann::json json_config;
            file >> json_config;
            
            // Load configuration values
            config.host = json_config["server"].value("host", "localhost");
            config.port = json_config["server"].value("port", 8888);
            config.db_host = json_config["database"].value("host", "localhost");
            config.db_port = json_config["database"].value("port", 3306);
            config.db_name = json_config["database"].value("name", "ai3d_vision");
            config.db_user = json_config["database"].value("user", "root");
            config.db_password = json_config["database"].value("password", "");
            config.image_storage_path = json_config["image_processing"].value("output_directory", "./images");
            config.model_storage_path = json_config.value("model_storage_path", "./models");
            config.max_clients = json_config["server"].value("max_connections", 10);
            config.image_quality = json_config["image_processing"].value("compression_quality", 95);
            config.enable_3d_reconstruction = json_config.value("enable_3d_reconstruction", true);
            config.enable_logging = json_config.value("enable_logging", true);
            
            std::cout << "Configuration loaded from: " << config_file << std::endl;
        } else {
            std::cout << "Config file not found, using default configuration" << std::endl;
        }
    } catch (const std::exception& e) {
        std::cerr << "Error loading config: " << e.what() << std::endl;
        std::cout << "Using default configuration" << std::endl;
    }
    
    return config;
}

void create_default_config(const std::string& config_file) {
    nlohmann::json config;
    
    config["host"] = "localhost";
    config["port"] = 8888;
    config["database"]["host"] = "localhost";
    config["database"]["port"] = 3306;
    config["database"]["name"] = "ai3d_vision";
    config["database"]["user"] = "root";
    config["database"]["password"] = "";
    config["image_storage_path"] = "./images";
    config["model_storage_path"] = "./models";
    config["max_clients"] = 10;
    config["image_quality"] = 95;
    config["enable_3d_reconstruction"] = true;
    config["enable_logging"] = true;
    
    std::ofstream file(config_file);
    if (file.is_open()) {
        file << config.dump(4);
        file.close();
        std::cout << "Default configuration created: " << config_file << std::endl;
    }
}

void print_usage(const char* program_name) {
    std::cout << "AI-Driven 3D Vision Server\n";
    std::cout << "Usage: " << program_name << " [options]\n\n";
    std::cout << "Options:\n";
    std::cout << "  -c, --config <file>    Configuration file path (default: config.json)\n";
    std::cout << "  -h, --help             Show this help message\n";
    std::cout << "  -v, --version          Show version information\n";
    std::cout << "  --create-config         Create default configuration file\n";
    std::cout << "\nExample:\n";
    std::cout << "  " << program_name << " -c server_config.json\n";
}

void print_version() {
    std::cout << "AI-Driven 3D Vision Server v1.0.0\n";
    std::cout << "Built with OpenCV " << CV_VERSION << "\n";
    std::cout << "Open3D integration enabled\n";
}

int main(int argc, char* argv[]) {
    std::string config_file = "config.json";
    
    // Parse command line arguments
    for (int i = 1; i < argc; ++i) {
        std::string arg = argv[i];
        
        if (arg == "-h" || arg == "--help") {
            print_usage(argv[0]);
            return 0;
        } else if (arg == "-v" || arg == "--version") {
            print_version();
            return 0;
        } else if (arg == "--create-config") {
            create_default_config(config_file);
            return 0;
        } else if (arg == "-c" || arg == "--config") {
            if (i + 1 < argc) {
                config_file = argv[++i];
            } else {
                std::cerr << "Error: --config requires a file path" << std::endl;
                return 1;
            }
        } else {
            std::cerr << "Unknown option: " << arg << std::endl;
            print_usage(argv[0]);
            return 1;
        }
    }
    
    // Setup signal handlers
    signal(SIGINT, signal_handler);
    signal(SIGTERM, signal_handler);
    
    try {
        // Setup logging
        setup_logging("server.log");
        
        // Load configuration
        ServerConfig config = load_config(config_file);
        
        // Print configuration
        std::cout << "\n=== AI-Driven 3D Vision Server Configuration ===" << std::endl;
        std::cout << "Server: " << config.host << ":" << config.port << std::endl;
        std::cout << "Database: " << config.db_user << "@" << config.db_host << ":" << config.db_port << "/" << config.db_name << std::endl;
        std::cout << "Image Storage: " << config.image_storage_path << std::endl;
        std::cout << "Model Storage: " << config.model_storage_path << std::endl;
        std::cout << "Max Clients: " << config.max_clients << std::endl;
        std::cout << "3D Reconstruction: " << (config.enable_3d_reconstruction ? "Enabled" : "Disabled") << std::endl;
        std::cout << "===============================================\n" << std::endl;
        
        // Create and start server
        g_server = std::make_unique<TCPServer>(config);
        
        if (!g_server->start()) {
            std::cerr << "Failed to start server" << std::endl;
            return 1;
        }
        
        std::cout << "Server started successfully!" << std::endl;
        std::cout << "Press Ctrl+C to stop the server" << std::endl;
        
        // Keep server running
        while (g_server->is_running()) {
            std::this_thread::sleep_for(std::chrono::milliseconds(100));
        }
        
        std::cout << "Server stopped gracefully" << std::endl;
        
    } catch (const std::exception& e) {
        std::cerr << "Server error: " << e.what() << std::endl;
        return 1;
    }
    
    return 0;
}
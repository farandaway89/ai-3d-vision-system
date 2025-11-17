#include "database_manager.h"
#include <spdlog/spdlog.h>
#include <sstream>

namespace ai3d {

DatabaseManager::DatabaseManager(const ServerConfig& config)
    : config_(config)
    , mysql_connection_(nullptr)
    , connected_(false)
{
    spdlog::info("DatabaseManager initialized");
}

DatabaseManager::~DatabaseManager() {
    disconnect();
}

bool DatabaseManager::connect() {
    try {
        // Initialize MySQL connection
        mysql_connection_ = mysql_init(nullptr);
        if (!mysql_connection_) {
            spdlog::error("Failed to initialize MySQL connection");
            return false;
        }

        // Connect to MySQL server
        if (!mysql_real_connect(mysql_connection_,
                               config_.db_host.c_str(),
                               config_.db_user.c_str(),
                               config_.db_password.c_str(),
                               config_.db_name.c_str(),
                               config_.db_port,
                               nullptr, 0)) {
            spdlog::error("Failed to connect to MySQL: {}", mysql_error(mysql_connection_));
            mysql_close(mysql_connection_);
            mysql_connection_ = nullptr;
            return false;
        }

        // Set character set to UTF-8
        mysql_set_character_set(mysql_connection_, "utf8");

        connected_ = true;
        spdlog::info("Connected to MySQL database: {}@{}:{}", 
                    config_.db_user, config_.db_host, config_.db_port);

        // Create tables if they don't exist
        if (!create_tables()) {
            spdlog::error("Failed to create database tables");
            return false;
        }

        return true;

    } catch (const std::exception& e) {
        spdlog::error("Database connection failed: {}", e.what());
        return false;
    }
}

void DatabaseManager::disconnect() {
    if (mysql_connection_) {
        mysql_close(mysql_connection_);
        mysql_connection_ = nullptr;
        connected_ = false;
        spdlog::info("Disconnected from MySQL database");
    }
}

bool DatabaseManager::create_tables() {
    try {
        // Create sessions table
        std::string create_sessions_table = R"(
            CREATE TABLE IF NOT EXISTS sessions (
                session_id VARCHAR(255) PRIMARY KEY,
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                status ENUM('ACTIVE', 'COMPLETED', 'ERROR', 'CANCELLED') DEFAULT 'ACTIVE'
            )
        )";

        if (!execute_query(create_sessions_table)) {
            spdlog::error("Failed to create sessions table");
            return false;
        }

        // Create image_metadata table
        std::string create_images_table = R"(
            CREATE TABLE IF NOT EXISTS image_metadata (
                id INT AUTO_INCREMENT PRIMARY KEY,
                session_id VARCHAR(255),
                timestamp VARCHAR(255),
                image_width INT,
                image_height INT,
                format VARCHAR(50),
                file_path VARCHAR(500),
                processing_info JSON,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE
            )
        )";

        if (!execute_query(create_images_table)) {
            spdlog::error("Failed to create image_metadata table");
            return false;
        }

        // Create reconstruction_results table
        std::string create_reconstruction_table = R"(
            CREATE TABLE IF NOT EXISTS reconstruction_results (
                id INT AUTO_INCREMENT PRIMARY KEY,
                session_id VARCHAR(255),
                status VARCHAR(50),
                model_path VARCHAR(500),
                error_message TEXT,
                metrics JSON,
                completion_time TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE
            )
        )";

        if (!execute_query(create_reconstruction_table)) {
            spdlog::error("Failed to create reconstruction_results table");
            return false;
        }

        spdlog::info("Database tables created successfully");
        return true;

    } catch (const std::exception& e) {
        spdlog::error("Failed to create tables: {}", e.what());
        return false;
    }
}

bool DatabaseManager::execute_query(const std::string& query) {
    try {
        if (!connected_ || !mysql_connection_) {
            spdlog::error("Database not connected");
            return false;
        }

        if (mysql_query(mysql_connection_, query.c_str()) != 0) {
            spdlog::error("Query execution failed: {}", mysql_error(mysql_connection_));
            return false;
        }

        return true;

    } catch (const std::exception& e) {
        spdlog::error("Query execution error: {}", e.what());
        return false;
    }
}

bool DatabaseManager::execute_select_query(const std::string& query, 
                                          std::vector<std::vector<std::string>>& results) {
    try {
        if (!connected_ || !mysql_connection_) {
            spdlog::error("Database not connected");
            return false;
        }

        if (mysql_query(mysql_connection_, query.c_str()) != 0) {
            spdlog::error("Select query failed: {}", mysql_error(mysql_connection_));
            return false;
        }

        MYSQL_RES* result = mysql_store_result(mysql_connection_);
        if (!result) {
            spdlog::error("Failed to store result");
            return false;
        }

        MYSQL_ROW row;
        while ((row = mysql_fetch_row(result)) != nullptr) {
            std::vector<std::string> row_data;
            int num_fields = mysql_num_fields(result);
            
            for (int i = 0; i < num_fields; ++i) {
                row_data.push_back(row[i] ? row[i] : "");
            }
            results.push_back(row_data);
        }

        mysql_free_result(result);
        return true;

    } catch (const std::exception& e) {
        spdlog::error("Select query error: {}", e.what());
        return false;
    }
}

std::string DatabaseManager::escape_string(const std::string& str) {
    if (!mysql_connection_) return str;
    
    char* escaped = new char[str.length() * 2 + 1];
    mysql_real_escape_string(mysql_connection_, escaped, str.c_str(), str.length());
    std::string result(escaped);
    delete[] escaped;
    return result;
}

bool DatabaseManager::save_image_metadata(const ImageMetadata& metadata) {
    try {
        // Ensure session exists before inserting image metadata
        // Use INSERT IGNORE to avoid duplicate key errors if session already exists
        std::stringstream session_query;
        session_query << "INSERT IGNORE INTO sessions (session_id) VALUES ("
                     << "'" << escape_string(metadata.session_id) << "')";

        if (!execute_query(session_query.str())) {
            spdlog::warn("Could not ensure session exists (may already exist): {}", metadata.session_id);
            // Continue anyway - session might already exist
        }

        std::stringstream query;
        query << "INSERT INTO image_metadata (session_id, timestamp, image_width, image_height, "
               << "format, file_path, processing_info) VALUES ("
               << "'" << escape_string(metadata.session_id) << "', "
               << "'" << escape_string(metadata.timestamp) << "', "
               << metadata.image_size.width << ", "
               << metadata.image_size.height << ", "
               << "'" << escape_string(metadata.format) << "', "
               << "'" << escape_string(metadata.file_path) << "', "
               << "'" << escape_string(nlohmann::json(metadata.processing_info).dump()) << "')";

        if (!execute_query(query.str())) {
            spdlog::error("Failed to save image metadata");
            return false;
        }

        spdlog::info("Image metadata saved for session: {}", metadata.session_id);
        return true;

    } catch (const std::exception& e) {
        spdlog::error("Failed to save image metadata: {}", e.what());
        return false;
    }
}

bool DatabaseManager::get_image_metadata(const SessionID& session_id, 
                                       std::vector<ImageMetadata>& metadata_list) {
    try {
        std::string query = "SELECT * FROM image_metadata WHERE session_id = '" + 
                           escape_string(session_id) + "' ORDER BY created_at ASC";

        std::vector<std::vector<std::string>> results;
        if (!execute_select_query(query, results)) {
            spdlog::error("Failed to get image metadata");
            return false;
        }

        metadata_list.clear();
        for (const auto& row : results) {
            if (row.size() >= 8) {
                ImageMetadata metadata;
                metadata.session_id = row[1];
                metadata.timestamp = row[2];
                metadata.image_size.width = std::stoi(row[3]);
                metadata.image_size.height = std::stoi(row[4]);
                metadata.format = row[5];
                metadata.file_path = row[6];
                
                // Parse processing info JSON
                try {
                    metadata.processing_info = nlohmann::json::parse(row[7]);
                } catch (...) {
                    metadata.processing_info = {};
                }
                
                metadata_list.push_back(metadata);
            }
        }

        spdlog::info("Retrieved {} image metadata records for session: {}", 
                    metadata_list.size(), session_id);
        return true;

    } catch (const std::exception& e) {
        spdlog::error("Failed to get image metadata: {}", e.what());
        return false;
    }
}

bool DatabaseManager::save_reconstruction_result(const ReconstructionResult& result) {
    try {
        std::stringstream query;
        query << "INSERT INTO reconstruction_results (session_id, pointcloud_path, "
               << "reconstruction_method, reconstruction_time_ms, parameter_json) VALUES ("
               << "'" << escape_string(result.session_id) << "', "
               << "'" << escape_string(result.model_path) << "', "
               << "'SfM', "
               << "0, "
               << "'" << escape_string(nlohmann::json(result.metrics).dump()) << "')";

        if (!execute_query(query.str())) {
            spdlog::error("Failed to save reconstruction result");
            return false;
        }

        spdlog::info("Reconstruction result saved for session: {}", result.session_id);
        return true;

    } catch (const std::exception& e) {
        spdlog::error("Failed to save reconstruction result: {}", e.what());
        return false;
    }
}

bool DatabaseManager::get_reconstruction_result(const SessionID& session_id,
                                               ReconstructionResult& result) {
    try {
        std::string query = "SELECT * FROM reconstruction_results WHERE session_id = '" +
                           escape_string(session_id) + "' ORDER BY created_at DESC LIMIT 1";

        std::vector<std::vector<std::string>> results;
        if (!execute_select_query(query, results)) {
            spdlog::error("Failed to get reconstruction result");
            return false;
        }

        if (results.empty()) {
            spdlog::warn("No reconstruction result found for session: {}", session_id);
            return false;
        }

        const auto& row = results[0];
        // Columns: id, session_id, pointcloud_path, mesh_path, rms_error, point_count,
        //          reconstruction_method, reconstruction_time_ms, parameter_json, created_at
        if (row.size() >= 10) {
            result.session_id = row[1];
            result.model_path = row[2];  // pointcloud_path
            result.status = "COMPLETED";
            result.error_message = "";

            // Parse parameter_json to metrics
            try {
                result.metrics = nlohmann::json::parse(row[8]);
            } catch (...) {
                result.metrics = {};
            }

            // Use created_at as completion_time
            result.completion_time = string_to_timestamp(row[9]);
        }

        spdlog::info("Retrieved reconstruction result for session: {}", session_id);
        return true;

    } catch (const std::exception& e) {
        spdlog::error("Failed to get reconstruction result: {}", e.what());
        return false;
    }
}

bool DatabaseManager::create_session(const SessionID& session_id, const std::string& description) {
    try {
        std::stringstream query;
        query << "INSERT INTO sessions (session_id, description) VALUES ("
               << "'" << escape_string(session_id) << "', "
               << "'" << escape_string(description) << "')";

        if (!execute_query(query.str())) {
            spdlog::error("Failed to create session");
            return false;
        }

        spdlog::info("Session created: {}", session_id);
        return true;

    } catch (const std::exception& e) {
        spdlog::error("Failed to create session: {}", e.what());
        return false;
    }
}

bool DatabaseManager::get_active_sessions(std::vector<SessionID>& sessions) {
    try {
        std::string query = "SELECT session_id FROM sessions WHERE status = 'ACTIVE' ORDER BY created_at DESC";

        std::vector<std::vector<std::string>> results;
        if (!execute_select_query(query, results)) {
            spdlog::error("Failed to get active sessions");
            return false;
        }

        sessions.clear();
        for (const auto& row : results) {
            if (!row.empty()) {
                sessions.push_back(row[0]);
            }
        }

        spdlog::info("Retrieved {} active sessions", sessions.size());
        return true;

    } catch (const std::exception& e) {
        spdlog::error("Failed to get active sessions: {}", e.what());
        return false;
    }
}

bool DatabaseManager::get_session_statistics(const SessionID& session_id, nlohmann::json& stats) {
    try {
        // Get image count
        std::string image_count_query = "SELECT COUNT(*) FROM image_metadata WHERE session_id = '" + 
                                      escape_string(session_id) + "'";
        
        std::vector<std::vector<std::string>> image_results;
        if (execute_select_query(image_count_query, image_results)) {
            stats["image_count"] = image_results.empty() ? 0 : std::stoi(image_results[0][0]);
        }

        // Get reconstruction status
        std::string recon_query = "SELECT status FROM reconstruction_results WHERE session_id = '" + 
                                 escape_string(session_id) + "' ORDER BY created_at DESC LIMIT 1";
        
        std::vector<std::vector<std::string>> recon_results;
        if (execute_select_query(recon_query, recon_results)) {
            stats["reconstruction_status"] = recon_results.empty() ? "NONE" : recon_results[0][0];
        }

        // Get session info
        std::string session_query = "SELECT created_at, status FROM sessions WHERE session_id = '" + 
                                   escape_string(session_id) + "'";
        
        std::vector<std::vector<std::string>> session_results;
        if (execute_select_query(session_query, session_results)) {
            if (!session_results.empty()) {
                stats["session_created"] = session_results[0][0];
                stats["session_status"] = session_results[0][1];
            }
        }

        return true;

    } catch (const std::exception& e) {
        spdlog::error("Failed to get session statistics: {}", e.what());
        return false;
    }
}

bool DatabaseManager::get_system_statistics(nlohmann::json& stats) {
    try {
        // Get total sessions
        std::string total_sessions_query = "SELECT COUNT(*) FROM sessions";
        std::vector<std::vector<std::string>> total_results;
        if (execute_select_query(total_sessions_query, total_results)) {
            stats["total_sessions"] = total_results.empty() ? 0 : std::stoi(total_results[0][0]);
        }

        // Get active sessions
        std::string active_sessions_query = "SELECT COUNT(*) FROM sessions WHERE status = 'ACTIVE'";
        std::vector<std::vector<std::string>> active_results;
        if (execute_select_query(active_sessions_query, active_results)) {
            stats["active_sessions"] = active_results.empty() ? 0 : std::stoi(active_results[0][0]);
        }

        // Get total images
        std::string total_images_query = "SELECT COUNT(*) FROM image_metadata";
        std::vector<std::vector<std::string>> images_results;
        if (execute_select_query(total_images_query, images_results)) {
            stats["total_images"] = images_results.empty() ? 0 : std::stoi(images_results[0][0]);
        }

        // Get completed reconstructions
        std::string completed_query = "SELECT COUNT(*) FROM reconstruction_results WHERE status = 'COMPLETED'";
        std::vector<std::vector<std::string>> completed_results;
        if (execute_select_query(completed_query, completed_results)) {
            stats["completed_reconstructions"] = completed_results.empty() ? 0 : std::stoi(completed_results[0][0]);
        }

        return true;

    } catch (const std::exception& e) {
        spdlog::error("Failed to get system statistics: {}", e.what());
        return false;
    }
}

} // namespace ai3d
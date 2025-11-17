#pragma once

#include "common.h"
#include <mysql/mysql.h>
#include <vector>
#include <string>

namespace ai3d {

class DatabaseManager {
public:
    explicit DatabaseManager(const ServerConfig& config);
    ~DatabaseManager();

    // Connection management
    bool connect();
    void disconnect();
    bool is_connected() const { return connected_; }

    // Image metadata operations
    bool save_image_metadata(const ImageMetadata& metadata);
    bool get_image_metadata(const SessionID& session_id, std::vector<ImageMetadata>& metadata_list);
    bool delete_image_metadata(const SessionID& session_id);

    // 3D reconstruction operations
    bool save_reconstruction_result(const ReconstructionResult& result);
    bool get_reconstruction_result(const SessionID& session_id, ReconstructionResult& result);
    bool update_reconstruction_status(const SessionID& session_id, const std::string& status);

    // Session management
    bool create_session(const SessionID& session_id, const std::string& description = "");
    bool delete_session(const SessionID& session_id);
    bool get_active_sessions(std::vector<SessionID>& sessions);

    // Statistics and monitoring
    bool get_session_statistics(const SessionID& session_id, nlohmann::json& stats);
    bool get_system_statistics(nlohmann::json& stats);

private:
    ServerConfig config_;
    MYSQL* mysql_connection_;
    bool connected_;
    
    // Internal methods
    bool execute_query(const std::string& query);
    bool execute_select_query(const std::string& query, std::vector<std::vector<std::string>>& results);
    std::string escape_string(const std::string& str);
    bool create_tables();
    bool check_table_exists(const std::string& table_name);
};

} // namespace ai3d
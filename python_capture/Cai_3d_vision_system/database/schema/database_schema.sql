-- AI-Driven 3D Vision System Database Schema
-- MySQL Database Setup Script

-- Create database
CREATE DATABASE IF NOT EXISTS ai3d_vision 
CHARACTER SET utf8mb4 
COLLATE utf8mb4_unicode_ci;

USE ai3d_vision;

-- Sessions table
CREATE TABLE IF NOT EXISTS sessions (
    session_id VARCHAR(255) PRIMARY KEY,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    status ENUM('ACTIVE', 'COMPLETED', 'ERROR', 'CANCELLED') DEFAULT 'ACTIVE',
    INDEX idx_status (status),
    INDEX idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Image metadata table
CREATE TABLE IF NOT EXISTS image_metadata (
    id INT AUTO_INCREMENT PRIMARY KEY,
    session_id VARCHAR(255) NOT NULL,
    timestamp VARCHAR(255) NOT NULL,
    image_width INT NOT NULL,
    image_height INT NOT NULL,
    format VARCHAR(50) DEFAULT 'JPEG',
    file_path VARCHAR(500) NOT NULL,
    processing_info JSON,
    file_size BIGINT DEFAULT 0,
    checksum VARCHAR(64),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE,
    INDEX idx_session_id (session_id),
    INDEX idx_created_at (created_at),
    INDEX idx_file_path (file_path)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 3D reconstruction results table
CREATE TABLE IF NOT EXISTS reconstruction_results (
    id INT AUTO_INCREMENT PRIMARY KEY,
    session_id VARCHAR(255) NOT NULL,
    status VARCHAR(50) NOT NULL DEFAULT 'PROCESSING',
    model_path VARCHAR(500),
    error_message TEXT,
    metrics JSON,
    processing_time_ms INT DEFAULT 0,
    completion_time TIMESTAMP NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE,
    INDEX idx_session_id (session_id),
    INDEX idx_status (status),
    INDEX idx_completion_time (completion_time)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- System logs table
CREATE TABLE IF NOT EXISTS system_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    level VARCHAR(20) NOT NULL,
    message TEXT NOT NULL,
    component VARCHAR(100),
    session_id VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_level (level),
    INDEX idx_component (component),
    INDEX idx_session_id (session_id),
    INDEX idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Performance metrics table
CREATE TABLE IF NOT EXISTS performance_metrics (
    id INT AUTO_INCREMENT PRIMARY KEY,
    session_id VARCHAR(255),
    metric_name VARCHAR(100) NOT NULL,
    metric_value DOUBLE NOT NULL,
    metric_unit VARCHAR(20),
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE SET NULL,
    INDEX idx_session_id (session_id),
    INDEX idx_metric_name (metric_name),
    INDEX idx_timestamp (timestamp)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- User sessions table (for future authentication)
CREATE TABLE IF NOT EXISTS user_sessions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id VARCHAR(255) NOT NULL,
    session_id VARCHAR(255) NOT NULL,
    ip_address VARCHAR(45),
    user_agent TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP NOT NULL,
    FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE,
    INDEX idx_user_id (user_id),
    INDEX idx_session_id (session_id),
    INDEX idx_expires_at (expires_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Insert sample data
INSERT INTO sessions (session_id, description, status) VALUES 
('sample_session_001', 'Sample 3D scanning session for testing', 'ACTIVE'),
('sample_session_002', 'Another test session', 'COMPLETED')
ON DUPLICATE KEY UPDATE description = VALUES(description);

-- Create views for easier querying
CREATE OR REPLACE VIEW session_summary AS
SELECT 
    s.session_id,
    s.description,
    s.status,
    s.created_at,
    s.updated_at,
    COUNT(im.id) as image_count,
    MAX(im.created_at) as last_image_time,
    rr.status as reconstruction_status,
    rr.completion_time,
    rr.model_path
FROM sessions s
LEFT JOIN image_metadata im ON s.session_id = im.session_id
LEFT JOIN reconstruction_results rr ON s.session_id = rr.session_id
GROUP BY s.session_id, s.description, s.status, s.created_at, s.updated_at, 
         rr.status, rr.completion_time, rr.model_path;

-- Create stored procedures
DELIMITER //

-- Procedure to clean up old sessions
CREATE PROCEDURE CleanupOldSessions(IN days_old INT)
BEGIN
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;
    
    START TRANSACTION;
    
    -- Delete old completed sessions
    DELETE FROM sessions 
    WHERE status IN ('COMPLETED', 'ERROR', 'CANCELLED') 
    AND updated_at < DATE_SUB(NOW(), INTERVAL days_old DAY);
    
    -- Delete old system logs
    DELETE FROM system_logs 
    WHERE created_at < DATE_SUB(NOW(), INTERVAL days_old DAY);
    
    COMMIT;
END //

-- Procedure to get session statistics
CREATE PROCEDURE GetSessionStats(IN session_id_param VARCHAR(255))
BEGIN
    SELECT 
        s.session_id,
        s.description,
        s.status,
        s.created_at,
        COUNT(im.id) as total_images,
        SUM(im.file_size) as total_size_bytes,
        AVG(im.image_width * im.image_height) as avg_image_pixels,
        rr.status as reconstruction_status,
        rr.processing_time_ms,
        rr.completion_time
    FROM sessions s
    LEFT JOIN image_metadata im ON s.session_id = im.session_id
    LEFT JOIN reconstruction_results rr ON s.session_id = rr.session_id
    WHERE s.session_id = session_id_param
    GROUP BY s.session_id, s.description, s.status, s.created_at, 
             rr.status, rr.processing_time_ms, rr.completion_time;
END //

DELIMITER ;

-- Create indexes for better performance
CREATE INDEX idx_image_metadata_session_timestamp ON image_metadata(session_id, created_at);
CREATE INDEX idx_reconstruction_results_session_status ON reconstruction_results(session_id, status);

-- Insert initial system configuration
INSERT INTO system_logs (level, message, component) VALUES 
('INFO', 'Database schema initialized successfully', 'Database'),
('INFO', 'AI-Driven 3D Vision System database ready', 'System')
ON DUPLICATE KEY UPDATE message = VALUES(message);

-- Show table information
SHOW TABLES;
DESCRIBE sessions;
DESCRIBE image_metadata;
DESCRIBE reconstruction_results;

-- Display sample data
SELECT * FROM session_summary LIMIT 5;
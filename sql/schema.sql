-- AI 3D Vision System Database Schema
-- Created: 2025-10-30
-- Database: ai3d_vision

USE ai3d_vision;

-- 1. Image Captures Table
-- Stores individual captured images from Basler camera
CREATE TABLE IF NOT EXISTS image_captures (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    session_id VARCHAR(100) NOT NULL,
    image_path VARCHAR(512) NOT NULL,
    file_name VARCHAR(255) NOT NULL,
    capture_time TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    width INT NOT NULL,
    height INT NOT NULL,
    file_size BIGINT NOT NULL,
    camera_serial VARCHAR(100),
    exposure_time FLOAT,
    gain FLOAT,
    pixel_format VARCHAR(50),
    fps FLOAT,
    INDEX idx_session (session_id),
    INDEX idx_capture_time (capture_time)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 2. AI Analysis Results Table
-- Stores AI preprocessing results (segmentation, keypoints)
CREATE TABLE IF NOT EXISTS ai_analysis_results (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    image_id BIGINT NOT NULL,
    analysis_type ENUM('segmentation', 'keypoints', 'detection', 'classification') NOT NULL,
    result_json TEXT,
    confidence_score FLOAT,
    processing_time_ms INT,
    model_name VARCHAR(100),
    model_version VARCHAR(50),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_image (image_id),
    INDEX idx_analysis_type (analysis_type),
    FOREIGN KEY (image_id) REFERENCES image_captures(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 3. 3D Reconstruction Results Table
-- Stores 3D reconstruction outputs and metrics
CREATE TABLE IF NOT EXISTS reconstruction_results (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    session_id VARCHAR(100) NOT NULL,
    pointcloud_path VARCHAR(512),
    mesh_path VARCHAR(512),
    rms_error FLOAT,
    point_count INT,
    reconstruction_method VARCHAR(100),
    reconstruction_time_ms INT,
    parameter_json TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_session (session_id),
    INDEX idx_rms_error (rms_error)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 4. System Logs Table
-- Stores system-wide logs from all modules
CREATE TABLE IF NOT EXISTS system_logs (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    log_level ENUM('DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL') NOT NULL DEFAULT 'INFO',
    module VARCHAR(100) NOT NULL,
    message TEXT NOT NULL,
    error_details TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_log_level (log_level),
    INDEX idx_module (module),
    INDEX idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 5. Performance Metrics Table
-- Stores performance benchmarks
CREATE TABLE IF NOT EXISTS performance_metrics (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    session_id VARCHAR(100),
    metric_type VARCHAR(100) NOT NULL,
    metric_value FLOAT NOT NULL,
    metric_unit VARCHAR(50),
    measurement_time TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_session (session_id),
    INDEX idx_metric_type (metric_type),
    INDEX idx_measurement_time (measurement_time)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 6. TCP Connection Logs Table
-- Stores TCP/IP connection status
CREATE TABLE IF NOT EXISTS tcp_connection_logs (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    connection_type ENUM('python_to_cpp', 'cpp_to_csharp') NOT NULL,
    client_address VARCHAR(100),
    connection_status ENUM('connected', 'disconnected', 'error') NOT NULL,
    data_transfer_bytes BIGINT,
    latency_ms INT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_connection_type (connection_type),
    INDEX idx_status (connection_status),
    INDEX idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Insert initial system log
INSERT INTO system_logs (log_level, module, message)
VALUES ('INFO', 'database', 'Database schema created successfully');

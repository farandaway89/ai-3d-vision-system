using System;
using System.Collections.Generic;
using System.Data;
using System.Threading.Tasks;
using MySql.Data.MySqlClient;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Logging;
using AI3DVisionClient.Models;

namespace AI3DVisionClient.Services
{
    /// <summary>
    /// Database Service for querying MySQL database
    /// MySQL 데이터베이스 조회 서비스
    /// </summary>
    public class DatabaseService : IDisposable
    {
        private readonly ILogger<DatabaseService> _logger;
        private readonly string _connectionString;
        
        public DatabaseService(ILogger<DatabaseService> logger, IConfiguration configuration)
        {
            _logger = logger;
            
            var host = configuration["Database:Host"] ?? "localhost";
            var port = configuration["Database:Port"] ?? "3300";
            var database = configuration["Database:Name"] ?? "ai3d_vision";
            var username = configuration["Database:Username"] ?? "root";
            var password = configuration["Database:Password"] ?? "1234";
            
            _connectionString = $"Server={host};Port={port};Database={database};Uid={username};Pwd={password};";
        }
        
        /// <summary>
        /// Get all sessions from database
        /// </summary>
        public async Task<List<SessionInfo>> GetSessionsAsync()
        {
            var sessions = new List<SessionInfo>();
            
            try
            {
                using var connection = new MySqlConnection(_connectionString);
                await connection.OpenAsync();
                
                var query = "SELECT session_id, created_at, status, image_count FROM sessions ORDER BY created_at DESC LIMIT 100";
                
                using var command = new MySqlCommand(query, connection);
                using var reader = await command.ExecuteReaderAsync();
                
                while (await reader.ReadAsync())
                {
                    sessions.Add(new SessionInfo
                    {
                        SessionId = reader.GetString("session_id"),
                        CreatedAt = reader.GetDateTime("created_at"),
                        Status = reader.IsDBNull("status") ? "UNKNOWN" : reader.GetString("status"),
                        ImageCount = reader.IsDBNull("image_count") ? 0 : reader.GetInt32("image_count")
                    });
                }
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Failed to get sessions from database");
            }
            
            return sessions;
        }
        
        /// <summary>
        /// Get reconstruction results for a session
        /// </summary>
        public async Task<ReconstructionResult?> GetReconstructionResultAsync(string sessionId)
        {
            try
            {
                using var connection = new MySqlConnection(_connectionString);
                await connection.OpenAsync();
                
                var query = "SELECT * FROM reconstruction_results WHERE session_id = @sessionId ORDER BY completed_at DESC LIMIT 1";
                
                using var command = new MySqlCommand(query, connection);
                command.Parameters.AddWithValue("@sessionId", sessionId);
                
                using var reader = await command.ExecuteReaderAsync();
                
                if (await reader.ReadAsync())
                {
                    return new ReconstructionResult
                    {
                        SessionId = reader.GetString("session_id"),
                        ModelPath = reader.IsDBNull("model_path") ? "" : reader.GetString("model_path"),
                        Status = reader.IsDBNull("status") ? "UNKNOWN" : reader.GetString("status"),
                        PointCount = reader.IsDBNull("point_count") ? 0 : reader.GetInt32("point_count"),
                        TriangleCount = reader.IsDBNull("triangle_count") ? 0 : reader.GetInt32("triangle_count"),
                        ProcessingTimeMs = reader.IsDBNull("processing_time_ms") ? 0 : reader.GetDouble("processing_time_ms"),
                        CompletionTime = reader.IsDBNull("completed_at") ? DateTime.MinValue : reader.GetDateTime("completed_at"),
                        ErrorMessage = reader.IsDBNull("error_message") ? null : reader.GetString("error_message")
                    };
                }
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, $"Failed to get reconstruction result for session: {sessionId}");
            }
            
            return null;
        }
        
        /// <summary>
        /// Get image metadata for a session
        /// </summary>
        public async Task<List<ImageMetadata>> GetImageMetadataAsync(string sessionId)
        {
            var images = new List<ImageMetadata>();
            
            try
            {
                using var connection = new MySqlConnection(_connectionString);
                await connection.OpenAsync();
                
                var query = "SELECT * FROM image_metadata WHERE session_id = @sessionId ORDER BY captured_at";
                
                using var command = new MySqlCommand(query, connection);
                command.Parameters.AddWithValue("@sessionId", sessionId);
                
                using var reader = await command.ExecuteReaderAsync();
                
                while (await reader.ReadAsync())
                {
                    images.Add(new ImageMetadata
                    {
                        ImageId = reader.GetInt32("image_id"),
                        SessionId = reader.GetString("session_id"),
                        FilePath = reader.IsDBNull("file_path") ? "" : reader.GetString("file_path"),
                        Width = reader.IsDBNull("width") ? 0 : reader.GetInt32("width"),
                        Height = reader.IsDBNull("height") ? 0 : reader.GetInt32("height"),
                        CapturedAt = reader.GetDateTime("captured_at"),
                        FileSize = reader.IsDBNull("file_size") ? 0 : reader.GetInt64("file_size")
                    });
                }
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, $"Failed to get image metadata for session: {sessionId}");
            }
            
            return images;
        }
        
        /// <summary>
        /// Get performance metrics for a session
        /// </summary>
        public async Task<List<PerformanceMetric>> GetPerformanceMetricsAsync(string sessionId)
        {
            var metrics = new List<PerformanceMetric>();
            
            try
            {
                using var connection = new MySqlConnection(_connectionString);
                await connection.OpenAsync();
                
                var query = "SELECT * FROM performance_metrics WHERE session_id = @sessionId ORDER BY recorded_at";
                
                using var command = new MySqlCommand(query, connection);
                command.Parameters.AddWithValue("@sessionId", sessionId);
                
                using var reader = await command.ExecuteReaderAsync();
                
                while (await reader.ReadAsync())
                {
                    metrics.Add(new PerformanceMetric
                    {
                        MetricId = reader.GetInt32("metric_id"),
                        SessionId = reader.GetString("session_id"),
                        Fps = reader.IsDBNull("fps") ? 0 : reader.GetDouble("fps"),
                        LatencyMs = reader.IsDBNull("latency_ms") ? 0 : reader.GetDouble("latency_ms"),
                        CpuUsage = reader.IsDBNull("cpu_usage") ? 0 : reader.GetDouble("cpu_usage"),
                        MemoryUsage = reader.IsDBNull("memory_usage_mb") ? 0 : reader.GetDouble("memory_usage_mb"),
                        RecordedAt = reader.GetDateTime("recorded_at")
                    });
                }
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, $"Failed to get performance metrics for session: {sessionId}");
            }
            
            return metrics;
        }
        
        public void Dispose()
        {
            // Connection is disposed in each method
        }
    }
    
    public class SessionInfo
    {
        public string SessionId { get; set; } = "";
        public DateTime CreatedAt { get; set; }
        public string Status { get; set; } = "";
        public int ImageCount { get; set; }
    }
    
    public class ImageMetadata
    {
        public int ImageId { get; set; }
        public string SessionId { get; set; } = "";
        public string FilePath { get; set; } = "";
        public int Width { get; set; }
        public int Height { get; set; }
        public DateTime CapturedAt { get; set; }
        public long FileSize { get; set; }
    }
    
    public class PerformanceMetric
    {
        public int MetricId { get; set; }
        public string SessionId { get; set; } = "";
        public double Fps { get; set; }
        public double LatencyMs { get; set; }
        public double CpuUsage { get; set; }
        public double MemoryUsage { get; set; }
        public DateTime RecordedAt { get; set; }
    }
}

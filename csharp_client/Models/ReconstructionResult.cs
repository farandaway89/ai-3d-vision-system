using System;
using System.Collections.Generic;

namespace AI3DVisionClient.Models
{
    /// <summary>
    /// 3D Reconstruction Result Model
    /// 3D 복원 결과 모델
    /// </summary>
    public class ReconstructionResult
    {
        public string SessionId { get; set; } = string.Empty;
        public string ModelPath { get; set; } = string.Empty;
        public string Status { get; set; } = "PROCESSING"; // PROCESSING, COMPLETED, ERROR
        public int PointCount { get; set; }
        public int TriangleCount { get; set; }
        public double ProcessingTimeMs { get; set; }
        public DateTime CompletionTime { get; set; }
        public string? ErrorMessage { get; set; }
        
        // Metrics
        public double? RMS_Error { get; set; }  // Root Mean Square 오차 (목표: 2mm 이하)
        public Dictionary<string, object>? Metrics { get; set; }
    }
}

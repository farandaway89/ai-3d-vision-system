using System;
using System.IO;
using System.Net.Http;
using System.Threading.Tasks;
using Microsoft.Extensions.Logging;

namespace AI3DVisionClient.Services
{
    /// <summary>
    /// Service for loading 3D models from server
    /// 서버에서 3D 모델을 로드하는 서비스
    /// </summary>
    public class ModelLoadService
    {
        private readonly ILogger<ModelLoadService> _logger;
        private readonly HttpClient _httpClient;
        
        public ModelLoadService(ILogger<ModelLoadService> logger)
        {
            _logger = logger;
            _httpClient = new HttpClient();
        }
        
        /// <summary>
        /// Download and load 3D model from server
        /// </summary>
        public async Task<string?> DownloadModelFromServerAsync(string modelPath, string localSavePath)
        {
            try
            {
                // If modelPath is a local path, just copy it
                if (File.Exists(modelPath))
                {
                    File.Copy(modelPath, localSavePath, true);
                    _logger.LogInformation($"Copied model from {modelPath} to {localSavePath}");
                    return localSavePath;
                }
                
                // If modelPath is a URL, download it
                if (modelPath.StartsWith("http://") || modelPath.StartsWith("https://"))
                {
                    var response = await _httpClient.GetAsync(modelPath);
                    response.EnsureSuccessStatusCode();
                    
                    var fileBytes = await response.Content.ReadAsByteArrayAsync();
                    await File.WriteAllBytesAsync(localSavePath, fileBytes);
                    
                    _logger.LogInformation($"Downloaded model from {modelPath} to {localSavePath}");
                    return localSavePath;
                }
                
                // If modelPath is a network path
                if (modelPath.StartsWith("\\\\"))
                {
                    File.Copy(modelPath, localSavePath, true);
                    _logger.LogInformation($"Copied model from network path {modelPath} to {localSavePath}");
                    return localSavePath;
                }
                
                return null;
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, $"Failed to download model from {modelPath}");
                return null;
            }
        }
        
        /// <summary>
        /// Check if model file exists and is accessible
        /// </summary>
        public bool IsModelAccessible(string modelPath)
        {
            try
            {
                if (string.IsNullOrEmpty(modelPath))
                    return false;
                
                if (modelPath.StartsWith("http://") || modelPath.StartsWith("https://"))
                    return true; // Assume accessible, will check during download
                
                return File.Exists(modelPath);
            }
            catch
            {
                return false;
            }
        }
        
        /// <summary>
        /// Get local cache directory for models
        /// </summary>
        public string GetModelCacheDirectory()
        {
            var cacheDir = Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                "AI3DVisionClient",
                "Models"
            );
            
            if (!Directory.Exists(cacheDir))
            {
                Directory.CreateDirectory(cacheDir);
            }
            
            return cacheDir;
        }
    }
}

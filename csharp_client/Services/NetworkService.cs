using System;
using System.Net.Sockets;
using System.Threading.Tasks;
using System.IO;
using Newtonsoft.Json;
using Microsoft.Extensions.Logging;

namespace AI3DVisionClient.Services
{
    /// <summary>
    /// Network Service for communication with C++ server
    /// C++ 서버와의 TCP/IP 통신 서비스
    /// </summary>
    public class NetworkService : IDisposable
    {
        private readonly ILogger<NetworkService> _logger;
        private TcpClient? _tcpClient;
        private NetworkStream? _stream;
        private bool _isConnected = false;
        
        public string ServerHost { get; set; } = "localhost";
        public int ServerPort { get; set; } = 8888;
        public bool IsConnected => _isConnected && _tcpClient?.Connected == true;
        
        public NetworkService(ILogger<NetworkService> logger)
        {
            _logger = logger;
        }
        
        /// <summary>
        /// Connect to C++ server
        /// </summary>
        public async Task<bool> ConnectAsync()
        {
            try
            {
                _tcpClient = new TcpClient();
                await _tcpClient.ConnectAsync(ServerHost, ServerPort);
                _stream = _tcpClient.GetStream();
                _isConnected = true;
                
                _logger.LogInformation($"Connected to server at {ServerHost}:{ServerPort}");
                return true;
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Failed to connect to server");
                _isConnected = false;
                return false;
            }
        }
        
        /// <summary>
        /// Disconnect from server
        /// </summary>
        public void Disconnect()
        {
            try
            {
                _stream?.Close();
                _tcpClient?.Close();
                _isConnected = false;
                _logger.LogInformation("Disconnected from server");
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Error during disconnect");
            }
        }
        
        /// <summary>
        /// Request 3D reconstruction for a session
        /// </summary>
        public async Task<string?> RequestReconstructionAsync(string sessionId)
        {
            if (!IsConnected)
            {
                if (!await ConnectAsync())
                    return null;
            }
            
            try
            {
                var request = new
                {
                    type = 0x02, // MSG_TYPE_3D_REQUEST
                    session_id = sessionId,
                    timestamp = DateTime.UtcNow.ToString("O")
                };
                
                var jsonRequest = JsonConvert.SerializeObject(request);
                var data = System.Text.Encoding.UTF8.GetBytes(jsonRequest);
                
                // Send message header
                var lengthBytes = BitConverter.GetBytes(data.Length);
                if (BitConverter.IsLittleEndian)
                    Array.Reverse(lengthBytes);
                
                await _stream!.WriteAsync(lengthBytes, 0, 4);
                await _stream.WriteAsync(new byte[] { 0x02 }, 0, 1); // Message type
                await _stream.WriteAsync(data, 0, data.Length);
                
                // Read response
                var responseBuffer = new byte[4096];
                var bytesRead = await _stream.ReadAsync(responseBuffer, 0, responseBuffer.Length);
                var response = System.Text.Encoding.UTF8.GetString(responseBuffer, 0, bytesRead);
                
                _logger.LogInformation("3D reconstruction requested for session: {SessionId}", sessionId);
                return response;
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Failed to request 3D reconstruction");
                return null;
            }
        }
        
        /// <summary>
        /// Request 3D model file path
        /// </summary>
        public async Task<string?> GetModelPathAsync(string sessionId)
        {
            if (!IsConnected)
            {
                if (!await ConnectAsync())
                    return null;
            }
            
            try
            {
                var request = new
                {
                    type = 0x04, // MSG_TYPE_STATUS_UPDATE
                    action = "get_model_path",
                    session_id = sessionId
                };
                
                var jsonRequest = JsonConvert.SerializeObject(request);
                var data = System.Text.Encoding.UTF8.GetBytes(jsonRequest);
                
                await _stream!.WriteAsync(BitConverter.GetBytes(data.Length), 0, 4);
                await _stream.WriteAsync(new byte[] { 0x04 }, 0, 1);
                await _stream.WriteAsync(data, 0, data.Length);
                
                var responseBuffer = new byte[4096];
                var bytesRead = await _stream.ReadAsync(responseBuffer, 0, responseBuffer.Length);
                var response = System.Text.Encoding.UTF8.GetString(responseBuffer, 0, bytesRead);
                
                return response;
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Failed to get model path");
                return null;
            }
        }
        
        public void Dispose()
        {
            Disconnect();
            _tcpClient?.Dispose();
            _stream?.Dispose();
        }
    }
}

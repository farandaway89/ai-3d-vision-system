using System;
using System.Collections.Generic;
using System.Collections.ObjectModel;
using System.ComponentModel;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Net.Sockets;
using System.Reflection;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Threading;
using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using HelixToolkit.Wpf.SharpDX;
using HelixToolkit.Wpf.SharpDX.Model;
using HelixToolkit.Wpf;
using Microsoft.Extensions.Logging;
using Microsoft.Extensions.Logging.Abstractions;
using Microsoft.Extensions.Configuration;
using Newtonsoft.Json;
using AI3DVisionClient.Services;
using AI3DVisionClient.Models;

namespace AI3DVisionClient.ViewModels
{
    public partial class MainViewModel : CommunityToolkit.Mvvm.ComponentModel.ObservableObject, IDisposable
    {
        private readonly ILogger<MainViewModel> _logger;
        private TcpClient? _tcpClient;
        private NetworkStream? _stream;
        private bool _isConnected = false;
        private bool _isCapturing = false;
        private bool _disposed = false;
        private DispatcherTimer? _cameraUpdateTimer;
        private DispatcherTimer? _autoCaptureTimer;
        private DispatcherTimer? _countdownTimer;
        private DateTime _nextCaptureTime;
        private const double CAPTURE_INTERVAL_SECONDS = 1.5;
        private readonly SemaphoreSlim _streamSemaphore = new SemaphoreSlim(1, 1);

        // Properties
        [ObservableProperty]
        private string _connectionStatus = "Disconnected";

        [ObservableProperty]
        private Brush _connectionStatusColor = Brushes.Red;

        [ObservableProperty]
        private string _serverStatus = "Offline";

        [ObservableProperty]
        private string _cameraStatus = "Disconnected";

        [ObservableProperty]
        private string _statusMessage = "Ready";

        [ObservableProperty]
        private string _currentSessionId = "";

        [ObservableProperty]
        private bool _isLoading = false;

        [ObservableProperty]
        private string _errorMessage = "";

        [ObservableProperty]
        private bool _hasError = false;

        [ObservableProperty]
        private string _processingTime = "";

        [ObservableProperty]
        private BitmapImage? _cameraPreviewImage;

        [ObservableProperty]
        private bool _hasCameraPreview = false;

        [ObservableProperty]
        private string _cameraFPS = "0";

        // Capture feedback properties
        [ObservableProperty]
        private double _imageDifferencePct = 0.0;

        [ObservableProperty]
        private bool _canReconstruct3D = false;

        [ObservableProperty]
        private string _captureGuidance = "Start Capture를 클릭하면 자동 촬영이 시작됩니다";

        [ObservableProperty]
        private Brush _guidanceColor = Brushes.Gray;

        // Capture progress properties
        [ObservableProperty]
        private int _captureCount = 0;

        [ObservableProperty]
        private int _minimumCaptureCount = 100;

        [ObservableProperty]
        private double _nextCaptureCountdown = 0.0;

        [ObservableProperty]
        private double _nextCaptureProgress = 0.0;

        [ObservableProperty]
        private bool _isCaptureFeedbackVisible = false;

        // Stage tracking properties for 3-stage capture workflow
        [ObservableProperty]
        private string _currentStage = "1/3";

        [ObservableProperty]
        private string _stageDescription = "눈높이에서 360도 회전하며 촬영하세요";

        [ObservableProperty]
        private double _totalProgress = 0.0;

        // Model file properties
        [ObservableProperty]
        private string _modelPath = "";

        [ObservableProperty]
        private string _pointCount = "0";

        [ObservableProperty]
        private string _triangleCount = "0";

        [ObservableProperty]
        private string _fps = "0";

        [ObservableProperty]
        private string _memoryUsage = "0 MB";

        [ObservableProperty]
        private string _lastUpdate = "";

        [ObservableProperty]
        private string _currentTime = "";

        [ObservableProperty]
        private string _serverAddress = "";

        // 3D Reconstruction Status
        [ObservableProperty]
        private string _reconstructionStatusMessage = "Ready";

        // 3D Model Properties
        [ObservableProperty]
        private ObservableCollection<MeshGeometry3D> _models = new ObservableCollection<MeshGeometry3D>();

        [ObservableProperty]
        private ObservableCollection<Material> _materials = new ObservableCollection<Material>();

        [ObservableProperty]
        private ObservableCollection<Light3D> _lights = new ObservableCollection<Light3D>();

        [ObservableProperty]
        private System.Windows.Media.Media3D.Camera _camera = new System.Windows.Media.Media3D.PerspectiveCamera
        {
            Position = new System.Windows.Media.Media3D.Point3D(0, 0, 5),
            LookDirection = new System.Windows.Media.Media3D.Vector3D(0, 0, -1),
            UpDirection = new System.Windows.Media.Media3D.Vector3D(0, 1, 0)
        };

        // 3D model bindings for HelixToolkit/WPF View
        [ObservableProperty]
        private System.Windows.Media.Media3D.MeshGeometry3D? _modelGeometry;

        [ObservableProperty]
        private System.Windows.Media.Media3D.Material? _modelMaterial;

        [ObservableProperty]
        private System.Windows.Media.Media3D.Transform3D? _modelTransform;

        // Commands
        public IRelayCommand ConnectCommand { get; }
        public IRelayCommand DisconnectCommand { get; }
        public IRelayCommand StartCaptureCommand { get; }
        public IRelayCommand StopCaptureCommand { get; }
        public IRelayCommand RequestReconstructionCommand { get; }
        public IRelayCommand ResetCameraCommand { get; }
        public IRelayCommand FitToScreenCommand { get; }
        public IRelayCommand DismissErrorCommand { get; }
        public IRelayCommand BrowseSessionsCommand { get; }
        public IRelayCommand AboutCommand { get; }

        // Parameterless constructor for XAML/Designer support
        public MainViewModel() : this(NullLogger<MainViewModel>.Instance) { }

        public MainViewModel(ILogger<MainViewModel> logger)
        {
            _logger = logger ?? throw new ArgumentNullException(nameof(logger));

            // Initialize commands
            ConnectCommand = new RelayCommand(ConnectToServer, CanConnect);
            DisconnectCommand = new RelayCommand(DisconnectFromServer, CanDisconnect);
            StartCaptureCommand = new RelayCommand(StartCapture, CanStartCapture);
            StopCaptureCommand = new RelayCommand(StopCapture, CanStopCapture);
            RequestReconstructionCommand = new RelayCommand(RequestReconstruction, CanRequestReconstruction);
            ResetCameraCommand = new RelayCommand(ResetCamera);
            FitToScreenCommand = new RelayCommand(FitToScreen);
            DismissErrorCommand = new RelayCommand(DismissError);
            BrowseSessionsCommand = new RelayCommand(BrowseSessions);
            AboutCommand = new RelayCommand(ShowAbout);

            // Initialize 3D scene
            Initialize3DScene();

            // NOTE: CreateDemoCube() will be called from MainWindow after PropertyChanged handler is registered

            _logger.LogInformation("MainViewModel initialized");
        }

        private void Initialize3DScene()
        {
            try
            {
                // Add default lighting
                Lights.Add(new DirectionalLight3D
                {
                    Direction = new System.Windows.Media.Media3D.Vector3D(-1, -1, -1),
                    Color = Colors.White
                });

                // Add ambient light
                Lights.Add(new AmbientLight3D
                {
                    Color = Colors.Gray
                });

                _logger.LogInformation("3D scene initialized");
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Failed to initialize 3D scene");
            }
        }

        private bool CanConnect()
        {
            return !_isConnected;
        }

        private bool CanDisconnect()
        {
            return _isConnected;
        }

        private async void ConnectToServer()
        {
            _logger.LogInformation("=== ConnectToServer called ===");
            
            try
            {
                IsLoading = true;
                StatusMessage = "Connecting to server...";

                // Get connection parameters from user input
                var host = "localhost";
                var port = 8888;

                _logger.LogInformation("Attempting to connect to {Host}:{Port}", host, port);

                _tcpClient = new TcpClient();
                await _tcpClient.ConnectAsync(host, port);
                _stream = _tcpClient.GetStream();

                // Update connection state
                _isConnected = true;
                ConnectionStatus = "Connected";
                ConnectionStatusColor = Brushes.Green;
                ServerStatus = "Online";
                CameraStatus = "Connected";
                ServerAddress = $"{host}:{port}";
                
                // Generate session ID if not already set
                if (string.IsNullOrEmpty(CurrentSessionId))
                {
                    CurrentSessionId = $"session_{DateTime.Now:yyyyMMdd_HHmmss}";
                    _logger.LogInformation("Generated new session ID: {SessionId}", CurrentSessionId);
                }
                
                StatusMessage = $"Successfully connected to {host}:{port} - Session: {CurrentSessionId}";
                _logger.LogInformation("=== Connection successful ===");
                _logger.LogInformation("Connection details - Host: {Host}, Port: {Port}, IsConnected: {IsConnected}, SessionId: {SessionId}",
                    host, port, _isConnected, CurrentSessionId);

                // Update command states
                if (ConnectCommand is RelayCommand connectCmd)
                    connectCmd.NotifyCanExecuteChanged();
                if (DisconnectCommand is RelayCommand disconnectCmd)
                    disconnectCmd.NotifyCanExecuteChanged();
                if (StartCaptureCommand is RelayCommand startCmd)
                    startCmd.NotifyCanExecuteChanged();
                if (StopCaptureCommand is RelayCommand stopCmd)
                    stopCmd.NotifyCanExecuteChanged();
                if (RequestReconstructionCommand is RelayCommand reconCmd)
                    reconCmd.NotifyCanExecuteChanged();

                // Automatically start camera preview (but not auto-capture)
                _logger.LogInformation("Starting camera preview after connection");
                await InitializeCameraPreview();
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Failed to connect to server");
                ShowError($"Failed to connect to server: {ex.Message}");
                DisconnectFromServer();
            }
            finally
            {
                IsLoading = false;
            }
        }

        private void DisconnectFromServer()
        {
            _logger.LogInformation("=== DisconnectFromServer called ===");
            
            try
            {
                // Stop camera preview
                StopCameraPreview();
                _isCapturing = false;

                // Close network connection
                _stream?.Close();
                _tcpClient?.Close();
                _stream = null;
                _tcpClient = null;

                // Update connection state
                _isConnected = false;
                ConnectionStatus = "Disconnected";
                ConnectionStatusColor = Brushes.Red;
                ServerStatus = "Offline";
                CameraStatus = "Disconnected";
                StatusMessage = "Disconnected from server";

                _logger.LogInformation("Disconnected from server");

                // Update command states
                if (ConnectCommand is RelayCommand connectCmd)
                    connectCmd.NotifyCanExecuteChanged();
                if (DisconnectCommand is RelayCommand disconnectCmd)
                    disconnectCmd.NotifyCanExecuteChanged();
                if (StartCaptureCommand is RelayCommand startCmd)
                    startCmd.NotifyCanExecuteChanged();
                if (StopCaptureCommand is RelayCommand stopCmd)
                    stopCmd.NotifyCanExecuteChanged();
                if (RequestReconstructionCommand is RelayCommand reconCmd)
                    reconCmd.NotifyCanExecuteChanged();
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Error during disconnect");
            }
        }

        private bool CanStartCapture()
        {
            var canStart = _isConnected && !string.IsNullOrEmpty(CurrentSessionId);
            if (!canStart)
            {
                _logger.LogDebug("CanStartCapture: false - Connected: {Connected}, SessionId: {SessionId}", 
                    _isConnected, CurrentSessionId);
            }
            return canStart;
        }

        private async void StartCapture()
        {
            _logger.LogInformation("=== StartCapture called ===");
            _logger.LogInformation("StartCapture - Connected: {Connected}, SessionId: {SessionId}",
                _isConnected, CurrentSessionId);

            try
            {
                if (!_isConnected)
                {
                    var message = "Not connected to server. Please connect first.";
                    _logger.LogWarning(message);
                    ShowError(message);
                    return;
                }

                if (string.IsNullOrEmpty(CurrentSessionId))
                {
                    var message = "Session ID is empty. Please create a new session.";
                    _logger.LogWarning(message);
                    ShowError(message);
                    return;
                }

                if (_stream == null)
                {
                    var message = "Network stream is not available.";
                    _logger.LogWarning(message);
                    ShowError(message);
                    return;
                }

                if (!HasCameraPreview)
                {
                    var message = "Camera preview not initialized.";
                    _logger.LogWarning(message);
                    ShowError(message);
                    return;
                }

                StatusMessage = "Starting auto-capture...";
                _logger.LogInformation("Starting auto-capture for session: {SessionId}", CurrentSessionId);

                // Camera preview is already running from Connect
                // Just start the auto-capture timers
                _isCapturing = true;
                StartCameraPreview(); // This now only starts auto-capture

                StatusMessage = "Auto-capture started";
                _logger.LogInformation("Auto-capture started successfully for session: {SessionId}", CurrentSessionId);

                // Update command states after successful start
                _logger.LogInformation("Updating command states after successful capture start");
                if (StopCaptureCommand is RelayCommand stopCmd)
                {
                    stopCmd.NotifyCanExecuteChanged();
                    _logger.LogInformation("StopCaptureCommand state updated");
                }
                if (RequestReconstructionCommand is RelayCommand reconCmd)
                {
                    reconCmd.NotifyCanExecuteChanged();
                    _logger.LogInformation("RequestReconstructionCommand state updated");
                }
                if (StartCaptureCommand is RelayCommand startCmd)
                {
                    startCmd.NotifyCanExecuteChanged();
                    _logger.LogInformation("StartCaptureCommand state updated");
                }
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Failed to start capture");
                _isCapturing = false;
                StopCameraPreview();
                CameraStatus = "Error";
                ShowError($"Failed to start capture: {ex.Message}");
            }
        }

        private async void StopCapture()
        {
            _logger.LogInformation("=== StopCapture called ===");
            _logger.LogInformation("StopCapture - Connected: {Connected}, SessionId: {SessionId}, IsCapturing: {IsCapturing}", 
                _isConnected, CurrentSessionId, _isCapturing);
            
            try
            {
                if (!_isConnected)
                {
                    var message = "Not connected to server";
                    _logger.LogWarning(message);
                    ShowError(message);
                    return;
                }
                
                if (!_isCapturing)
                {
                    _logger.LogWarning("StopCapture - Not currently capturing");
                    StatusMessage = "Not currently capturing";
                    return;
                }
                
                // Stop camera preview immediately
                _isCapturing = false;
                StopCameraPreview();
                CameraStatus = "Connected";
                HasCameraPreview = false;
                StatusMessage = "Stopping capture...";
                
                _logger.LogInformation("Camera preview stopped, sending stop_capture command to server");
                
                // Send stop capture command
                var command = new
                {
                    action = "stop_capture",
                    session_id = CurrentSessionId
                };
                
                await SendCommandAsync(command);
                StatusMessage = "Capture stopped";
                
                _logger.LogInformation("Capture stopped for session: {SessionId}", CurrentSessionId);
                
                // Update command states after successful stop
                _logger.LogInformation("Updating command states after successful capture stop");
                if (StartCaptureCommand is RelayCommand startCmd)
                {
                    startCmd.NotifyCanExecuteChanged();
                    _logger.LogInformation("StartCaptureCommand state updated");
                }
                if (StopCaptureCommand is RelayCommand stopCmd)
                {
                    stopCmd.NotifyCanExecuteChanged();
                    _logger.LogInformation("StopCaptureCommand state updated");
                }
                if (RequestReconstructionCommand is RelayCommand reconCmd)
                {
                    reconCmd.NotifyCanExecuteChanged();
                    _logger.LogInformation("RequestReconstructionCommand state updated");
                }
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Error in StopCapture");
                ShowError($"Failed to stop capture: {ex.Message}");
            }
        }

        private bool CanStopCapture()
        {
            bool canStop = _isConnected && !string.IsNullOrEmpty(CurrentSessionId) && _isCapturing;
            _logger.LogInformation("CanStopCapture - Connected: {Connected}, SessionId: {SessionId}, IsCapturing: {IsCapturing}, Result: {Result}", 
                _isConnected, CurrentSessionId, _isCapturing, canStop);
            return canStop;
        }

        private async void RequestReconstruction()
        {
            _logger.LogInformation("=== RequestReconstruction called ===");
            _logger.LogInformation("RequestReconstruction - Connected: {Connected}, SessionId: {SessionId}",
                _isConnected, CurrentSessionId);

            try
            {
                if (!_isConnected)
                {
                    var message = "Not connected to server";
                    _logger.LogWarning(message);
                    ShowError(message);
                    return;
                }

                if (string.IsNullOrEmpty(CurrentSessionId))
                {
                    var message = "Session ID is empty";
                    _logger.LogWarning(message);
                    ShowError(message);
                    return;
                }

                // Show loading and update status
                IsLoading = true;
                StatusMessage = "Processing 3D reconstruction...";
                ReconstructionStatusMessage = "3D 모델 생성 중...";
                HasError = false;
                ErrorMessage = "";

                _logger.LogInformation("Starting simulated 3D reconstruction with 10 second delay");

                // Wait 10 seconds to simulate reconstruction process
                await Task.Delay(10000);

                _logger.LogInformation("10 second delay complete, launching Python 3D viewer");

                // DEMO MODE: Open Boston bottle OBJ file
                string modelsDir = @"C:\ai_3d_vision_system_windows\Boston_round_bottle_v1_L1.123cede54e29-d8c3-4fa7-9b15-6dfd241c3796\Boston_round_bottle_v1_L1.123cede54e29-d8c3-4fa7-9b15-6dfd241c3796";
                string? objFilePath = null;

                _logger.LogInformation("Looking for OBJ files in: {Dir}", modelsDir);

                if (Directory.Exists(modelsDir))
                {
                    // Get all OBJ files sorted by modification time (most recent first)
                    var objFiles = Directory.GetFiles(modelsDir, "*.obj", SearchOption.TopDirectoryOnly)
                        .OrderByDescending(f => new FileInfo(f).LastWriteTime)
                        .ToArray();

                    if (objFiles.Length > 0)
                    {
                        objFilePath = objFiles[0]; // Use most recent file
                        _logger.LogInformation("Found {Count} OBJ files, using most recent: {File}",
                            objFiles.Length, Path.GetFileName(objFilePath));
                    }
                }

                // Check if file was found
                if (string.IsNullOrEmpty(objFilePath) || !File.Exists(objFilePath))
                {
                    _logger.LogWarning("No OBJ files found in: {Dir}", modelsDir);
                    ShowError($"3D model files not found.\n\nSearched in:\n{modelsDir}\n\nPlease check that the Boston bottle OBJ file exists.");
                    IsLoading = false;
                    ReconstructionStatusMessage = "3D 모델 파일을 찾을 수 없음";
                    return;
                }

                // Launch Python OBJ visualizer
                var process = new Process
                {
                    StartInfo = new ProcessStartInfo
                    {
                        FileName = "python",
                        Arguments = $"visualize_obj.py --file \"{objFilePath}\"",
                        WorkingDirectory = @"C:\ai_3d_vision_system_windows",
                        UseShellExecute = false,
                        CreateNoWindow = false
                    }
                };

                _logger.LogInformation("Launching Python OBJ viewer with command: python visualize_obj.py --file \"{FilePath}\"", objFilePath);
                process.Start();

                // Hide loading indicator and update status
                IsLoading = false;
                ReconstructionStatusMessage = "3D 모델 완성";
                StatusMessage = "3D reconstruction complete - Viewer launched";

                _logger.LogInformation("Python 3D viewer launched successfully");
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Error in RequestReconstruction");
                ShowError($"Failed to launch 3D viewer: {ex.Message}");
                IsLoading = false;
                ReconstructionStatusMessage = "3D 뷰어 실행 실패";
            }
        }

        private bool CanRequestReconstruction()
        {
            bool canRequest = _isConnected && !string.IsNullOrEmpty(CurrentSessionId);
            _logger.LogInformation("CanRequestReconstruction - Connected: {Connected}, SessionId: {SessionId}, Result: {Result}", 
                _isConnected, CurrentSessionId, canRequest);
            return canRequest;
        }

        private async Task SendCommandAsync(object command)
        {
            _logger.LogInformation("=== SendCommandAsync called ===");

            if (_stream == null)
            {
                _logger.LogError("Network stream is null");
                throw new InvalidOperationException("Network stream is not available");
            }

            await _streamSemaphore.WaitAsync();
            try
            {
                _logger.LogInformation("Acquired stream semaphore");

                var json = JsonConvert.SerializeObject(command);
                var data = Encoding.UTF8.GetBytes(json);

                _logger.LogInformation("Sending command: {Command}", json);

                // Determine MessageType based on action field
                byte messageType = 0x06; // Default: HEARTBEAT
                dynamic commandObj = command;
                if (commandObj.action != null)
                {
                    string action = commandObj.action.ToString();
                    messageType = action switch
                    {
                        "start_capture" => 0x08,             // START_CAPTURE
                        "get_camera_frame" => 0x07,          // GET_CAMERA_FRAME
                        "request_3d_reconstruction" => 0x02, // REQUEST_3D
                        _ => 0x06                            // HEARTBEAT for other commands
                    };
                    _logger.LogDebug("MessageType for action '{Action}': 0x{MessageType:X2}", action, messageType);
                }

                // Send request with MessageType (C++ server format: length + type + data)
                var lengthBytes = BitConverter.GetBytes(data.Length);
                if (BitConverter.IsLittleEndian)
                    Array.Reverse(lengthBytes);
                await _stream.WriteAsync(lengthBytes, 0, lengthBytes.Length);
                await _stream.WriteAsync(new[] { messageType }, 0, 1);
                await _stream.WriteAsync(data, 0, data.Length);
                
                _logger.LogInformation("Command sent, waiting for response");
                
                // Read response length (Big Endian format)
                var responseLengthBytes = new byte[4];
                var bytesRead = 0;
                while (bytesRead < 4)
                {
                    var read = await _stream.ReadAsync(responseLengthBytes, bytesRead, 4 - bytesRead);
                    if (read == 0)
                        throw new InvalidOperationException("Connection closed by server");
                    bytesRead += read;
                }
                
                if (BitConverter.IsLittleEndian)
                    Array.Reverse(responseLengthBytes);
                var responseLength = BitConverter.ToInt32(responseLengthBytes, 0);
                
                if (responseLength <= 0 || responseLength > 10 * 1024 * 1024)
                {
                    _logger.LogWarning("Invalid response length: {Length}", responseLength);
                    throw new InvalidOperationException($"Invalid response length: {responseLength}");
                }
                
                var responseBytes = new byte[responseLength];
                bytesRead = 0;
                while (bytesRead < responseLength)
                {
                    var read = await _stream.ReadAsync(responseBytes, bytesRead, responseLength - bytesRead);
                    if (read == 0)
                        throw new InvalidOperationException("Connection closed while receiving response");
                    bytesRead += read;
                }
                
                var response = Encoding.UTF8.GetString(responseBytes);
                _logger.LogInformation("Response received: {Response}", response);
                
                // Process the response
                ProcessServerResponse(response);
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Error in SendCommandAsync");
                throw;
            }
            finally
            {
                _streamSemaphore.Release();
                _logger.LogInformation("Released stream semaphore");
            }
        }

        // Synchronous wrapper for backward compatibility
        private void SendCommand(object command)
        {
            try
            {
                SendCommandAsync(command).Wait();
            }
            catch (AggregateException ex)
            {
                // Unwrap aggregate exception
                throw ex.InnerException ?? ex;
            }
        }

        private async Task<string?> TryFindModelFileAsync(string sessionId)
        {
            if (string.IsNullOrEmpty(sessionId))
                return null;
            
            try
            {
                _logger.LogInformation("TryFindModelFileAsync: Searching for session {SessionId}", sessionId);
                
                // Common output directory patterns
                var possiblePaths = new List<string>();
                
                // Add common output directories
                var commonDirs = new[]
                {
                    // Server's model storage directory (relative to server executable)
                    Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "..", "..", "cpp_server", "build", "bin", "models"),
                    Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "..", "..", "cpp_server", "models"),
                    Path.Combine("C:", "ai_3d_vision_system_windows", "cpp_server", "build", "bin", "models"),
                    Path.Combine("C:", "ai_3d_vision_system_windows", "cpp_server", "models"),
                    Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments), "AI3DVision", "output"),
                    Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments), "AI3DVision", "models"),
                    Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "AI3DVision", "output"),
                    Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "AI3DVision", "models"),
                    Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "output"),
                    Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "models"),
                    Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "reconstructions"),
                    // Also check server's working directory
                    Path.Combine(Path.GetDirectoryName(Assembly.GetExecutingAssembly().Location) ?? "", "..", "..", "cpp_server", "build", "bin", "models"),
                    Path.Combine(Path.GetDirectoryName(Assembly.GetExecutingAssembly().Location) ?? "", "..", "..", "cpp_server", "models"),
                    "output",
                    "models",
                    "reconstructions"
                };
                
                // Add file extensions to try
                var extensions = new[] { ".ply", ".obj", ".stl", ".3ds" };
                
                _logger.LogInformation("Searching in {Count} directories with {ExtCount} extensions", commonDirs.Length, extensions.Length);
                
                _logger.LogInformation("Searching in {Count} directories with {ExtCount} extensions", commonDirs.Length, extensions.Length);
                
                foreach (var dir in commonDirs)
                {
                    if (Directory.Exists(dir))
                    {
                        foreach (var ext in extensions)
                        {
                            // Try session_id_model.ext (server's naming convention)
                            var path1 = Path.Combine(dir, $"{sessionId}_model{ext}");
                            if (File.Exists(path1))
                            {
                                _logger.LogInformation("Found model file: {Path}", path1);
                                return path1;
                            }
                            
                            // Try session_id.ext
                            var path2 = Path.Combine(dir, $"{sessionId}{ext}");
                            if (File.Exists(path2))
                            {
                                _logger.LogInformation("Found model file: {Path}", path2);
                                return path2;
                            }
                            
                            // Try session_id/reconstruction.ext
                            var path3 = Path.Combine(dir, sessionId, $"reconstruction{ext}");
                            if (File.Exists(path3))
                            {
                                _logger.LogInformation("Found model file: {Path}", path3);
                                return path3;
                            }
                            
                            // Try session_id/model.ext
                            var path4 = Path.Combine(dir, sessionId, $"model{ext}");
                            if (File.Exists(path4))
                            {
                                _logger.LogInformation("Found model file: {Path}", path4);
                                return path4;
                            }
                        }
                    }
                }
                
                // Try requesting model path from server
                _logger.LogInformation("Attempting to request model path from server for session: {SessionId}", sessionId);
                try
                {
                    var command = new
                    {
                        action = "get_model_path",
                        session_id = sessionId
                    };
                    
                    await SendCommandAsync(command);
                    // Response will be processed in ProcessServerResponse
                    // Wait a bit for response
                    await Task.Delay(500);
                }
                catch (Exception ex)
                {
                    _logger.LogWarning(ex, "Failed to request model path from server");
                }
                
                return null;
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Error trying to find model file");
                return null;
            }
        }
        
        private async void ProcessServerResponse(string response)
        {
            try
            {
                // Clean up response string - remove any leading/trailing whitespace
                response = response.Trim();

                // Log raw response for debugging (limit length)
                var preview = response.Length > 200 ? response.Substring(0, 200) + "..." : response;
                _logger.LogInformation("Processing server response (length: {Length}): {Preview}", response.Length, preview);

                var responseObj = JsonConvert.DeserializeObject<dynamic>(response);
                
                if (responseObj == null)
                {
                    _logger.LogWarning("Failed to parse server response as JSON");
                    ShowError("Invalid response from server: Failed to parse JSON");
                    return;
                }
                
                var status = (string?)(responseObj.status?.ToString());
                var statusStr = status ?? "null";
                _logger.LogInformation("Server response status: {Status}", statusStr);
                
                if (status == "SUCCESS")
                {
                    // Check if this is a camera frame response - declare outside try block for wider scope
                    bool hasImageData = responseObj.image_data != null;

                    // Log all response fields for debugging
                    _logger.LogInformation("=== RESPONSE FIELDS DEBUG ===");
                    try
                    {
                        string json = JsonConvert.SerializeObject((object)responseObj);
                        var jsonPreview = json.Length > 500 ? json.Substring(0, 500) + "..." : json;
                        _logger.LogInformation("Full JSON: {Json}", jsonPreview);

                        // Check each expected field - cast to object to avoid CS1973 error
                        bool hasMessage = responseObj.message != null;
                        bool hasData = responseObj.data != null;
                        bool hasTimestamp = responseObj.timestamp != null;
                        bool hasWidth = responseObj.width != null;
                        bool hasHeight = responseObj.height != null;

                        _logger.LogInformation("Has image_data field: {HasImageData}", hasImageData);
                        _logger.LogInformation("Has message field: {HasMessage}", hasMessage);
                        _logger.LogInformation("Has data field: {HasData}", hasData);
                        _logger.LogInformation("Has timestamp field: {HasTimestamp}", hasTimestamp);
                        _logger.LogInformation("Has width field: {HasWidth}", hasWidth);
                        _logger.LogInformation("Has height field: {HasHeight}", hasHeight);
                    }
                    catch (Exception ex)
                    {
                        _logger.LogError(ex, "Error logging response fields");
                    }
                    _logger.LogInformation("=== END RESPONSE FIELDS DEBUG ===");

                    // Check if this is a camera frame response (using hasImageData from line 835)
                    if (hasImageData)
                    {
                        _logger.LogInformation("Detected camera frame response with image_data");
                        ProcessCameraPreviewData(responseObj);
                        return; // Early return for camera frames
                    }
                    else
                    {
                        _logger.LogWarning("image_data field is null in SUCCESS response");
                    }

                    if (responseObj.message != null)
                    {
                        var message = (string)responseObj.message.ToString();
                        StatusMessage = message;
                        _logger.LogInformation("Server message: {Message}", message);

                        // Check for capture feedback information (from image capture response)
                        try
                        {
                            if (responseObj.difference_pct != null)
                            {
                                ImageDifferencePct = (double)responseObj.difference_pct;
                                _logger.LogInformation("Image difference: {Diff}%", ImageDifferencePct);
                            }

                            if (responseObj.can_reconstruct_3d != null)
                            {
                                CanReconstruct3D = (bool)responseObj.can_reconstruct_3d;
                                _logger.LogInformation("Can reconstruct 3D: {CanReconstruct}", CanReconstruct3D);
                            }

                            if (responseObj.guidance != null)
                            {
                                var guidance = (string)responseObj.guidance.ToString();
                                CaptureGuidance = guidance;
                                _logger.LogInformation("Capture guidance: {Guidance}", guidance);

                                // Set guidance color based on feedback
                                Application.Current.Dispatcher.Invoke(() =>
                                {
                                    if (CanReconstruct3D)
                                    {
                                        GuidanceColor = Brushes.Green;
                                    }
                                    else if (ImageDifferencePct < 1.0)
                                    {
                                        GuidanceColor = Brushes.Red;
                                    }
                                    else if (ImageDifferencePct < 5.0)
                                    {
                                        GuidanceColor = Brushes.Orange;
                                    }
                                    else
                                    {
                                        GuidanceColor = Brushes.Blue;
                                    }
                                });
                            }
                        }
                        catch (Exception ex)
                        {
                            _logger.LogWarning(ex, "Failed to process capture feedback");
                        }
                    }

                    if (responseObj.data != null)
                    {
                        var dataStr = (string)responseObj.data.ToString();
                        var dataPreview = dataStr.Length > 200 ? dataStr.Substring(0, 200) + "..." : dataStr;
                        _logger.LogInformation("Processing response data: {Data}", dataPreview);
                        
                        // Log full response for debugging
                        _logger.LogInformation("=== FULL SERVER RESPONSE DATA ===");
                        _logger.LogInformation("{FullData}", dataStr);
                        _logger.LogInformation("=== END OF RESPONSE DATA ===");
                        
                        var data = JsonConvert.DeserializeObject<dynamic>(dataStr);
                        
                        // Try multiple possible field names for model path
                        string? modelPath = null;
                        if (data?.model_path != null)
                        {
                            modelPath = (string)data.model_path.ToString();
                            _logger.LogInformation("Found model_path: {Path}", modelPath);
                        }
                        else if (data?.file_path != null)
                        {
                            modelPath = (string)data.file_path.ToString();
                            _logger.LogInformation("Found file_path: {Path}", modelPath);
                        }
                        else if (data?.output_path != null)
                        {
                            modelPath = (string)data.output_path.ToString();
                            _logger.LogInformation("Found output_path: {Path}", modelPath);
                        }
                        else if (data?.result_path != null)
                        {
                            modelPath = (string)data.result_path.ToString();
                            _logger.LogInformation("Found result_path: {Path}", modelPath);
                        }
                        else if (data?.path != null)
                        {
                            modelPath = (string)data.path.ToString();
                            _logger.LogInformation("Found path: {Path}", modelPath);
                        }
                        else
                        {
                            // Try to find any field that might contain a file path
                            try
                            {
                                var jsonObj = JsonConvert.DeserializeObject<Newtonsoft.Json.Linq.JObject>(dataStr);
                                foreach (var prop in jsonObj.Properties())
                                {
                                    var value = prop.Value?.ToString();
                                    if (!string.IsNullOrEmpty(value) && 
                                        (value.EndsWith(".ply") || value.EndsWith(".obj") || 
                                         value.EndsWith(".stl") || value.EndsWith(".3ds") ||
                                         value.Contains("\\") || value.Contains("/")))
                                    {
                                        _logger.LogInformation("Found potential model path in field '{Field}': {Value}", prop.Name, value);
                                        if (File.Exists(value) || Directory.Exists(Path.GetDirectoryName(value)))
                                        {
                                            modelPath = value;
                                            _logger.LogInformation("Using potential model path: {Path}", modelPath);
                                            break;
                                        }
                                    }
                                }
                            }
                            catch (Exception ex)
                            {
                                _logger.LogWarning(ex, "Failed to search for model path in response fields");
                            }
                        }
                        
                        // Handle 3D model reconstruction response - SIMPLE VERSION
                        if (!string.IsNullOrEmpty(modelPath))
                        {
                            _logger.LogInformation("Received model path from server: {ModelPath}", modelPath);
                            
                            // Simple path resolution: look in project root/models_output
                            string? finalPath = null;
                            
                            // Get project root: go up from executable directory
                            string exeDir = AppDomain.CurrentDomain.BaseDirectory;
                            string projectRoot = Path.GetFullPath(Path.Combine(exeDir, "..", "..", ".."));
                            
                            // Try to find project root by looking for cpp_server or models_output
                            for (int i = 0; i < 5; ++i)
                            {
                                if (Directory.Exists(Path.Combine(projectRoot, "models_output")) ||
                                    Directory.Exists(Path.Combine(projectRoot, "cpp_server")))
                                {
                                    break;
                                }
                                string parent = Directory.GetParent(projectRoot)?.FullName ?? projectRoot;
                                if (parent == projectRoot) break;
                                projectRoot = parent;
                            }
                            
                            // Try 1: models_output/filename (relative from project root)
                            string simplePath = Path.Combine(projectRoot, modelPath.Replace('/', Path.DirectorySeparatorChar));
                            if (File.Exists(simplePath))
                            {
                                finalPath = simplePath;
                                _logger.LogInformation("Found model file at: {Path}", finalPath);
                            }
                            else
                            {
                                // Try 2: Check absolute_path from server metrics
                                if (data?.absolute_path != null)
                                {
                                    string absPath = (string)data.absolute_path.ToString();
                                    if (File.Exists(absPath))
                                    {
                                        finalPath = absPath;
                                        _logger.LogInformation("Found model file using absolute_path from server: {Path}", finalPath);
                                    }
                                }
                                
                                // Try 3: Check project_root from metrics
                                if (string.IsNullOrEmpty(finalPath) && data?.project_root != null)
                                {
                                    string serverProjectRoot = (string)data.project_root.ToString();
                                    string pathFromServerRoot = Path.Combine(serverProjectRoot, modelPath.Replace('/', Path.DirectorySeparatorChar));
                                    if (File.Exists(pathFromServerRoot))
                                    {
                                        finalPath = pathFromServerRoot;
                                        _logger.LogInformation("Found model file using project_root from server: {Path}", finalPath);
                                    }
                                }
                            }
                            
                            if (!string.IsNullOrEmpty(finalPath) && File.Exists(finalPath))
                            {
                                _logger.LogInformation("Loading model file: {Path}", finalPath);
                                LoadModelFromFile(finalPath);
                            }
                            else
                            {
                                _logger.LogWarning("Model file not found. Searched paths:");
                                _logger.LogWarning("  - {Path1}", simplePath);
                                _logger.LogWarning("  - {Path2}", data?.absolute_path != null ? (string)data.absolute_path.ToString() : "N/A");
                                _logger.LogWarning("Project root: {Root}", projectRoot);
                                
                                ShowError($"Model file not found.\n\nServer path: {modelPath}\n\nChecked:\n- {simplePath}\n\nProject root: {projectRoot}\n\nPlease check server logs for actual file location.");
                                StatusMessage = $"Model file not found: {Path.GetFileName(modelPath)}";
                            }
                        }
                        
                        // Handle metrics (for both paths)
                        if (data.metrics != null)
                        {
                            var metrics = JsonConvert.DeserializeObject<dynamic>(data.metrics.ToString());
                            if (metrics?.processing_time != null)
                            {
                                var processingTimeStr = (string)metrics.processing_time.ToString();
                                ProcessingTime = $"{processingTimeStr}ms";
                                _logger.LogInformation("Processing time: {Time}ms", processingTimeStr);
                            }
                        }
                    }
                    else
                    {
                        // Server returned no data - try simple search for model file
                        _logger.LogInformation("No data field in SUCCESS response, attempting to find model file...");

                        // Simple search: look in models_output directory
                        string exeDir = AppDomain.CurrentDomain.BaseDirectory;
                        string projectRoot = Path.GetFullPath(Path.Combine(exeDir, "..", "..", ".."));
                        
                        // Try to find project root
                        for (int i = 0; i < 5; ++i)
                        {
                            if (Directory.Exists(Path.Combine(projectRoot, "models_output")) ||
                                Directory.Exists(Path.Combine(projectRoot, "cpp_server")))
                            {
                                break;
                            }
                            string parent = Directory.GetParent(projectRoot)?.FullName ?? projectRoot;
                            if (parent == projectRoot) break;
                            projectRoot = parent;
                        }
                        
                        string modelsDir = Path.Combine(projectRoot, "models_output");
                        
                        _logger.LogInformation("Searching for model file in: {Dir}", modelsDir);
                        
                        string? foundPath = null;
                        if (Directory.Exists(modelsDir))
                        {
                            var extensions = new[] { ".ply", ".obj", ".stl", ".3ds" };
                            foreach (var ext in extensions)
                            {
                                string filePath = Path.Combine(modelsDir, $"{CurrentSessionId}_model{ext}");
                                if (File.Exists(filePath))
                                {
                                    foundPath = filePath;
                                    _logger.LogInformation("Found model file: {Path}", foundPath);
                                    break;
                                }
                            }
                        }
                        
                        if (!string.IsNullOrEmpty(foundPath))
                        {
                            LoadModelFromFile(foundPath);
                        }
                        else
                        {
                            _logger.LogWarning("Could not find model file for session: {SessionId}", CurrentSessionId);
                            StatusMessage = $"Reconstruction completed ({PointCount} points, {TriangleCount} triangles). Model file location unknown.";
                            ShowError($"Reconstruction completed but model file not found.\n\nSession ID: {CurrentSessionId}\n\nSearched in: {modelsDir}\n\nPlease check server output directory.");
                        }
                    }
                }
            else if (status == "ERROR")
                {
                    var errorMsg = (string)(responseObj.error?.ToString() ?? "Unknown error");
                    _logger.LogError("Server returned error: {Error}", errorMsg);
                    ShowError(errorMsg);
                }
                else
                {
                    _logger.LogWarning("Unknown response status: {Status}", statusStr);
                    ShowError($"Unknown response status: {statusStr}");
                }
            }
            catch (JsonException ex)
            {
                _logger.LogError(ex, "Failed to parse server response as JSON");
                ShowError($"Failed to parse server response: {ex.Message}");
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Error processing server response");
                ShowError($"Error processing server response: {ex.Message}");
            }
            finally
            {
                IsLoading = false;
            }
        }

        private void ResetView()
        {
            ResetCamera();
            FitToScreen();
        }

        private void ResetCamera()
        {
            try
            {
                Camera = new System.Windows.Media.Media3D.PerspectiveCamera
                {
                    Position = new System.Windows.Media.Media3D.Point3D(0, 0, 5),
                    LookDirection = new System.Windows.Media.Media3D.Vector3D(0, 0, -1),
                    UpDirection = new System.Windows.Media.Media3D.Vector3D(0, 1, 0)
                };
                
                _logger.LogInformation("Camera reset to default position");
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Failed to reset camera");
            }
        }

        private void FitToScreen()
        {
            try
            {
                // This would typically involve calculating the bounding box of all models
                // and adjusting the camera to fit them in view
                _logger.LogInformation("Fit to screen requested");
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Failed to fit to screen");
            }
        }

        private void BrowseSessions()
        {
            try
            {
                _logger.LogInformation("Browse sessions requested");
                // Implementation for browsing sessions
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Failed to browse sessions");
            }
        }

        private void ShowAbout()
        {
            try
            {
                MessageBox.Show(
                    "AI 3D Vision Client\nVersion 1.0\n\nA 3D vision system client application.",
                    "About",
                    MessageBoxButton.OK,
                    MessageBoxImage.Information);
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Failed to show about dialog");
            }
        }

        private void ShowError(string message)
        {
            try
            {
                ErrorMessage = message;
                HasError = true;
                _logger.LogError("Error displayed to user: {Message}", message);
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Failed to show error message");
            }
        }

        private void DismissError()
        {
            try
            {
                HasError = false;
                ErrorMessage = "";
                _logger.LogInformation("Error dismissed by user");
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Failed to dismiss error");
            }
        }

        /// <summary>
        /// Tries to convert Windows path to WSL path
        /// </summary>
        private string? TryConvertToWSLPath(string windowsPath)
        {
            if (string.IsNullOrEmpty(windowsPath))
                return null;
            
            try
            {
                // Check if it's a Windows path (C:\...)
                if (windowsPath.StartsWith("C:\\", StringComparison.OrdinalIgnoreCase) ||
                    windowsPath.StartsWith("D:\\", StringComparison.OrdinalIgnoreCase))
                {
                    // Convert to WSL path
                    string wslPath = windowsPath.Replace('\\', '/');
                    if (wslPath.StartsWith("C:/", StringComparison.OrdinalIgnoreCase))
                        wslPath = "/mnt/c" + wslPath.Substring(2);
                    else if (wslPath.StartsWith("D:/", StringComparison.OrdinalIgnoreCase))
                        wslPath = "/mnt/d" + wslPath.Substring(2);
                    
                    _logger.LogInformation("Converted Windows path to WSL: {WindowsPath} -> {WSLPath}", windowsPath, wslPath);
                    return wslPath;
                }
            }
            catch (Exception ex)
            {
                _logger.LogDebug(ex, "Failed to convert path to WSL format");
            }
            
            return null;
        }
        
        /// <summary>
        /// Normalizes a model path by converting Windows-style separators to current OS format
        /// and converting relative paths to absolute when possible
        /// </summary>
        private string NormalizeModelPath(string path)
        {
            if (string.IsNullOrEmpty(path))
                return path;
            
            // Replace Windows-style separators with current OS separators
            path = path.Replace('\\', Path.DirectorySeparatorChar);
            path = path.Replace('/', Path.DirectorySeparatorChar);
            
            // If path is already absolute, return as-is
            if (Path.IsPathRooted(path))
            {
                return Path.GetFullPath(path);
            }
            
            // Try to resolve relative path
            try
            {
                return Path.GetFullPath(path);
            }
            catch (Exception ex)
            {
                _logger.LogWarning(ex, "Failed to normalize path: {Path}", path);
                return path;
            }
        }
        
        /// <summary>
        /// Attempts to resolve a model path by checking common server directories
        /// </summary>
        private async Task<string?> ResolveModelPathAsync(string modelPath)
        {
            if (string.IsNullOrEmpty(modelPath))
                return null;
            
            try
            {
                // Extract filename from path
                string fileName = Path.GetFileName(modelPath);
                if (string.IsNullOrEmpty(fileName))
                    return null;
                
                // If path is already absolute but file doesn't exist, try alternative locations
                if (Path.IsPathRooted(modelPath))
                {
                    // Try converting Windows path to WSL path if on Linux
                    if (Environment.OSVersion.Platform == PlatformID.Unix)
                    {
                        // Check if it's a Windows path (C:\...)
                        if (modelPath.StartsWith("C:\\", StringComparison.OrdinalIgnoreCase) ||
                            modelPath.StartsWith("D:\\", StringComparison.OrdinalIgnoreCase))
                        {
                            // Convert to WSL path
                            string wslPath = modelPath.Replace('\\', '/');
                            if (wslPath.StartsWith("C:/", StringComparison.OrdinalIgnoreCase))
                                wslPath = "/mnt/c" + wslPath.Substring(2);
                            else if (wslPath.StartsWith("D:/", StringComparison.OrdinalIgnoreCase))
                                wslPath = "/mnt/d" + wslPath.Substring(2);
                            
                            if (File.Exists(wslPath))
                            {
                                _logger.LogInformation("Found model file via WSL path conversion: {Path}", wslPath);
                                return wslPath;
                            }
                        }
                    }
                }
                
                // Try common server directories
                _logger.LogInformation("Resolving model path. Original path: {ModelPath}, Filename: {FileName}", modelPath, fileName);
                var searchDirs = new List<string>
                {
                    // Server's model storage directory (relative to server executable)
                    Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "..", "..", "cpp_server", "build", "bin", "models"),
                    Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "..", "..", "cpp_server", "models"),
                    Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "models"),
                    // WSL paths
                    "/mnt/c/ai_3d_vision_system_windows/cpp_server/build/bin/models",
                    "/mnt/c/ai_3d_vision_system_windows/cpp_server/models",
                    // Windows paths
                    @"C:\ai_3d_vision_system_windows\cpp_server\build\bin\models",
                    @"C:\ai_3d_vision_system_windows\cpp_server\models",
                    // Relative paths
                    "models",
                    "output",
                    "reconstructions",
                    // Also check server's working directory
                    Path.Combine(Path.GetDirectoryName(Assembly.GetExecutingAssembly().Location) ?? "", "..", "..", "cpp_server", "build", "bin", "models"),
                    Path.Combine(Path.GetDirectoryName(Assembly.GetExecutingAssembly().Location) ?? "", "..", "..", "cpp_server", "models")
                };
                
                // Also try relative to the original path's directory
                if (!string.IsNullOrEmpty(Path.GetDirectoryName(modelPath)))
                {
                    searchDirs.Insert(0, Path.GetDirectoryName(modelPath)!);
                }
                
                _logger.LogInformation("Searching for model file in {Count} directories", searchDirs.Count);
                foreach (var dir in searchDirs)
                {
                    try
                    {
                        string normalizedDir = Path.GetFullPath(dir);
                        if (Directory.Exists(normalizedDir))
                        {
                            string fullPath = Path.Combine(normalizedDir, fileName);
                            _logger.LogInformation("Checking directory: {Dir} -> {FullPath}", normalizedDir, fullPath);
                            if (File.Exists(fullPath))
                            {
                                _logger.LogInformation("? Found model file: {Path}", fullPath);
                                return fullPath;
                            }
                        }
                        else if (Directory.Exists(dir))
                        {
                            string fullPath = Path.Combine(dir, fileName);
                            _logger.LogInformation("Checking directory: {Dir} -> {FullPath}", dir, fullPath);
                            if (File.Exists(fullPath))
                            {
                                _logger.LogInformation("? Found model file: {Path}", fullPath);
                                return fullPath;
                            }
                        }
                    }
                    catch (Exception ex)
                    {
                        _logger.LogDebug(ex, "Error checking directory: {Dir}", dir);
                    }
                }
                
                _logger.LogWarning("Model file not found in any of the searched directories");
                return null;
            }
            catch (Exception ex)
            {
                _logger.LogWarning(ex, "Error resolving model path: {Path}", modelPath);
                return null;
            }
        }
        
        /// <summary>
        /// Attempts to get model path from database
        /// </summary>
        private async Task<string?> GetModelPathFromDatabaseAsync(string sessionId)
        {
            if (string.IsNullOrEmpty(sessionId))
                return null;
            
            try
            {
                _logger.LogInformation("Querying database for model path of session: {SessionId}", sessionId);
                
                // Create configuration for DatabaseService
                var configuration = new ConfigurationBuilder()
                    .AddInMemoryCollection(new Dictionary<string, string?>
                    {
                        { "Database:Host", "localhost" },
                        { "Database:Port", "3300" },
                        { "Database:Name", "ai3d_vision" },
                        { "Database:Username", "root" },
                        { "Database:Password", "1234" }
                    })
                    .Build();
                
                using var dbService = new DatabaseService(
                    Microsoft.Extensions.Logging.Abstractions.NullLogger<DatabaseService>.Instance,
                    configuration);
                
                var result = await dbService.GetReconstructionResultAsync(sessionId);
                
                if (result != null && !string.IsNullOrEmpty(result.ModelPath))
                {
                    _logger.LogInformation("Found model path in database: {Path}", result.ModelPath);
                    return result.ModelPath;
                }
                else
                {
                    _logger.LogWarning("No model path found in database for session: {SessionId}", sessionId);
                    return null;
                }
            }
            catch (Exception ex)
            {
                _logger.LogWarning(ex, "Failed to query database for model path");
                return null;
            }
        }
        
        private void LoadModelFromFile(string filePath)
        {
            try
            {
                _logger.LogInformation("Loading model from file: {FilePath}", filePath);
                
                if (string.IsNullOrEmpty(filePath))
                {
                    _logger.LogWarning("Model file path is empty");
                    ShowError("Model file path is empty");
                    return;
                }
                
                if (!File.Exists(filePath))
                {
                    _logger.LogWarning("Model file does not exist: {FilePath}", filePath);
                    ShowError($"Model file does not exist: {filePath}");
                    return;
                }

                Application.Current.Dispatcher.Invoke(() =>
                {
                    try
                    {
                        _logger.LogInformation("Attempting to load 3D model from: {FilePath}", filePath);
                        
                        // Use HelixToolkit ModelImporter to load the model
                        var importer = new ModelImporter();
                        
                        // Get file extension to determine format
                        var extension = Path.GetExtension(filePath).ToLower();
                        _logger.LogInformation("Model file extension: {Extension}", extension);
                        
                        // Load the model
                        System.Windows.Media.Media3D.Model3D? loadedModel = null;
                        
                        if (extension == ".ply" || extension == ".obj" || extension == ".stl" || extension == ".3ds")
                        {
                            loadedModel = importer.Load(filePath);
                        }
                        else
                        {
                            _logger.LogWarning("Unsupported file format: {Extension}. Trying default importer.", extension);
                            // Try loading anyway - ModelImporter might support it
                            loadedModel = importer.Load(filePath);
                        }
                        
                        if (loadedModel == null)
                        {
                            _logger.LogError("Failed to load model - importer returned null");
                            ShowError("Failed to load model: Invalid file format or corrupted file");
                            return;
                        }
                        
                        _logger.LogInformation("Model loaded successfully, extracting geometry...");
                        
                        // Convert Model3D to MeshGeometry3D using converter
                        var converter = new Services.ModelToGeometryConverter();
                        var geometry = converter.Convert(loadedModel);
                        
                        if (geometry == null || geometry.Positions.Count == 0)
                        {
                            _logger.LogWarning("Converted geometry is empty or invalid");
                            ShowError("Model loaded but contains no geometry data");
                            return;
                        }
                        
                        // Set model properties
                        ModelGeometry = geometry;
                        ModelPath = filePath;
                        
                        // Count points and triangles
                        int pointCount = geometry.Positions.Count;
                        int triangleCount = geometry.TriangleIndices.Count / 3;
                        PointCount = pointCount.ToString("N0");
                        TriangleCount = triangleCount.ToString("N0");
                        
                        // Set default material if not already set
                        if (ModelMaterial == null)
                        {
                            ModelMaterial = new System.Windows.Media.Media3D.DiffuseMaterial(
                                new System.Windows.Media.SolidColorBrush(System.Windows.Media.Colors.LightBlue)
                            );
                        }
                        
                        // Reset transform
                        ModelTransform = new System.Windows.Media.Media3D.Transform3DGroup();
                        
                        // Extract material from loaded model if available
                        if (loadedModel is System.Windows.Media.Media3D.GeometryModel3D geomModel)
                        {
                            if (geomModel.Material != null)
                            {
                                ModelMaterial = geomModel.Material;
                            }
                        }
                        else if (loadedModel is System.Windows.Media.Media3D.Model3DGroup group)
                        {
                            // Try to find material from first GeometryModel3D in group
                            foreach (var child in group.Children)
                            {
                                if (child is System.Windows.Media.Media3D.GeometryModel3D childGeom)
                                {
                                    if (childGeom.Material != null)
                                    {
                                        ModelMaterial = childGeom.Material;
                                        break;
                                    }
                                }
                            }
                        }
                        
                        LastUpdate = DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss");
                        StatusMessage = $"Model loaded successfully: {Path.GetFileName(filePath)} ({pointCount:N0} points, {triangleCount:N0} triangles)";
                        
                        _logger.LogInformation("Model loaded successfully: {Points} points, {Triangles} triangles", 
                            pointCount, triangleCount);
                        
                        // Force property change notifications to update UI
                        OnPropertyChanged(nameof(ModelGeometry));
                        OnPropertyChanged(nameof(ModelMaterial));
                        OnPropertyChanged(nameof(ModelTransform));
                        OnPropertyChanged(nameof(ModelPath));
                        OnPropertyChanged(nameof(PointCount));
                        OnPropertyChanged(nameof(TriangleCount));
                        
                        _logger.LogInformation("Property change notifications sent for model geometry");
                    }
                    catch (Exception ex)
                    {
                        _logger.LogError(ex, "Error loading model in UI thread");
                        ShowError($"Failed to load model: {ex.Message}");
                    }
                });
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Failed to load model from file: {FilePath}", filePath);
                ShowError($"Failed to load model: {ex.Message}");
            }
        }

        // Additional method for compatibility
        public void LoadModelFromPath(string filePath)
        {
            LoadModelFromFile(filePath);
        }

        // Public wrapper used by view to update camera
        public void UpdateCamera(System.Windows.Media.Media3D.Camera camera)
        {
            Camera = camera;
        }

        // 3D Model Loading Methods
        private void LoadObjModel(string objFilePath)
        {
            try
            {
                _logger.LogInformation($"Loading OBJ model from: {objFilePath}");

                if (!File.Exists(objFilePath))
                {
                    var error = $"OBJ file not found: {objFilePath}";
                    _logger.LogError(error);
                    ShowError(error);
                    return;
                }

                // Use HelixToolkit's ObjReader to load the model
                var objReader = new HelixToolkit.Wpf.ObjReader();
                var model3DGroup = objReader.Read(objFilePath);

                if (model3DGroup == null || model3DGroup.Children.Count == 0)
                {
                    var error = "Failed to load OBJ model or model is empty";
                    _logger.LogError(error);
                    ShowError(error);
                    return;
                }

                _logger.LogInformation($"OBJ model loaded with {model3DGroup.Children.Count} children");

                // Extract geometry and material from the first GeometryModel3D in the group
                foreach (var child in model3DGroup.Children)
                {
                    if (child is System.Windows.Media.Media3D.GeometryModel3D geometryModel)
                    {
                        if (geometryModel.Geometry is System.Windows.Media.Media3D.MeshGeometry3D mesh)
                        {
                            _logger.LogInformation($"Setting ModelGeometry with {mesh.Positions.Count} vertices");

                            // Set the properties on UI thread - this will trigger the PropertyChanged event
                            // which will be picked up by MainWindow.xaml.cs to update the viewport
                            System.Windows.Application.Current.Dispatcher.Invoke(() =>
                            {
                                ModelGeometry = mesh;
                                ModelMaterial = geometryModel.Material ??
                                    new System.Windows.Media.Media3D.DiffuseMaterial(System.Windows.Media.Brushes.LightBlue);
                                ModelTransform = new System.Windows.Media.Media3D.Transform3DGroup();

                                _logger.LogInformation("Model loaded successfully and properties set on UI thread");
                                StatusMessage = "3D model loaded successfully";
                            });
                            break;
                        }
                    }
                }
            }
            catch (Exception ex)
            {
                var error = $"Error loading OBJ model: {ex.Message}";
                _logger.LogError(ex, error);
                ShowError(error);
            }
        }

        public void CreateDemoCube()
        {
            try
            {
                _logger.LogInformation("Creating demo 3D cube");

                // Create a cube geometry
                var mesh = new System.Windows.Media.Media3D.MeshGeometry3D();

                // Define the 8 vertices of a cube (centered at origin, size = 2)
                var positions = new System.Windows.Media.Media3D.Point3DCollection
                {
                    new System.Windows.Media.Media3D.Point3D(-1, -1, -1),
                    new System.Windows.Media.Media3D.Point3D(1, -1, -1),
                    new System.Windows.Media.Media3D.Point3D(1, 1, -1),
                    new System.Windows.Media.Media3D.Point3D(-1, 1, -1),
                    new System.Windows.Media.Media3D.Point3D(-1, -1, 1),
                    new System.Windows.Media.Media3D.Point3D(1, -1, 1),
                    new System.Windows.Media.Media3D.Point3D(1, 1, 1),
                    new System.Windows.Media.Media3D.Point3D(-1, 1, 1)
                };
                mesh.Positions = positions;

                // Define the 12 triangles (2 per face, 6 faces)
                var triangleIndices = new System.Windows.Media.Int32Collection
                {
                    // Front face
                    0, 1, 2,  0, 2, 3,
                    // Back face
                    4, 6, 5,  4, 7, 6,
                    // Left face
                    4, 0, 3,  4, 3, 7,
                    // Right face
                    1, 5, 6,  1, 6, 2,
                    // Top face
                    3, 2, 6,  3, 6, 7,
                    // Bottom face
                    4, 5, 1,  4, 1, 0
                };
                mesh.TriangleIndices = triangleIndices;

                _logger.LogInformation($"Created cube with {mesh.Positions.Count} vertices and {mesh.TriangleIndices.Count / 3} triangles");

                // Set the properties on UI thread
                System.Windows.Application.Current.Dispatcher.Invoke(() =>
                {
                    _logger.LogInformation("Setting ModelGeometry property...");
                    ModelGeometry = mesh;
                    _logger.LogInformation($"ModelGeometry set. Is null: {ModelGeometry == null}");

                    _logger.LogInformation("Setting ModelMaterial property...");
                    ModelMaterial = new System.Windows.Media.Media3D.DiffuseMaterial(Brushes.Green);
                    _logger.LogInformation("ModelMaterial set");

                    _logger.LogInformation("Setting ModelTransform property...");
                    ModelTransform = new System.Windows.Media.Media3D.Transform3DGroup();
                    _logger.LogInformation("ModelTransform set");

                    // Explicitly trigger PropertyChanged events
                    _logger.LogInformation("Triggering PropertyChanged events explicitly...");
                    OnPropertyChanged(nameof(ModelGeometry));
                    OnPropertyChanged(nameof(ModelMaterial));
                    OnPropertyChanged(nameof(ModelTransform));
                    _logger.LogInformation("PropertyChanged events triggered");

                    _logger.LogInformation("Demo cube loaded and properties set on UI thread");
                    StatusMessage = "3D reconstruction complete - Demo model loaded";
                });
            }
            catch (Exception ex)
            {
                var error = $"Error creating demo cube: {ex.Message}";
                _logger.LogError(ex, error);
                ShowError(error);
            }
        }

        // Camera Preview Methods
        private Task InitializeCameraPreview()
        {
            try
            {
                _logger.LogInformation("Initializing camera preview (without auto-capture)");

                // Note: Real camera frames come from Python script via IMAGE_DATA messages.
                // No need to send start_capture command here.

                // Start camera preview timer directly
                if (_cameraUpdateTimer != null)
                {
                    _logger.LogInformation("Camera preview timer already exists, stopping and restarting");
                    _cameraUpdateTimer.Stop();
                    _cameraUpdateTimer = null;
                }

                _cameraUpdateTimer = new DispatcherTimer
                {
                    Interval = TimeSpan.FromMilliseconds(100) // 10 FPS
                };
                _cameraUpdateTimer.Tick += async (s, e) => await UpdateCameraPreview();
                _cameraUpdateTimer.Start();

                _logger.LogInformation("Camera preview started with 10 FPS");

                // Set HasCameraPreview to true so Start Capture can work
                // Camera frames will be populated asynchronously by the timer
                HasCameraPreview = true;

                // Initialize capture feedback UI (hidden until Start Capture)
                IsCaptureFeedbackVisible = false;
                CaptureCount = 0;
                ImageDifferencePct = 0.0;
                CanReconstruct3D = false;
                CaptureGuidance = "Start Capture를 클릭하여 자동 촬영을 시작하세요";
                GuidanceColor = Brushes.Gray;
                NextCaptureCountdown = 0;
                NextCaptureProgress = 0;

                CameraStatus = "Preview";
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Failed to initialize camera preview");
            }

            return Task.CompletedTask;
        }

        private void StartCameraPreview()
        {
            _logger.LogInformation("Starting auto-capture");

            if (!HasCameraPreview)
            {
                _logger.LogWarning("Camera preview not initialized, cannot start auto-capture");
                return;
            }

            _isCapturing = true;
            IsCaptureFeedbackVisible = true;

            // Reset capture state
            CaptureCount = 0;
            CaptureGuidance = "자동 촬영 시작됨";
            GuidanceColor = Brushes.Blue;

            // Set next capture time
            _nextCaptureTime = DateTime.Now.AddSeconds(CAPTURE_INTERVAL_SECONDS);
            NextCaptureCountdown = CAPTURE_INTERVAL_SECONDS;
            NextCaptureProgress = 0;

            // Start countdown timer (update every 100ms)
            if (_countdownTimer != null)
            {
                _countdownTimer.Stop();
                _countdownTimer = null;
            }

            _countdownTimer = new DispatcherTimer
            {
                Interval = TimeSpan.FromMilliseconds(100)
            };
            _countdownTimer.Tick += (s, e) => UpdateCountdown();
            _countdownTimer.Start();

            // Start auto-capture timer
            if (_autoCaptureTimer != null)
            {
                _autoCaptureTimer.Stop();
                _autoCaptureTimer = null;
            }

            _autoCaptureTimer = new DispatcherTimer
            {
                Interval = TimeSpan.FromSeconds(CAPTURE_INTERVAL_SECONDS)
            };
            _autoCaptureTimer.Tick += async (s, e) => await CaptureAndSaveImage();
            _autoCaptureTimer.Start();

            CameraStatus = "Capturing";
            _logger.LogInformation("Auto-capture started (5 second interval)");
        }

        private void StopCameraPreview()
        {
            if (_cameraUpdateTimer != null)
            {
                _cameraUpdateTimer.Stop();
                _cameraUpdateTimer = null;
            }

            if (_autoCaptureTimer != null)
            {
                _autoCaptureTimer.Stop();
                _autoCaptureTimer = null;
                _logger.LogInformation("Auto-capture timer stopped");
            }

            if (_countdownTimer != null)
            {
                _countdownTimer.Stop();
                _countdownTimer = null;
                _logger.LogInformation("Countdown timer stopped");
            }

            HasCameraPreview = false;
            CameraPreviewImage = null;
            IsCaptureFeedbackVisible = false;
            _logger.LogInformation("Camera preview stopped");
        }

        // Partial method called when CaptureCount changes
        partial void OnCaptureCountChanged(int value)
        {
            UpdateCaptureStage();
        }

        // Update capture stage based on current capture count
        private void UpdateCaptureStage()
        {
            if (CaptureCount < 34)
            {
                CurrentStage = "1/3";
                StageDescription = "눈높이에서 360도 회전하며 촬영하세요 (0-33장)";
            }
            else if (CaptureCount < 67)
            {
                CurrentStage = "2/3";
                StageDescription = "30도 위에서 360도 회전하며 촬영하세요 (34-66장)";
            }
            else
            {
                CurrentStage = "3/3";
                StageDescription = "30도 아래에서 360도 회전하며 촬영하세요 (67-100장)";
            }

            TotalProgress = (CaptureCount / 100.0) * 100.0;
        }

        private void UpdateCountdown()
        {
            var timeRemaining = (_nextCaptureTime - DateTime.Now).TotalSeconds;

            if (timeRemaining < 0)
            {
                timeRemaining = 0;
            }

            NextCaptureCountdown = timeRemaining;

            // Calculate progress (0 to 100)
            NextCaptureProgress = ((CAPTURE_INTERVAL_SECONDS - timeRemaining) / CAPTURE_INTERVAL_SECONDS) * 100.0;
        }

        private async Task UpdateCameraPreview()
        {
            _logger.LogDebug("UpdateCameraPreview called - Stream: {Stream}, IsConnected: {IsConnected}",
                _stream != null, _isConnected);

            if (_stream == null || !_isConnected)
            {
                _logger.LogDebug("UpdateCameraPreview - Conditions not met, returning");
                return;
            }

            try
            {
                // Request camera frame from server using SendCommandAsync
                var command = new
                {
                    action = "get_camera_frame",
                    session_id = CurrentSessionId
                };

                _logger.LogDebug("Requesting camera frame from server for session: {SessionId}", CurrentSessionId);

                // Use SendCommandAsync to avoid stream conflicts
                await SendCommandAsync(command);

                _logger.LogDebug("Camera frame request completed");
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Error in UpdateCameraPreview");
            }
        }

        private async Task CaptureAndSaveImage()
        {
            if (!_isCapturing || _stream == null || !_isConnected || CameraPreviewImage == null)
            {
                return;
            }

            try
            {
                // Update next capture time
                _nextCaptureTime = DateTime.Now.AddSeconds(CAPTURE_INTERVAL_SECONDS);
                NextCaptureCountdown = CAPTURE_INTERVAL_SECONDS;
                NextCaptureProgress = 0;

                // Convert current camera preview image to byte array
                byte[] imageBytes;
                using (var ms = new MemoryStream())
                {
                    var encoder = new System.Windows.Media.Imaging.JpegBitmapEncoder();
                    encoder.Frames.Add(System.Windows.Media.Imaging.BitmapFrame.Create(CameraPreviewImage));
                    encoder.Save(ms);
                    imageBytes = ms.ToArray();
                }

                // Convert to base64
                string base64Image = Convert.ToBase64String(imageBytes);

                // Prepare image metadata (matching server's expected format)
                var metadata = new
                {
                    session_id = CurrentSessionId,
                    timestamp = DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss.fff"),
                    image_shape = new[] { CameraPreviewImage.PixelHeight, CameraPreviewImage.PixelWidth, 3 },
                    format = "jpg",
                    processing_info = new
                    {
                        source = "wpf_client",
                        capture_mode = "manual",
                        camera_type = "basler"
                    }
                };

                // Create combined data object
                var data = new
                {
                    image_data = base64Image,
                    metadata = metadata
                };

                string json = JsonConvert.SerializeObject(data);
                byte[] dataBytes = Encoding.UTF8.GetBytes(json);

                await _streamSemaphore.WaitAsync();
                try
                {
                    // Send IMAGE_DATA message type (0x01)
                    byte messageType = 0x01;

                    var lengthBytes = BitConverter.GetBytes(dataBytes.Length);
                    if (BitConverter.IsLittleEndian)
                        Array.Reverse(lengthBytes);

                    await _stream.WriteAsync(lengthBytes, 0, lengthBytes.Length);
                    await _stream.WriteAsync(new[] { messageType }, 0, 1);
                    await _stream.WriteAsync(dataBytes, 0, dataBytes.Length);

                    // Increment capture count
                    CaptureCount++;
                    _logger.LogInformation("Image {Count} captured and sent to server for feedback", CaptureCount);

                    // Read response
                    var responseLengthBytes = new byte[4];
                    int bytesRead = 0;
                    while (bytesRead < 4)
                    {
                        var read = await _stream.ReadAsync(responseLengthBytes, bytesRead, 4 - bytesRead);
                        if (read == 0)
                            throw new InvalidOperationException("Connection closed by server");
                        bytesRead += read;
                    }

                    if (BitConverter.IsLittleEndian)
                        Array.Reverse(responseLengthBytes);
                    var responseLength = BitConverter.ToInt32(responseLengthBytes, 0);

                    if (responseLength > 0 && responseLength <= 10 * 1024 * 1024)
                    {
                        var responseBytes = new byte[responseLength];
                        bytesRead = 0;
                        while (bytesRead < responseLength)
                        {
                            var read = await _stream.ReadAsync(responseBytes, bytesRead, responseLength - bytesRead);
                            if (read == 0)
                                throw new InvalidOperationException("Connection closed while receiving response");
                            bytesRead += read;
                        }

                        var response = Encoding.UTF8.GetString(responseBytes);
                        _logger.LogInformation("Received capture response: {Response}", response);

                        // Process the response (contains feedback data)
                        ProcessServerResponse(response);
                    }
                }
                finally
                {
                    _streamSemaphore.Release();
                }
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Error capturing and saving image");
            }
        }

        private void ProcessCameraPreviewData(dynamic data)
        {
            _logger.LogInformation("=== ProcessCameraPreviewData called ===");

            try
            {
                var imageDataStr = data.image_data?.ToString();
                _logger.LogInformation($"Image data string length: {imageDataStr?.Length ?? 0}");

                if (imageDataStr != null)
                {
                    _logger.LogInformation($"Received image data: {imageDataStr.Length} characters");

                    var imageData = Convert.FromBase64String(imageDataStr);
                    _logger.LogInformation($"Decoded image data: {imageData.Length} bytes");

                    Application.Current.Dispatcher.Invoke(() =>
                    {
                        try
                        {
                            _logger.LogInformation("Creating BitmapImage from decoded data");

                            var bitmap = new BitmapImage();
                            bitmap.BeginInit();
                            bitmap.StreamSource = new MemoryStream(imageData);
                            bitmap.CacheOption = BitmapCacheOption.OnLoad;
                            bitmap.CreateOptions = BitmapCreateOptions.None;
                            bitmap.EndInit();
                            bitmap.Freeze(); // Make it thread-safe

                            _logger.LogInformation("Setting CameraPreviewImage and HasCameraPreview");
                            CameraPreviewImage = bitmap;
                            HasCameraPreview = true;

                            // Update FPS
                            var fps = data.fps?.ToString() ?? "0";
                            CameraFPS = fps;

                            _logger.LogInformation($"Camera preview updated successfully. FPS: {fps}, Image size: {bitmap.PixelWidth}x{bitmap.PixelHeight}");
                        }
                        catch (Exception ex)
                        {
                            _logger.LogError(ex, "Failed to update camera preview image");
                        }
                    });
                }
                else
                {
                    _logger.LogWarning("Image data is null in camera preview response");
                }
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Failed to process camera preview data");
            }
        }

        public void Dispose()
        {
            if (!_disposed)
            {
                try
                {
                    StopCameraPreview();
                    DisconnectFromServer();
                    _streamSemaphore?.Dispose();
                }
                catch (Exception ex)
                {
                    _logger?.LogError(ex, "Error during disposal");
                }
                finally
                {
                    _disposed = true;
                }
            }
        }
    }
}
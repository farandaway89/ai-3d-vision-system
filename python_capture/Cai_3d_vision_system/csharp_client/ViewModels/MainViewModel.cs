using System;
using System.Collections.ObjectModel;
using System.ComponentModel;
using System.IO;
using System.Net.Sockets;
using System.Text;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Input;
using System.Windows.Media.Media3D;
using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using HelixToolkit.Wpf;
using HelixToolkit.Wpf.SharpDX;
using Microsoft.Extensions.Logging;
using Newtonsoft.Json;

namespace AI3DVisionClient.ViewModels
{
    public partial class MainViewModel : ObservableObject, IDisposable
    {
        private readonly ILogger<MainViewModel> _logger;
        private TcpClient _tcpClient;
        private NetworkStream _stream;
        private bool _isConnected = false;
        private bool _disposed = false;
        
        // Properties
        [ObservableProperty]
        private string _connectionStatus = "Disconnected";
        
        [ObservableProperty]
        private string _serverAddress = "localhost:8888";
        
        [ObservableProperty]
        private string _currentSessionId = "";
        
        [ObservableProperty]
        private string _modelPath = "";
        
        [ObservableProperty]
        private string _pointCount = "0";
        
        [ObservableProperty]
        private string _triangleCount = "0";
        
        [ObservableProperty]
        private string _processingTime = "0ms";
        
        [ObservableProperty]
        private string _cameraPosition = "0, 0, 0";
        
        [ObservableProperty]
        private string _renderingMode = "Solid";
        
        [ObservableProperty]
        private string _fps = "0";
        
        [ObservableProperty]
        private string _memoryUsage = "0 MB";
        
        [ObservableProperty]
        private string _lastUpdate = DateTime.Now.ToString("HH:mm:ss");
        
        [ObservableProperty]
        private string _statusMessage = "Ready";
        
        [ObservableProperty]
        private string _serverStatus = "Offline";
        
        [ObservableProperty]
        private string _currentTime = DateTime.Now.ToString("HH:mm:ss");
        
        [ObservableProperty]
        private bool _isLoading = false;
        
        [ObservableProperty]
        private bool _hasError = false;
        
        [ObservableProperty]
        private string _errorMessage = "";
        
        [ObservableProperty]
        private Brush _connectionStatusColor = Brushes.Red;
        
        // 3D Model Properties
        [ObservableProperty]
        private MeshGeometry3D _modelGeometry;
        
        [ObservableProperty]
        private Material _modelMaterial;
        
        [ObservableProperty]
        private Transform3D _modelTransform;
        
        // Commands
        public ICommand LoadModelCommand { get; }
        public ICommand ExportModelCommand { get; }
        public ICommand ExitCommand { get; }
        public ICommand NewSessionCommand { get; }
        public ICommand ConnectCommand { get; }
        public ICommand DisconnectCommand { get; }
        public ICommand ResetViewCommand { get; }
        public ICommand ToggleFullScreenCommand { get; }
        public ICommand AboutCommand { get; }
        public ICommand StartCaptureCommand { get; }
        public ICommand StopCaptureCommand { get; }
        public ICommand RequestReconstructionCommand { get; }
        public ICommand ResetCameraCommand { get; }
        public ICommand FitToScreenCommand { get; }
        public ICommand DismissErrorCommand { get; }
        
        public MainViewModel()
        {
            // Initialize logger
            var loggerFactory = LoggerFactory.Create(builder => builder.AddConsole());
            _logger = loggerFactory.CreateLogger<MainViewModel>();
            
            // Initialize commands
            LoadModelCommand = new RelayCommand(LoadModel);
            ExportModelCommand = new RelayCommand(ExportModel, CanExportModel);
            ExitCommand = new RelayCommand(Exit);
            NewSessionCommand = new RelayCommand(NewSession);
            ConnectCommand = new RelayCommand(ConnectToServer, CanConnect);
            DisconnectCommand = new RelayCommand(DisconnectFromServer, CanDisconnect);
            ResetViewCommand = new RelayCommand(ResetView);
            ToggleFullScreenCommand = new RelayCommand(ToggleFullScreen);
            AboutCommand = new RelayCommand(ShowAbout);
            StartCaptureCommand = new RelayCommand(StartCapture, CanStartCapture);
            StopCaptureCommand = new RelayCommand(StopCapture, CanStopCapture);
            RequestReconstructionCommand = new RelayCommand(RequestReconstruction, CanRequestReconstruction);
            ResetCameraCommand = new RelayCommand(ResetCamera);
            FitToScreenCommand = new RelayCommand(FitToScreen);
            DismissErrorCommand = new RelayCommand(DismissError);
            
            // Initialize 3D model properties
            InitializeModel();
            
            // Start timer for status updates
            StartStatusTimer();
            
            // Generate initial session ID
            NewSession();
            
            _logger.LogInformation("MainViewModel initialized");
        }
        
        private void InitializeModel()
        {
            // Create default material
            ModelMaterial = new DiffuseMaterial(System.Windows.Media.Brushes.LightBlue);
            
            // Create default transform
            ModelTransform = new Transform3DGroup();
            
            // Create empty geometry
            ModelGeometry = new MeshGeometry3D();
        }
        
        private void StartStatusTimer()
        {
            var timer = new System.Windows.Threading.DispatcherTimer();
            timer.Interval = TimeSpan.FromSeconds(1);
            timer.Tick += (sender, e) =>
            {
                CurrentTime = DateTime.Now.ToString("HH:mm:ss");
                UpdateMemoryUsage();
                UpdateFPS();
            };
            timer.Start();
        }
        
        private void UpdateMemoryUsage()
        {
            var process = System.Diagnostics.Process.GetCurrentProcess();
            var memoryMB = process.WorkingSet64 / (1024 * 1024);
            MemoryUsage = $"{memoryMB} MB";
        }
        
        private void UpdateFPS()
        {
            // Placeholder for FPS calculation
            FPS = "60";
        }
        
        private void LoadModel()
        {
            try
            {
                var openFileDialog = new Microsoft.Win32.OpenFileDialog
                {
                    Filter = "3D Model Files (*.ply;*.obj;*.stl)|*.ply;*.obj;*.stl|All Files (*.*)|*.*",
                    Title = "Load 3D Model"
                };
                
                if (openFileDialog.ShowDialog() == true)
                {
                    IsLoading = true;
                    StatusMessage = "Loading 3D model...";
                    
                    Task.Run(() =>
                    {
                        try
                        {
                            LoadModelFromFile(openFileDialog.FileName);
                        }
                        catch (Exception ex)
                        {
                            Application.Current.Dispatcher.Invoke(() =>
                            {
                                ShowError($"Failed to load model: {ex.Message}");
                            });
                        }
                        finally
                        {
                            Application.Current.Dispatcher.Invoke(() =>
                            {
                                IsLoading = false;
                                StatusMessage = "Model loaded successfully";
                            });
                        }
                    });
                }
            }
            catch (Exception ex)
            {
                ShowError($"Error loading model: {ex.Message}");
            }
        }
        
        private void LoadModelFromFile(string filePath)
        {
            var importer = new ModelImporter();
            var model = importer.Load(filePath);
            
            Application.Current.Dispatcher.Invoke(() =>
            {
                if (model != null && model.Children.Count > 0)
                {
                    var meshGeometryModel = model.Children[0] as MeshGeometryModel3D;
                    if (meshGeometryModel != null)
                    {
                        ModelGeometry = meshGeometryModel.Geometry as MeshGeometry3D;
                        ModelPath = filePath;
                        
                        // Update statistics
                        if (ModelGeometry != null)
                        {
                            PointCount = ModelGeometry.Positions.Count.ToString();
                            TriangleCount = ModelGeometry.TriangleIndices.Count / 3.ToString();
                        }
                    }
                }
            });
        }
        
        private void ExportModel()
        {
            try
            {
                if (ModelGeometry == null)
                {
                    ShowError("No model to export");
                    return;
                }
                
                var saveFileDialog = new Microsoft.Win32.SaveFileDialog
                {
                    Filter = "PLY Files (*.ply)|*.ply|OBJ Files (*.obj)|*.obj|STL Files (*.stl)|*.stl",
                    Title = "Export 3D Model"
                };
                
                if (saveFileDialog.ShowDialog() == true)
                {
                    StatusMessage = "Exporting model...";
                    
                    Task.Run(() =>
                    {
                        try
                        {
                            ExportModelToFile(saveFileDialog.FileName);
                        }
                        catch (Exception ex)
                        {
                            Application.Current.Dispatcher.Invoke(() =>
                            {
                                ShowError($"Failed to export model: {ex.Message}");
                            });
                        }
                        finally
                        {
                            Application.Current.Dispatcher.Invoke(() =>
                            {
                                StatusMessage = "Model exported successfully";
                            });
                        }
                    });
                }
            }
            catch (Exception ex)
            {
                ShowError($"Error exporting model: {ex.Message}");
            }
        }
        
        private void ExportModelToFile(string filePath)
        {
            var exporter = new ModelExporter();
            var model = new Model3DGroup();
            
            var meshGeometryModel = new MeshGeometryModel3D
            {
                Geometry = ModelGeometry,
                Material = ModelMaterial,
                Transform = ModelTransform
            };
            
            model.Children.Add(meshGeometryModel);
            exporter.Export(model, filePath);
        }
        
        private bool CanExportModel()
        {
            return ModelGeometry != null && ModelGeometry.Positions.Count > 0;
        }
        
        private void Exit()
        {
            Application.Current.Shutdown();
        }
        
        private void NewSession()
        {
            CurrentSessionId = $"session_{DateTime.Now:yyyyMMdd_HHmmss}";
            StatusMessage = $"New session created: {CurrentSessionId}";
        }
        
        private void ConnectToServer()
        {
            try
            {
                var parts = ServerAddress.Split(':');
                var host = parts[0];
                var port = int.Parse(parts[1]);
                
                _tcpClient = new TcpClient();
                _tcpClient.Connect(host, port);
                _stream = _tcpClient.GetStream();
                
                _isConnected = true;
                ConnectionStatus = "Connected";
                ConnectionStatusColor = Brushes.Green;
                ServerStatus = "Online";
                StatusMessage = $"Connected to server at {ServerAddress}";
                
                _logger.LogInformation("Connected to server at {ServerAddress}", ServerAddress);
            }
            catch (Exception ex)
            {
                ShowError($"Failed to connect to server: {ex.Message}");
            }
        }
        
        private bool CanConnect()
        {
            return !_isConnected;
        }
        
        private void DisconnectFromServer()
        {
            try
            {
                _stream?.Close();
                _tcpClient?.Close();
                
                _isConnected = false;
                ConnectionStatus = "Disconnected";
                ConnectionStatusColor = Brushes.Red;
                ServerStatus = "Offline";
                StatusMessage = "Disconnected from server";
                
                _logger.LogInformation("Disconnected from server");
            }
            catch (Exception ex)
            {
                ShowError($"Error disconnecting: {ex.Message}");
            }
        }
        
        private bool CanDisconnect()
        {
            return _isConnected;
        }
        
        private void StartCapture()
        {
            try
            {
                if (!_isConnected)
                {
                    ShowError("Not connected to server");
                    return;
                }
                
                // Send start capture command
                var command = new
                {
                    action = "start_capture",
                    session_id = CurrentSessionId
                };
                
                SendCommand(command);
                StatusMessage = "Capture started";
            }
            catch (Exception ex)
            {
                ShowError($"Failed to start capture: {ex.Message}");
            }
        }
        
        private bool CanStartCapture()
        {
            return _isConnected && !string.IsNullOrEmpty(CurrentSessionId);
        }
        
        private void StopCapture()
        {
            try
            {
                if (!_isConnected)
                {
                    ShowError("Not connected to server");
                    return;
                }
                
                // Send stop capture command
                var command = new
                {
                    action = "stop_capture",
                    session_id = CurrentSessionId
                };
                
                SendCommand(command);
                StatusMessage = "Capture stopped";
            }
            catch (Exception ex)
            {
                ShowError($"Failed to stop capture: {ex.Message}");
            }
        }
        
        private bool CanStopCapture()
        {
            return _isConnected && !string.IsNullOrEmpty(CurrentSessionId);
        }
        
        private void RequestReconstruction()
        {
            try
            {
                if (!_isConnected)
                {
                    ShowError("Not connected to server");
                    return;
                }
                
                IsLoading = true;
                StatusMessage = "Requesting 3D reconstruction...";
                
                // Send reconstruction request
                var command = new
                {
                    action = "request_3d_reconstruction",
                    session_id = CurrentSessionId,
                    parameters = new
                    {
                        output_format = "PLY",
                        quality_threshold = 0.5,
                        max_iterations = 1000,
                        enable_texture_mapping = true
                    }
                };
                
                SendCommand(command);
            }
            catch (Exception ex)
            {
                ShowError($"Failed to request reconstruction: {ex.Message}");
            }
        }
        
        private bool CanRequestReconstruction()
        {
            return _isConnected && !string.IsNullOrEmpty(CurrentSessionId);
        }
        
        private void SendCommand(object command)
        {
            var json = JsonConvert.SerializeObject(command);
            var data = Encoding.UTF8.GetBytes(json);
            
            // Send data length
            var lengthBytes = BitConverter.GetBytes(data.Length);
            _stream.Write(lengthBytes, 0, lengthBytes.Length);
            
            // Send data
            _stream.Write(data, 0, data.Length);
            
            // Read response
            var responseLengthBytes = new byte[4];
            _stream.Read(responseLengthBytes, 0, 4);
            var responseLength = BitConverter.ToInt32(responseLengthBytes, 0);
            
            var responseBytes = new byte[responseLength];
            _stream.Read(responseBytes, 0, responseLength);
            var response = Encoding.UTF8.GetString(responseBytes);
            
            ProcessServerResponse(response);
        }
        
        private void ProcessServerResponse(string response)
        {
            try
            {
                var responseObj = JsonConvert.DeserializeObject<dynamic>(response);
                
                if (responseObj.status == "SUCCESS")
                {
                    if (responseObj.message != null)
                    {
                        StatusMessage = responseObj.message;
                    }
                    
                    if (responseObj.data != null)
                    {
                        var data = JsonConvert.DeserializeObject<dynamic>(responseObj.data.ToString());
                        
                        if (data.model_path != null)
                        {
                            // Load the reconstructed model
                            LoadModelFromFile(data.model_path.ToString());
                            
                            if (data.metrics != null)
                            {
                                var metrics = JsonConvert.DeserializeObject<dynamic>(data.metrics.ToString());
                                if (metrics.processing_time != null)
                                {
                                    ProcessingTime = $"{metrics.processing_time}ms";
                                }
                            }
                        }
                    }
                }
                else if (responseObj.status == "ERROR")
                {
                    ShowError(responseObj.error?.ToString() ?? "Unknown error");
                }
            }
            catch (Exception ex)
            {
                ShowError($"Error processing server response: {ex.Message}");
            }
            finally
            {
                IsLoading = false;
            }
        }
        
        private void ResetView()
        {
            // Reset camera and view
            StatusMessage = "View reset";
        }
        
        private void ToggleFullScreen()
        {
            var window = Application.Current.MainWindow;
            window.WindowState = window.WindowState == WindowState.Maximized 
                ? WindowState.Normal 
                : WindowState.Maximized;
        }
        
        private void ShowAbout()
        {
            MessageBox.Show(
                "AI-Driven 3D Vision Client\nVersion 1.0.0\n\n" +
                "A 3D vision capture and visualization application\n" +
                "Built with WPF and HelixToolkit",
                "About",
                MessageBoxButton.OK,
                MessageBoxImage.Information);
        }
        
        private void ResetCamera()
        {
            // Reset camera to default position
            StatusMessage = "Camera reset";
        }
        
        private void FitToScreen()
        {
            // Fit model to screen
            StatusMessage = "Model fitted to screen";
        }
        
        private void DismissError()
        {
            HasError = false;
            ErrorMessage = "";
        }
        
        private void ShowError(string message)
        {
            ErrorMessage = message;
            HasError = true;
            StatusMessage = $"Error: {message}";
            _logger.LogError(message);
        }
        
        public void OnCameraChanged(Camera camera)
        {
            if (camera is PerspectiveCamera perspectiveCamera)
            {
                CameraPosition = $"{perspectiveCamera.Position.X:F1}, {perspectiveCamera.Position.Y:F1}, {perspectiveCamera.Position.Z:F1}";
            }
        }
        
        public void OnViewportChanged(HelixViewport3D viewport)
        {
            // Handle viewport changes
            LastUpdate = DateTime.Now.ToString("HH:mm:ss");
        }
        
        public void Dispose()
        {
            if (!_disposed)
            {
                DisconnectFromServer();
                _disposed = true;
            }
        }
    }
}
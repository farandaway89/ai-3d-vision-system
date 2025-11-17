using System;
using System.Collections.ObjectModel;
using System.Linq;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Input;
using System.Windows.Threading;
using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using AI3DVisionClient.Services;
using AI3DVisionClient.Models;

namespace AI3DVisionClient.ViewModels
{
    /// <summary>
    /// ViewModel for Session and Database Results Browser
    /// 세션 및 데이터베이스 결과 조회 뷰모델
    /// </summary>
    public partial class SessionBrowserViewModel : ObservableObject
    {
        private readonly DatabaseService _databaseService;
        
        [ObservableProperty]
        private ObservableCollection<SessionInfo> _sessions = new();
        
        [ObservableProperty]
        private SessionInfo? _selectedSession;
        
        [ObservableProperty]
        private ReconstructionResult? _currentReconstruction;
        
        [ObservableProperty]
        private ObservableCollection<ImageMetadata> _sessionImages = new();
        
        [ObservableProperty]
        private bool _isLoading = false;
        
        [ObservableProperty]
        private string _statusMessage = "Ready";
        
        public SessionBrowserViewModel(DatabaseService databaseService)
        {
            _databaseService = databaseService;
            
            // Auto-load details when session is selected
            this.PropertyChanged += (s, e) =>
            {
                if (e.PropertyName == nameof(SelectedSession) && SelectedSession != null)
                {
                    LoadSessionDetailsCommand.Execute(null);
                }
            };
        }
        
        [RelayCommand]
        public async Task LoadSessions()
        {
            IsLoading = true;
            StatusMessage = "Loading sessions...";
            
            try
            {
                var sessions = await _databaseService.GetSessionsAsync();
                Sessions.Clear();
                
                foreach (var session in sessions)
                {
                    Sessions.Add(session);
                }
                
                StatusMessage = $"Loaded {sessions.Count} sessions";
            }
            catch (Exception ex)
            {
                StatusMessage = $"Error: {ex.Message}";
            }
            finally
            {
                IsLoading = false;
            }
        }
        
        [RelayCommand]
        public async Task LoadSessionDetails()
        {
            var session = SelectedSession;
            if (session == null) return;
            
            IsLoading = true;
            StatusMessage = "Loading session details...";
            
            try
            {
                SelectedSession = session;
                
                // Load reconstruction result
                var reconResult = await _databaseService.GetReconstructionResultAsync(session.SessionId);
                CurrentReconstruction = reconResult;
                
                // Load images
                var images = await _databaseService.GetImageMetadataAsync(session.SessionId);
                SessionImages.Clear();
                
                foreach (var image in images)
                {
                    SessionImages.Add(image);
                }
                
                StatusMessage = $"Loaded {images.Count} images";
            }
            catch (Exception ex)
            {
                StatusMessage = $"Error: {ex.Message}";
            }
            finally
            {
                IsLoading = false;
            }
        }
        
        [RelayCommand]
        public void OpenModel(string? modelPath)
        {
            if (string.IsNullOrEmpty(modelPath))
                return;
            
            // This will trigger the parent ViewModel to load the model
            Application.Current.Dispatcher.Invoke(() =>
            {
                var mainWindow = Application.Current.MainWindow;
                if (mainWindow?.DataContext is MainViewModel mainViewModel)
                {
                    mainViewModel.LoadModelFromPath(modelPath);
                }
            });
        }
    }
}

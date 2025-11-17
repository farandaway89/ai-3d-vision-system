using System.Windows;
using AI3DVisionClient.ViewModels;
using AI3DVisionClient.Services;
using Microsoft.Extensions.Logging;
using Microsoft.Extensions.Configuration;

namespace AI3DVisionClient.Views
{
    public partial class SessionBrowserWindow : Window
    {
        private SessionBrowserViewModel? _viewModel;
        
        public SessionBrowserWindow()
        {
            InitializeComponent();
            
            // Initialize services
            var configuration = new ConfigurationBuilder()
                .AddJsonFile("appsettings.json", optional: false, reloadOnChange: true)
                .Build();
            
            var loggerFactory = LoggerFactory.Create(builder => builder.AddConsole());
            var dbService = new DatabaseService(
                loggerFactory.CreateLogger<DatabaseService>(),
                configuration
            );
            
            // Create and set view model
            _viewModel = new SessionBrowserViewModel(dbService);
            DataContext = _viewModel;
            
            // Load sessions on startup
            _viewModel.LoadSessionsCommand.Execute(null);
        }
        
        private void LoadModelButton_Click(object sender, RoutedEventArgs e)
        {
            if (_viewModel?.CurrentReconstruction != null && !string.IsNullOrEmpty(_viewModel.CurrentReconstruction.ModelPath))
            {
                var mainWindow = Application.Current.MainWindow;
                if (mainWindow?.DataContext is MainViewModel mainViewModel)
                {
                    mainViewModel.LoadModelFromPath(_viewModel.CurrentReconstruction.ModelPath);
                    Close();
                }
            }
        }
    }
}

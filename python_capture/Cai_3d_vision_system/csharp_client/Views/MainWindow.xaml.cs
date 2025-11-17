using System.Windows;
using AI3DVisionClient.ViewModels;

namespace AI3DVisionClient.Views
{
    /// <summary>
    /// Interaction logic for MainWindow.xaml
    /// </summary>
    public partial class MainWindow : Window
    {
        public MainWindow()
        {
            InitializeComponent();
            
            // Set up viewport event handlers
            Viewport3D.CameraChanged += (sender, e) => 
            {
                if (DataContext is MainViewModel viewModel)
                {
                    viewModel.OnCameraChanged(Viewport3D.Camera);
                }
            };
            
            Viewport3D.ViewportChanged += (sender, e) => 
            {
                if (DataContext is MainViewModel viewModel)
                {
                    viewModel.OnViewportChanged(Viewport3D);
                }
            };
        }
        
        protected override void OnClosing(System.ComponentModel.CancelEventArgs e)
        {
            // Cleanup resources
            if (DataContext is MainViewModel viewModel)
            {
                viewModel.Dispose();
            }
            
            base.OnClosing(e);
        }
    }
}
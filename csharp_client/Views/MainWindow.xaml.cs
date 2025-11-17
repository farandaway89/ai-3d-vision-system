using System;
using System.Windows;
using AI3DVisionClient.ViewModels;
using Microsoft.Extensions.Logging;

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

            // Create MainViewModel instance with logger
            var logger = Microsoft.Extensions.Logging.Abstractions.NullLogger<MainViewModel>.Instance;
            var viewModel = new MainViewModel(logger);
            DataContext = viewModel;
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
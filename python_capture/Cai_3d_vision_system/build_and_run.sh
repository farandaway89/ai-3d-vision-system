#!/bin/bash

# AI-Driven 3D Vision System Build and Run Script
# This script builds and runs all components of the system

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_ENV="ai3d_vision_env"
MYSQL_ROOT_PASSWORD=""
SERVER_CONFIG="config.json"

# Function to print colored output
print_status() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_header() {
    echo -e "${BLUE}========================================${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}========================================${NC}"
}

# Function to check prerequisites
check_prerequisites() {
    print_header "Checking Prerequisites"
    
    # Check Python
    if ! command -v python3 &> /dev/null; then
        print_error "Python 3 is not installed"
        exit 1
    fi
    print_status "✓ Python 3 found: $(python3 --version)"
    
    # Check pip
    if ! command -v pip3 &> /dev/null; then
        print_error "pip3 is not installed"
        exit 1
    fi
    print_status "✓ pip3 found"
    
    # Check MySQL
    if ! command -v mysql &> /dev/null; then
        print_error "MySQL client is not installed"
        exit 1
    fi
    print_status "✓ MySQL client found"
    
    # Check CMake
    if ! command -v cmake &> /dev/null; then
        print_error "CMake is not installed"
        exit 1
    fi
    print_status "✓ CMake found: $(cmake --version | head -n1)"
    
    # Check .NET
    if ! command -v dotnet &> /dev/null; then
        print_error ".NET SDK is not installed"
        exit 1
    fi
    print_status "✓ .NET SDK found: $(dotnet --version)"
    
    # Check Basler pypylon
    if ! python3 -c "import pypylon" 2>/dev/null; then
        print_warning "Basler pypylon not found - camera functionality will be limited"
    else
        print_status "✓ Basler pypylon found"
    fi
}

# Function to setup Python environment
setup_python_env() {
    print_header "Setting up Python Environment"
    
    # Create virtual environment
    if [ ! -d "$PYTHON_ENV" ]; then
        print_status "Creating Python virtual environment..."
        python3 -m venv "$PYTHON_ENV"
    fi
    
    # Activate virtual environment
    source "$PYTHON_ENV/bin/activate"
    
    # Install requirements
    print_status "Installing Python dependencies..."
    pip install --upgrade pip
    pip install -r python_capture/requirements.txt
    
    print_status "Python environment setup completed"
}

# Function to setup database
setup_database() {
    print_header "Setting up Database"
    
    if [ -z "$MYSQL_ROOT_PASSWORD" ]; then
        read -s -p "Enter MySQL root password: " MYSQL_ROOT_PASSWORD
        echo
    fi
    
    # Run database setup script
    cd database/scripts
    chmod +x setup_database.sh
    MYSQL_ROOT_PASSWORD="$MYSQL_ROOT_PASSWORD" ./setup_database.sh
    cd "$PROJECT_ROOT"
    
    print_status "Database setup completed"
}

# Function to build C++ server
build_cpp_server() {
    print_header "Building C++ Server"
    
    cd cpp_server
    
    # Create build directory
    mkdir -p build
    cd build
    
    # Configure with CMake
    print_status "Configuring C++ server with CMake..."
    cmake .. -DCMAKE_BUILD_TYPE=Release
    
    # Build
    print_status "Building C++ server..."
    make -j$(nproc)
    
    cd "$PROJECT_ROOT"
    print_status "C++ server build completed"
}

# Function to build C# client
build_csharp_client() {
    print_header "Building C# Client"
    
    cd csharp_client
    
    # Restore packages
    print_status "Restoring NuGet packages..."
    dotnet restore
    
    # Build
    print_status "Building C# client..."
    dotnet build --configuration Release
    
    cd "$PROJECT_ROOT"
    print_status "C# client build completed"
}

# Function to create server configuration
create_server_config() {
    print_header "Creating Server Configuration"
    
    cat > "$SERVER_CONFIG" << EOF
{
    "host": "localhost",
    "port": 8888,
    "database": {
        "host": "localhost",
        "port": 3306,
        "name": "ai3d_vision",
        "user": "root",
        "password": "$MYSQL_ROOT_PASSWORD"
    },
    "image_storage_path": "./images",
    "model_storage_path": "./models",
    "max_clients": 10,
    "image_quality": 95,
    "enable_3d_reconstruction": true,
    "enable_logging": true
}
EOF
    
    print_status "Server configuration created: $SERVER_CONFIG"
}

# Function to run tests
run_tests() {
    print_header "Running System Tests"
    
    # Test Python capture module
    print_status "Testing Python capture module..."
    source "$PYTHON_ENV/bin/activate"
    cd python_capture
    python main.py --test-mode
    cd "$PROJECT_ROOT"
    
    # Test database connection
    print_status "Testing database connection..."
    mysql -h localhost -u root -p"$MYSQL_ROOT_PASSWORD" -e "USE ai3d_vision; SELECT COUNT(*) FROM sessions;" > /dev/null
    print_status "✓ Database connection test passed"
    
    print_status "System tests completed"
}

# Function to start all services
start_services() {
    print_header "Starting Services"
    
    # Start MySQL (if not running)
    if ! pgrep -x "mysqld" > /dev/null; then
        print_status "Starting MySQL service..."
        sudo systemctl start mysql
    else
        print_status "✓ MySQL is already running"
    fi
    
    # Start C++ server in background
    print_status "Starting C++ server..."
    cd cpp_server/build
    ./AI3DVisionServer -c "../../$SERVER_CONFIG" &
    SERVER_PID=$!
    cd "$PROJECT_ROOT"
    
    # Wait for server to start
    sleep 3
    
    # Check if server is running
    if ps -p $SERVER_PID > /dev/null; then
        print_status "✓ C++ server started (PID: $SERVER_PID)"
    else
        print_error "Failed to start C++ server"
        exit 1
    fi
    
    # Start C# client
    print_status "Starting C# client..."
    cd csharp_client
    dotnet run --configuration Release &
    CLIENT_PID=$!
    cd "$PROJECT_ROOT"
    
    print_status "✓ C# client started (PID: $CLIENT_PID)"
    
    # Keep script running
    print_status "All services started. Press Ctrl+C to stop all services."
    
    # Trap to cleanup on exit
    trap 'cleanup_services' INT TERM
    
    # Wait for user interrupt
    wait
}

# Function to cleanup services
cleanup_services() {
    print_header "Cleaning up Services"
    
    # Kill server and client
    if [ ! -z "$SERVER_PID" ]; then
        kill $SERVER_PID 2>/dev/null || true
        print_status "C++ server stopped"
    fi
    
    if [ ! -z "$CLIENT_PID" ]; then
        kill $CLIENT_PID 2>/dev/null || true
        print_status "C# client stopped"
    fi
    
    print_status "Cleanup completed"
    exit 0
}

# Function to show usage
show_usage() {
    echo "AI-Driven 3D Vision System Build and Run Script"
    echo
    echo "Usage: $0 [command]"
    echo
    echo "Commands:"
    echo "  build       Build all components"
    echo "  setup       Setup environment and database"
    echo "  test        Run system tests"
    echo "  start       Start all services"
    echo "  stop        Stop all services"
    echo "  clean       Clean build artifacts"
    echo "  help        Show this help message"
    echo
    echo "Examples:"
    echo "  $0 setup    # Setup environment and database"
    echo "  $0 build    # Build all components"
    echo "  $0 start    # Start all services"
}

# Function to clean build artifacts
clean_build() {
    print_header "Cleaning Build Artifacts"
    
    # Clean Python environment
    if [ -d "$PYTHON_ENV" ]; then
        rm -rf "$PYTHON_ENV"
        print_status "Python environment cleaned"
    fi
    
    # Clean C++ build
    if [ -d "cpp_server/build" ]; then
        rm -rf cpp_server/build
        print_status "C++ build artifacts cleaned"
    fi
    
    # Clean C# build
    cd csharp_client
    dotnet clean
    cd "$PROJECT_ROOT"
    print_status "C# build artifacts cleaned"
    
    # Clean configuration
    if [ -f "$SERVER_CONFIG" ]; then
        rm -f "$SERVER_CONFIG"
        print_status "Configuration files cleaned"
    fi
    
    print_status "Build cleanup completed"
}

# Main execution
main() {
    case "${1:-help}" in
        "build")
            check_prerequisites
            setup_python_env
            build_cpp_server
            build_csharp_client
            create_server_config
            ;;
        "setup")
            check_prerequisites
            setup_python_env
            setup_database
            create_server_config
            ;;
        "test")
            run_tests
            ;;
        "start")
            start_services
            ;;
        "clean")
            clean_build
            ;;
        "help"|*)
            show_usage
            ;;
    esac
}

# Run main function
main "$@"
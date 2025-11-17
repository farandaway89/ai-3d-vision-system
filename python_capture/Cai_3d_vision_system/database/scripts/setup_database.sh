#!/bin/bash

# AI-Driven 3D Vision System Database Setup Script
# This script sets up the MySQL database for the 3D vision system

set -e

# Configuration
DB_HOST="localhost"
DB_PORT="3306"
DB_NAME="ai3d_vision"
DB_USER="root"
DB_PASSWORD=""
SCHEMA_FILE="database_schema.sql"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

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

# Function to check if MySQL is running
check_mysql() {
    print_status "Checking MySQL connection..."
    
    if ! mysql -h"$DB_HOST" -P"$DB_PORT" -u"$DB_USER" -p"$DB_PASSWORD" -e "SELECT 1;" >/dev/null 2>&1; then
        print_error "Cannot connect to MySQL server at $DB_HOST:$DB_PORT"
        print_error "Please ensure MySQL is running and credentials are correct"
        exit 1
    fi
    
    print_status "MySQL connection successful"
}

# Function to create database
create_database() {
    print_status "Creating database: $DB_NAME"
    
    mysql -h"$DB_HOST" -P"$DB_PORT" -u"$DB_USER" -p"$DB_PASSWORD" -e "CREATE DATABASE IF NOT EXISTS $DB_NAME CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
    
    if [ $? -eq 0 ]; then
        print_status "Database '$DB_NAME' created successfully"
    else
        print_error "Failed to create database"
        exit 1
    fi
}

# Function to run schema script
run_schema() {
    print_status "Running database schema script..."
    
    if [ ! -f "$SCHEMA_FILE" ]; then
        print_error "Schema file not found: $SCHEMA_FILE"
        exit 1
    fi
    
    mysql -h"$DB_HOST" -P"$DB_PORT" -u"$DB_USER" -p"$DB_PASSWORD" "$DB_NAME" < "$SCHEMA_FILE"
    
    if [ $? -eq 0 ]; then
        print_status "Database schema applied successfully"
    else
        print_error "Failed to apply database schema"
        exit 1
    fi
}

# Function to verify installation
verify_installation() {
    print_status "Verifying database installation..."
    
    # Check if tables exist
    TABLES=$(mysql -h"$DB_HOST" -P"$DB_PORT" -u"$DB_USER" -p"$DB_PASSWORD" "$DB_NAME" -e "SHOW TABLES;" -s --skip-column-names)
    
    EXPECTED_TABLES=("sessions" "image_metadata" "reconstruction_results" "system_logs" "performance_metrics" "user_sessions")
    
    for table in "${EXPECTED_TABLES[@]}"; do
        if echo "$TABLES" | grep -q "^$table$"; then
            print_status "✓ Table '$table' exists"
        else
            print_error "✗ Table '$table' missing"
            exit 1
        fi
    done
    
    # Check sample data
    SESSION_COUNT=$(mysql -h"$DB_HOST" -P"$DB_PORT" -u"$DB_USER" -p"$DB_PASSWORD" "$DB_NAME" -e "SELECT COUNT(*) FROM sessions;" -s --skip-column-names)
    
    if [ "$SESSION_COUNT" -gt 0 ]; then
        print_status "✓ Sample data inserted ($SESSION_COUNT sessions)"
    else
        print_warning "No sample data found"
    fi
    
    print_status "Database installation verified successfully"
}

# Function to create database user (optional)
create_user() {
    read -p "Do you want to create a dedicated database user? (y/n): " -n 1 -r
    echo
    
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        read -p "Enter username for database user: " DB_NEW_USER
        read -s -p "Enter password for database user: " DB_NEW_PASSWORD
        echo
        
        print_status "Creating database user: $DB_NEW_USER"
        
        mysql -h"$DB_HOST" -P"$DB_PORT" -u"$DB_USER" -p"$DB_PASSWORD" -e "
            CREATE USER IF NOT EXISTS '$DB_NEW_USER'@'$DB_HOST' IDENTIFIED BY '$DB_NEW_PASSWORD';
            GRANT ALL PRIVILEGES ON $DB_NAME.* TO '$DB_NEW_USER'@'$DB_HOST';
            FLUSH PRIVILEGES;
        "
        
        if [ $? -eq 0 ]; then
            print_status "Database user '$DB_NEW_USER' created successfully"
            print_status "You can now use these credentials in your application configuration"
        else
            print_error "Failed to create database user"
        fi
    fi
}

# Function to show connection info
show_connection_info() {
    print_status "Database setup completed successfully!"
    echo
    echo "Connection Information:"
    echo "  Host: $DB_HOST"
    echo "  Port: $DB_PORT"
    echo "  Database: $DB_NAME"
    echo "  User: $DB_USER"
    echo
    echo "Connection String:"
    echo "  mysql://$DB_USER:$DB_PASSWORD@$DB_HOST:$DB_PORT/$DB_NAME"
    echo
    print_status "You can now start the C++ server with this database configuration"
}

# Main execution
main() {
    echo "=========================================="
    echo "AI-Driven 3D Vision System Database Setup"
    echo "=========================================="
    echo
    
    # Check if schema file exists
    if [ ! -f "$SCHEMA_FILE" ]; then
        print_error "Schema file '$SCHEMA_FILE' not found in current directory"
        print_error "Please run this script from the database/schema directory"
        exit 1
    fi
    
    # Get database credentials if not provided
    if [ -z "$DB_PASSWORD" ]; then
        read -s -p "Enter MySQL root password: " DB_PASSWORD
        echo
    fi
    
    # Execute setup steps
    check_mysql
    create_database
    run_schema
    verify_installation
    create_user
    show_connection_info
    
    print_status "Database setup completed!"
}

# Run main function
main "$@"
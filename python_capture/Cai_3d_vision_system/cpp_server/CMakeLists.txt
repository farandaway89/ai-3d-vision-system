cmake_minimum_required(VERSION 3.16)
project(AI3DVisionServer)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

# Find required packages
find_package(OpenCV REQUIRED)
find_package(PkgConfig REQUIRED)
find_package(Threads REQUIRED)
find_package(fmt REQUIRED)

# Find MySQL using manual configuration
find_library(MYSQLCPPCONN_LIB mysqlcppconn PATHS /usr/lib /usr/lib/x86_64-linux-gnu)
find_path(MYSQLCPPCONN_INCLUDE mysql_connection.h PATHS /usr/include)

if(MYSQLCPPCONN_LIB AND MYSQLCPPCONN_INCLUDE)
    message(STATUS "Found MySQL Connector: ${MYSQLCPPCONN_LIB}")
    message(STATUS "MySQL Connector include: ${MYSQLCPPCONN_INCLUDE}")
else()
    message(FATAL_ERROR "MySQL Connector not found")
endif()

# Include directories
include_directories(${OpenCV_INCLUDE_DIRS})
include_directories(${MYSQLCPPCONN_INCLUDE})
include_directories(include)

# Source files
set(SOURCES
    src/main.cpp
    src/tcp_server.cpp
    src/image_processor.cpp
    src/database_manager.cpp
    src/message_handler.cpp
)

# Header files
set(HEADERS
    include/tcp_server.h
    include/image_processor.h
    include/database_manager.h
    include/message_handler.h
    include/common.h
)

# Create executable
add_executable(${PROJECT_NAME} ${SOURCES} ${HEADERS})

# Link libraries
target_link_libraries(${PROJECT_NAME} 
    ${OpenCV_LIBS}
    ${MYSQLCPPCONN_LIB}
    mysqlclient
    fmt::fmt
    Threads::Threads
    pthread
)

# Set output directory
set_target_properties(${PROJECT_NAME} PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY ${CMAKE_BINARY_DIR}/bin
)

# Installation
install(TARGETS ${PROJECT_NAME}
    RUNTIME DESTINATION bin
)

# Print configuration info
message(STATUS "OpenCV version: ${OpenCV_VERSION}")
message(STATUS "OpenCV libraries: ${OpenCV_LIBS}")
message(STATUS "MySQL Connector library: ${MYSQLCPPCONN_LIB}")
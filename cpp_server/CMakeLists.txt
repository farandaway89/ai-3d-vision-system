cmake_minimum_required(VERSION 3.16)
project(AI3DVisionServer VERSION 1.0.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

# Set output directories
set(CMAKE_RUNTIME_OUTPUT_DIRECTORY ${CMAKE_BINARY_DIR}/bin)
set(CMAKE_LIBRARY_OUTPUT_DIRECTORY ${CMAKE_BINARY_DIR}/lib)
set(CMAKE_ARCHIVE_OUTPUT_DIRECTORY ${CMAKE_BINARY_DIR}/lib)

# Windows-specific settings
if(WIN32)
    add_definitions(-D_WIN32_WINNT=0x0601)  # Windows 7+
    add_definitions(-DWIN32_LEAN_AND_MEAN)
    add_definitions(-DNOMINMAX)
    set(CMAKE_WINDOWS_EXPORT_ALL_SYMBOLS ON)
endif()

# Find required packages (vcpkg)
find_package(OpenCV REQUIRED)
find_package(fmt REQUIRED)
find_package(spdlog REQUIRED)
find_package(nlohmann_json REQUIRED)
find_package(asio REQUIRED)
find_package(Threads REQUIRED)

# Find MySQL Connector (libmysql from vcpkg)
find_package(unofficial-libmysql QUIET)
if(unofficial-libmysql_FOUND)
    message(STATUS "Found libmysql via vcpkg")
    set(MYSQL_LIBRARIES unofficial::libmysql::libmysql)
else()
    # Fallback to manual search
    find_library(MYSQL_LIB
        NAMES libmysql mysqlclient
        PATHS ${CMAKE_PREFIX_PATH}/lib
    )
    find_path(MYSQL_INCLUDE
        NAMES mysql.h
        PATHS ${CMAKE_PREFIX_PATH}/include/mysql
    )
    if(MYSQL_LIB AND MYSQL_INCLUDE)
        message(STATUS "Found MySQL manually: ${MYSQL_LIB}")
        set(MYSQL_LIBRARIES ${MYSQL_LIB})
        include_directories(${MYSQL_INCLUDE})
    else()
        message(FATAL_ERROR "MySQL not found")
    endif()
endif()

# Include directories
include_directories(${CMAKE_SOURCE_DIR}/include)
include_directories(${OpenCV_INCLUDE_DIRS})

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
target_link_libraries(${PROJECT_NAME} PRIVATE
    ${OpenCV_LIBS}
    ${MYSQL_LIBRARIES}
    fmt::fmt
    spdlog::spdlog
    nlohmann_json::nlohmann_json
    asio::asio
    Threads::Threads
)

# Windows-specific libraries
if(WIN32)
    target_link_libraries(${PROJECT_NAME} PRIVATE
        ws2_32  # Winsock2
        wsock32
    )
endif()

# Set additional properties
set_target_properties(${PROJECT_NAME} PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY ${CMAKE_BINARY_DIR}/bin
    DEBUG_POSTFIX "d"
)

# Installation
install(TARGETS ${PROJECT_NAME}
    RUNTIME DESTINATION bin
)

# Optional: Open3D integration (commented out - using Python version instead)
# find_package(Open3D QUIET)
# if(Open3D_FOUND)
#     message(STATUS "Open3D found: ${Open3D_VERSION}")
#     target_link_libraries(${PROJECT_NAME} Open3D::Open3D)
#     target_compile_definitions(${PROJECT_NAME} PRIVATE OPEN3D_AVAILABLE)
# else()
#     message(STATUS "Open3D not found - using Python Open3D instead")
# endif()

# Print configuration info
message(STATUS "OpenCV version: ${OpenCV_VERSION}")
message(STATUS "OpenCV libraries: ${OpenCV_LIBS}")
message(STATUS "MySQL Connector library: ${MYSQLCPPCONN_LIB}")
message(STATUS "Note: Open3D and COLMAP integration - see image_processor.cpp for Python integration")
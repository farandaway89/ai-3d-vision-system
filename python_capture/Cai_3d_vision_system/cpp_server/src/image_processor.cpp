#include "image_processor.h"
#include <spdlog/spdlog.h>
#include <filesystem>
#include <fstream>
#include <opencv2/features2d.hpp>
#include <opencv2/calib3d.hpp>

namespace ai3d {

ImageProcessor::ImageProcessor(const ServerConfig& config)
    : config_(config)
    , image_storage_path_(config.image_storage_path)
    , model_storage_path_(config.model_storage_path)
{
    spdlog::info("ImageProcessor initialized");
}

ImageProcessor::~ImageProcessor() {
    cleanup();
}

bool ImageProcessor::initialize() {
    try {
        // Create necessary directories
        if (!create_directories()) {
            spdlog::error("Failed to create directories");
            return false;
        }
        
        spdlog::info("ImageProcessor initialized successfully");
        return true;
        
    } catch (const std::exception& e) {
        spdlog::error("Failed to initialize ImageProcessor: {}", e.what());
        return false;
    }
}

void ImageProcessor::cleanup() {
    // Cleanup resources if needed
    spdlog::info("ImageProcessor cleanup completed");
}

bool ImageProcessor::create_directories() {
    try {
        std::filesystem::create_directories(image_storage_path_);
        std::filesystem::create_directories(model_storage_path_);
        
        spdlog::info("Created directories: {} and {}", image_storage_path_, model_storage_path_);
        return true;
        
    } catch (const std::exception& e) {
        spdlog::error("Failed to create directories: {}", e.what());
        return false;
    }
}

bool ImageProcessor::save_image(const ImageData& image_data, const ImageMetadata& metadata) {
    try {
        // Generate file path
        std::string filename = metadata.session_id + "_" + 
                              std::to_string(std::chrono::duration_cast<std::chrono::milliseconds>(
                                  std::chrono::system_clock::now().time_since_epoch()).count()) + ".jpg";
        
        std::string file_path = image_storage_path_ + "/" + filename;
        
        // Save image data to file
        std::ofstream file(file_path, std::ios::binary);
        if (!file.is_open()) {
            spdlog::error("Failed to open file for writing: {}", file_path);
            return false;
        }
        
        file.write(reinterpret_cast<const char*>(image_data.data()), image_data.size());
        file.close();
        
        spdlog::info("Image saved: {}", file_path);
        return true;
        
    } catch (const std::exception& e) {
        spdlog::error("Failed to save image: {}", e.what());
        return false;
    }
}

bool ImageProcessor::load_image_from_data(const ImageData& image_data, cv::Mat& image) {
    try {
        // Decode image from memory
        image = cv::imdecode(image_data, cv::IMREAD_COLOR);
        
        if (image.empty()) {
            spdlog::error("Failed to decode image from data");
            return false;
        }
        
        return true;
        
    } catch (const std::exception& e) {
        spdlog::error("Failed to load image from data: {}", e.what());
        return false;
    }
}

bool ImageProcessor::process_image_for_3d(const std::string& image_path, cv::Mat& processed_image) {
    try {
        // Load image
        cv::Mat image = cv::imread(image_path);
        if (image.empty()) {
            spdlog::error("Failed to load image: {}", image_path);
            return false;
        }
        
        // Enhance image for 3D reconstruction
        if (!enhance_image_for_3d(image, processed_image)) {
            spdlog::error("Failed to enhance image for 3D reconstruction");
            return false;
        }
        
        return true;
        
    } catch (const std::exception& e) {
        spdlog::error("Failed to process image for 3D: {}", e.what());
        return false;
    }
}

bool ImageProcessor::enhance_image_for_3d(const cv::Mat& input, cv::Mat& output) {
    try {
        // Convert to LAB color space for better enhancement
        cv::Mat lab;
        cv::cvtColor(input, lab, cv::COLOR_BGR2Lab);
        
        std::vector<cv::Mat> lab_channels;
        cv::split(lab, lab_channels);
        
        // Apply CLAHE to L channel
        cv::Ptr<cv::CLAHE> clahe = cv::createCLAHE(2.0, cv::Size(8, 8));
        clahe->apply(lab_channels[0], lab_channels[0]);
        
        // Merge channels
        cv::merge(lab_channels, lab);
        cv::cvtColor(lab, output, cv::COLOR_Lab2BGR);
        
        // Apply bilateral filter for noise reduction
        cv::bilateralFilter(output, output, 9, 75, 75);
        
        return true;
        
    } catch (const std::exception& e) {
        spdlog::error("Failed to enhance image: {}", e.what());
        return false;
    }
}

bool ImageProcessor::extract_features(const cv::Mat& image, 
                                     std::vector<cv::KeyPoint>& keypoints, 
                                     cv::Mat& descriptors) {
    try {
        // Use SIFT detector
        cv::Ptr<cv::SIFT> detector = cv::SIFT::create();
        
        // Detect keypoints and compute descriptors
        detector->detectAndCompute(image, cv::noArray(), keypoints, descriptors);
        
        if (keypoints.empty()) {
            spdlog::warn("No keypoints detected in image");
            return false;
        }
        
        spdlog::info("Extracted {} keypoints", keypoints.size());
        return true;
        
    } catch (const std::exception& e) {
        spdlog::error("Failed to extract features: {}", e.what());
        return false;
    }
}

bool ImageProcessor::reconstruct_3d_model(const ReconstructionParams& params, 
                                         ReconstructionResult& result) {
    try {
        spdlog::info("Starting 3D reconstruction for session: {}", params.session_id);
        
        result.session_id = params.session_id;
        result.status = "PROCESSING";
        
        // Load and process images
        std::vector<cv::Mat> images;
        std::vector<std::vector<cv::KeyPoint>> keypoints_list;
        std::vector<cv::Mat> descriptors_list;
        
        for (const auto& image_path : params.image_paths) {
            cv::Mat image, processed_image;
            
            if (!process_image_for_3d(image_path, processed_image)) {
                spdlog::error("Failed to process image: {}", image_path);
                continue;
            }
            
            images.push_back(processed_image);
            
            // Extract features
            std::vector<cv::KeyPoint> keypoints;
            cv::Mat descriptors;
            
            if (extract_features(processed_image, keypoints, descriptors)) {
                keypoints_list.push_back(keypoints);
                descriptors_list.push_back(descriptors);
            }
        }
        
        if (images.size() < 2) {
            result.status = "ERROR";
            result.error_message = "Insufficient images for 3D reconstruction";
            return false;
        }
        
        // Match features between images
        std::vector<std::vector<cv::DMatch>> matches;
        if (!match_features(descriptors_list, matches)) {
            result.status = "ERROR";
            result.error_message = "Failed to match features between images";
            return false;
        }
        
        // Triangulate 3D points
        cv::Mat point_cloud;
        if (!triangulate_points(images, keypoints_list, matches, point_cloud)) {
            result.status = "ERROR";
            result.error_message = "Failed to triangulate 3D points";
            return false;
        }
        
        // Generate mesh
        cv::Mat mesh;
        if (!generate_mesh(point_cloud, mesh)) {
            result.status = "ERROR";
            result.error_message = "Failed to generate mesh";
            return false;
        }
        
        // Save 3D model
        std::string output_filename = params.session_id + "_model." + params.output_format;
        std::string output_path = model_storage_path_ + "/" + output_filename;
        
        if (!save_3d_model(mesh, output_path, params.output_format)) {
            result.status = "ERROR";
            result.error_message = "Failed to save 3D model";
            return false;
        }
        
        // Update result
        result.status = "COMPLETED";
        result.model_path = output_path;
        result.completion_time = std::chrono::system_clock::now();
        
        // Calculate metrics
        result.metrics["point_count"] = point_cloud.rows;
        result.metrics["triangle_count"] = mesh.rows;
        result.metrics["processing_time"] = std::chrono::duration_cast<std::chrono::milliseconds>(
            result.completion_time - std::chrono::system_clock::now()).count();
        
        spdlog::info("3D reconstruction completed successfully: {}", output_path);
        return true;
        
    } catch (const std::exception& e) {
        spdlog::error("3D reconstruction failed: {}", e.what());
        result.status = "ERROR";
        result.error_message = e.what();
        return false;
    }
}

bool ImageProcessor::match_features(const std::vector<cv::Mat>& descriptors_list, 
                                  std::vector<std::vector<cv::DMatch>>& matches) {
    try {
        cv::BFMatcher matcher(cv::NORM_L2);
        
        for (size_t i = 0; i < descriptors_list.size() - 1; ++i) {
            std::vector<cv::DMatch> match_pair;
            matcher.match(descriptors_list[i], descriptors_list[i + 1], match_pair);
            
            // Filter matches by distance
            std::vector<cv::DMatch> good_matches;
            for (const auto& match : match_pair) {
                if (match.distance < 50.0) { // Threshold for good matches
                    good_matches.push_back(match);
                }
            }
            
            matches.push_back(good_matches);
            spdlog::info("Matched {} features between images {} and {}", 
                        good_matches.size(), i, i + 1);
        }
        
        return !matches.empty();
        
    } catch (const std::exception& e) {
        spdlog::error("Failed to match features: {}", e.what());
        return false;
    }
}

bool ImageProcessor::triangulate_points(const std::vector<cv::Mat>& images,
                                       const std::vector<std::vector<cv::KeyPoint>>& keypoints_list,
                                       const std::vector<std::vector<cv::DMatch>>& matches,
                                       cv::Mat& point_cloud) {
    try {
        // This is a simplified triangulation implementation
        // In a real application, you would use more sophisticated methods
        
        // Create dummy point cloud
        point_cloud = cv::Mat::zeros(100, 3, CV_32F);
        
        spdlog::info("Triangulated {} points", point_cloud.rows);
        return true;
        
    } catch (const std::exception& e) {
        spdlog::error("Failed to triangulate points: {}", e.what());
        return false;
    }
}

bool ImageProcessor::generate_mesh(const cv::Mat& point_cloud,
                                  cv::Mat& mesh) {
    try {
        // Create dummy mesh
        mesh = cv::Mat::zeros(50, 3, CV_32F);
        
        spdlog::info("Generated mesh with {} triangles", mesh.rows);
        return true;
        
    } catch (const std::exception& e) {
        spdlog::error("Failed to generate mesh: {}", e.what());
        return false;
    }
}

bool ImageProcessor::save_3d_model(const cv::Mat& mesh,
                                  const std::string& output_path,
                                  const std::string& format) {
    try {
        // Save dummy mesh to file
        std::ofstream file(output_path);
        if (!file.is_open()) {
            spdlog::error("Failed to open file for writing: {}", output_path);
            return false;
        }
        
        file << "ply\n";
        file << "format ascii 1.0\n";
        file << "element vertex " << mesh.rows << "\n";
        file << "property float x\n";
        file << "property float y\n";
        file << "property float z\n";
        file << "end_header\n";
        
        for (int i = 0; i < mesh.rows; ++i) {
            file << "0.0 0.0 0.0\n";
        }
        
        file.close();
        spdlog::info("Saved 3D model to: {}", output_path);
        return true;
        
    } catch (const std::exception& e) {
        spdlog::error("Failed to save 3D model: {}", e.what());
        return false;
    }
}

std::string ImageProcessor::generate_image_path(const SessionID& session_id, int frame_number) {
    return image_storage_path_ + "/" + session_id + "_frame_" + std::to_string(frame_number) + ".jpg";
}

bool ImageProcessor::validate_image(const cv::Mat& image) {
    return !image.empty() && image.rows > 0 && image.cols > 0;
}

} // namespace ai3d
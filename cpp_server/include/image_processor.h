#pragma once

#include "common.h"
#include <opencv2/opencv.hpp>
// #include <open3d/Open3D.h>  // Using Python Open3D instead

namespace ai3d {

class ImageProcessor {
public:
    explicit ImageProcessor(const ServerConfig& config);
    ~ImageProcessor();

    // Initialization
    bool initialize();
    void cleanup();

    // Image processing
    bool save_image(const ImageData& image_data, const ImageMetadata& metadata);
    bool process_image_for_3d(const std::string& image_path, cv::Mat& processed_image);

    // Image difference calculation for feedback
    double calculate_image_difference(const cv::Mat& img1, const cv::Mat& img2);
    bool save_image_with_feedback(const ImageData& image_data, const ImageMetadata& metadata,
                                   double& difference_pct, bool& can_reconstruct_3d, std::string& guidance);

    // 3D reconstruction
    bool reconstruct_3d_model(const ReconstructionParams& params, ReconstructionResult& result);

    // Utility functions
    std::string generate_image_path(const SessionID& session_id, int frame_number);
    bool validate_image(const cv::Mat& image);
    
private:
    ServerConfig config_;
    std::string image_storage_path_;
    std::string model_storage_path_;

    // Image feedback tracking
    std::map<std::string, cv::Mat> last_images_;  // session_id -> last captured image
    std::map<std::string, int> image_counts_;     // session_id -> image count
    std::map<std::string, std::vector<double>> difference_history_;  // session_id -> difference percentages

    // 3D reconstruction components (using Python Open3D instead)
    // std::unique_ptr<open3d::geometry::PointCloud> point_cloud_;
    // std::unique_ptr<open3d::geometry::TriangleMesh> mesh_;
    
    // Internal methods
    bool create_directories();
    bool load_image_from_data(const ImageData& image_data, cv::Mat& image);
    bool enhance_image_for_3d(const cv::Mat& input, cv::Mat& output);
    bool extract_features(const cv::Mat& image, std::vector<cv::KeyPoint>& keypoints, cv::Mat& descriptors);
    bool match_features(const std::vector<cv::Mat>& descriptors_list, std::vector<std::vector<cv::DMatch>>& matches);
    bool triangulate_points(const std::vector<cv::Mat>& images, 
                           const std::vector<std::vector<cv::KeyPoint>>& keypoints_list,
                           const std::vector<std::vector<cv::DMatch>>& matches,
                           cv::Mat& point_cloud);  // Using cv::Mat instead of Open3D
    bool generate_mesh(const cv::Mat& point_cloud, 
                      cv::Mat& mesh);  // Using cv::Mat instead of Open3D
    bool save_3d_model(const cv::Mat& point_cloud,
                      const cv::Mat& mesh, 
                      const std::string& output_path, 
                      const std::string& format);
};

} // namespace ai3d
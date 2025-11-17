/**
 * COLMAP Integration Module
 * COLMAP을 이용한 Structure from Motion (SfM) 처리
 */

#include "image_processor.h"
#include <spdlog/spdlog.h>
#include <fstream>
#include <filesystem>
#include <string>
#include <vector>

namespace ai3d {

class COLMAPProcessor {
public:
    COLMAPProcessor(const std::string& colmap_path = "colmap")
        : colmap_path_(colmap_path) {
    }
    
    /**
     * Run COLMAP reconstruction pipeline
     * COLMAP 복원 파이프라인 실행
     */
    bool reconstruct_from_images(
        const std::vector<std::string>& image_paths,
        const std::string& output_directory,
        const std::string& session_id) {
        
        try {
            // Create output directory structure
            std::filesystem::create_directories(output_directory);
            
            std::string database_path = output_directory + "/database.db";
            std::string sparse_path = output_directory + "/sparse";
            std::string dense_path = output_directory + "/dense";
            
            // Step 1: Feature extraction
            spdlog::info("COLMAP: Extracting features...");
            if (!run_command("feature_extractor", {
                "--database_path", database_path,
                "--image_path", get_image_directory(image_paths)
            })) {
                return false;
            }
            
            // Step 2: Feature matching
            spdlog::info("COLMAP: Matching features...");
            if (!run_command("exhaustive_matcher", {
                "--database_path", database_path
            })) {
                return false;
            }
            
            // Step 3: Sparse reconstruction
            spdlog::info("COLMAP: Sparse reconstruction...");
            if (!run_command("mapper", {
                "--database_path", database_path,
                "--image_path", get_image_directory(image_paths),
                "--output_path", sparse_path
            })) {
                return false;
            }
            
            // Step 4: Dense reconstruction (optional)
            spdlog::info("COLMAP: Dense reconstruction...");
            if (!run_command("image_undistorter", {
                "--image_path", get_image_directory(image_paths),
                "--input_path", sparse_path + "/0",
                "--output_path", dense_path,
                "--output_type", "COLMAP"
            })) {
                return false;
            }
            
            if (!run_command("patch_match_stereo", {
                "--workspace_path", dense_path
            })) {
                return false;
            }
            
            if (!run_command("stereo_fusion", {
                "--workspace_path", dense_path,
                "--output_path", dense_path + "/fused.ply"
            })) {
                return false;
            }
            
            spdlog::info("COLMAP reconstruction completed for session: {}", session_id);
            return true;
            
        } catch (const std::exception& e) {
            spdlog::error("COLMAP reconstruction failed: {}", e.what());
            return false;
        }
    }
    
private:
    std::string colmap_path_;
    
    bool run_command(const std::string& command, const std::vector<std::string>& args) {
        try {
            // Build command string
            std::string cmd = colmap_path_ + " " + command;
            for (const auto& arg : args) {
                // Escape arguments with spaces
                if (arg.find(' ') != std::string::npos) {
                    cmd += " \"" + arg + "\"";
                } else {
                    cmd += " " + arg;
                }
            }
            
            spdlog::debug("Executing COLMAP command: {}", cmd);
            
            // Execute command using system()
            int result = system(cmd.c_str());
            
            if (result != 0) {
                spdlog::error("COLMAP command failed with exit code: {}", result);
                return false;
            }
            
            return true;
        } catch (const std::exception& e) {
            spdlog::error("Exception running COLMAP command: {}", e.what());
            return false;
        }
    }
    
    std::string get_image_directory(const std::vector<std::string>& image_paths) {
        if (image_paths.empty()) return "";
        
        std::filesystem::path first_path(image_paths[0]);
        return first_path.parent_path().string();
    }
};

}  // namespace ai3d

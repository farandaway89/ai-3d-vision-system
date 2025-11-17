"""
OBJ File Viewer for 3D Models
Displays OBJ files in a 3D viewer with fullscreen support
"""

import sys
import argparse
import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D

def load_obj_file(file_path):
    """Load OBJ file and extract vertices"""
    print(f"Loading OBJ file: {file_path}")

    vertices = []

    try:
        with open(file_path, 'r') as f:
            for line in f:
                # Skip comments and empty lines
                line = line.strip()
                if not line or line.startswith('#'):
                    continue

                # Parse vertex lines (start with 'v ')
                if line.startswith('v '):
                    parts = line.split()
                    if len(parts) >= 4:
                        # Extract x, y, z coordinates
                        x, y, z = float(parts[1]), float(parts[2]), float(parts[3])
                        vertices.append([x, y, z])

        vertices_array = np.array(vertices)
        print(f"Loaded {len(vertices_array)} vertices")
        return vertices_array

    except Exception as e:
        print(f"Error loading OBJ file: {e}")
        return None

def visualize_obj_matplotlib(file_path, fullscreen=True):
    """Visualize OBJ file using matplotlib"""
    print(f"Opening OBJ file with matplotlib: {file_path}")

    # Load OBJ file
    vertices = load_obj_file(file_path)
    if vertices is None or len(vertices) == 0:
        print("Failed to load OBJ file or no vertices found")
        return

    print(f"Total vertices: {len(vertices)}")

    # Create figure
    fig = plt.figure(figsize=(12, 9))
    ax = fig.add_subplot(111, projection='3d')

    # Plot vertices as scatter plot
    x = vertices[:, 0]
    y = vertices[:, 1]
    z = vertices[:, 2]

    # Use color gradient based on Z coordinate for better visualization
    colors = plt.cm.viridis((z - z.min()) / (z.max() - z.min() + 1e-10))

    ax.scatter(x, y, z, c=colors, marker='.', s=1, alpha=0.6)

    # Set labels
    ax.set_xlabel('X')
    ax.set_ylabel('Y')
    ax.set_zlabel('Z')

    # Extract filename from path
    filename = file_path.split('\\')[-1] if '\\' in file_path else file_path.split('/')[-1]
    ax.set_title(f'OBJ Model: {filename}')

    # Set equal aspect ratio
    max_range = np.array([x.max()-x.min(), y.max()-y.min(), z.max()-z.min()]).max() / 2.0
    mid_x = (x.max()+x.min()) * 0.5
    mid_y = (y.max()+y.min()) * 0.5
    mid_z = (z.max()+z.min()) * 0.5
    ax.set_xlim(mid_x - max_range, mid_x + max_range)
    ax.set_ylim(mid_y - max_range, mid_y + max_range)
    ax.set_zlim(mid_z - max_range, mid_z + max_range)

    # Set view angle
    ax.view_init(elev=20, azim=45)

    # Fullscreen mode
    if fullscreen:
        manager = plt.get_current_fig_manager()
        try:
            manager.window.state('zoomed')  # Windows
        except:
            try:
                manager.full_screen_toggle()  # Alternative method
            except:
                pass

    plt.tight_layout()
    print("Displaying 3D model...")
    plt.show()

def main():
    parser = argparse.ArgumentParser(description='Visualize OBJ 3D model files')
    parser.add_argument('--file', type=str,
                       default=r'C:\ai_3d_vision_system_windows\Boston_round_bottle_v1_L1.123cede54e29-d8c3-4fa7-9b15-6dfd241c3796\Boston_round_bottle_v1_L1.123cede54e29-d8c3-4fa7-9b15-6dfd241c3796\17188_Boston_round_(bottle)_v1.obj',
                       help='Path to OBJ file to visualize')
    parser.add_argument('--fullscreen', type=bool, default=True,
                       help='Open viewer in fullscreen mode')

    args = parser.parse_args()

    print("=" * 60)
    print("OBJ File 3D Viewer")
    print("=" * 60)
    print(f"File: {args.file}")
    print(f"Fullscreen: {args.fullscreen}")
    print("=" * 60)

    visualize_obj_matplotlib(args.file, fullscreen=args.fullscreen)

if __name__ == "__main__":
    main()

using System;
using System.Windows.Media;
using System.Windows.Media.Media3D;

namespace AI3DVisionClient.Services
{
    /// <summary>
    /// Converts Model3D to MeshGeometry3D for HelixToolkit
    /// </summary>
    public class ModelToGeometryConverter
    {
        public MeshGeometry3D? Convert(Model3D model)
        {
            if (model == null) return null;
            
            var geometry = new MeshGeometry3D();
            var positions = new Point3DCollection();
            var indices = new Int32Collection();
            var normals = new Vector3DCollection();
            var textureCoords = new PointCollection();
            
            int vertexOffset = 0;
            
            ExtractGeometry(model, positions, indices, normals, textureCoords, ref vertexOffset);
            
            if (positions.Count == 0) return null;
            
            geometry.Positions = positions;
            geometry.TriangleIndices = indices;
            if (normals.Count > 0) geometry.Normals = normals;
            if (textureCoords.Count > 0) geometry.TextureCoordinates = textureCoords;
            
            return geometry;
        }
        
        private void ExtractGeometry(Model3D model, 
            Point3DCollection positions, 
            Int32Collection indices,
            Vector3DCollection normals,
            PointCollection textureCoords,
            ref int vertexOffset)
        {
            // Check for GeometryModel3D which contains Geometry3D
            if (model is GeometryModel3D geomModel)
            {
                ExtractGeometry(geomModel.Geometry, positions, indices, normals, textureCoords, ref vertexOffset);
            }
            else if (model is Model3DGroup group)
            {
                foreach (var child in group.Children)
                {
                    ExtractGeometry(child, positions, indices, normals, textureCoords, ref vertexOffset);
                }
            }
        }
        
        private void ExtractGeometry(Geometry3D geometry, 
            Point3DCollection positions, 
            Int32Collection indices,
            Vector3DCollection normals,
            PointCollection textureCoords,
            ref int vertexOffset)
        {
            if (geometry is MeshGeometry3D mesh)
            {
                // Add positions
                foreach (var pos in mesh.Positions)
                {
                    positions.Add(pos);
                }
                
                // Add indices with offset
                foreach (var index in mesh.TriangleIndices)
                {
                    indices.Add(index + vertexOffset);
                }
                
                // Add normals if available
                if (mesh.Normals != null && mesh.Normals.Count > 0)
                {
                    foreach (var normal in mesh.Normals)
                    {
                        normals.Add(normal);
                    }
                }
                
                // Add texture coordinates if available
                if (mesh.TextureCoordinates != null && mesh.TextureCoordinates.Count > 0)
                {
                    foreach (var texCoord in mesh.TextureCoordinates)
                    {
                        textureCoords.Add(texCoord);
                    }
                }
                
                vertexOffset += mesh.Positions.Count;
            }
        }
    }
}

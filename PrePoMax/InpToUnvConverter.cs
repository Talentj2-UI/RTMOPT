using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using CaeMesh;
using CaeModel;

namespace PrePoMax
{
    /// <summary>
    /// Exports the FE mesh to a PAM-RTM compatible Universal (*.unv) file.
    /// Datasets: 2411 (nodes), 2412 (elements), 790 (node groups), 748 (shell orientations).
    /// </summary>
    public class InpToUnvConverter
    {
        private static readonly CultureInfo Inv = CultureInfo.InvariantCulture;

        private readonly FeModel _model;
        private readonly string _unvFilePath;

        public InpToUnvConverter(FeModel model, string unvFile)
        {
            _model = model;
            _unvFilePath = unvFile;
        }

        public void AConvert()
        {
            if (_model == null || _model.Mesh == null)
                throw new InvalidOperationException("No FE mesh is available to export.");
            if (_model.Mesh.Nodes == null || _model.Mesh.Nodes.Count == 0)
                throw new InvalidOperationException("The FE mesh has no nodes.");
            if (_model.Mesh.Elements == null || _model.Mesh.Elements.Count == 0)
                throw new InvalidOperationException("The FE mesh has no elements.");

            WriteUnvFile();
        }

        private void WriteUnvFile()
        {
            FeMesh mesh = _model.Mesh;
            using (StreamWriter writer = new StreamWriter(_unvFilePath, false, Encoding.ASCII))
            {
                // ----- Dataset 2411: nodes -----
                writer.WriteLine("    -1");
                writer.WriteLine("  2411");
                foreach (var entry in mesh.Nodes.OrderBy(e => e.Key))
                {
                    FeNode node = entry.Value;
                    writer.WriteLine(string.Format(Inv, "{0,10}{1,10}{2,10}{3,10}",
                                                   node.Id, 1, 1, 2));
                    writer.WriteLine(string.Format(Inv,
                        "  {0,25:0.0000000000000000E+000}{1,25:0.0000000000000000E+000}{2,25:0.0000000000000000E+000}",
                        node.X, node.Y, node.Z).Replace('E', 'D'));
                }
                writer.WriteLine("    -1");

                // ----- Dataset 2412: elements -----
                writer.WriteLine("    -1");
                writer.WriteLine("  2412");
                Dictionary<int, int> elementFeType = new Dictionary<int, int>();
                foreach (var entry in mesh.Elements.OrderBy(e => e.Key))
                {
                    FeElement el = entry.Value;
                    int feDesc = GetFeDescriptor(el);
                    int nNodes = el.NodeIds.Length;
                    int matId = 11;
                    writer.WriteLine(string.Format(Inv, "{0,10}{1,10}{2,10}{3,10}{4,10}{5,10}",
                                                   el.Id, feDesc, matId, matId, matId, nNodes));
                    writer.Write("         ");
                    for (int i = 0; i < el.NodeIds.Length; i++)
                    {
                        writer.Write(string.Format(Inv, "{0,10}", el.NodeIds[i]));
                    }
                    writer.WriteLine();
                    elementFeType[el.Id] = feDesc;
                }
                writer.WriteLine("    -1");

                // ----- Dataset 790: node groups (BC sets) -----
                if (mesh.NodeSets != null)
                {
                    int groupId = 1;
                    foreach (var entry in mesh.NodeSets)
                    {
                        FeNodeSet ns = entry.Value;
                        int[] labels = ns.Labels;
                        if (labels == null || labels.Length == 0) continue;

                        writer.WriteLine("    -1");
                        writer.WriteLine("   790");
                        writer.WriteLine(string.Format(Inv, "{0,10}{1,10}", groupId, 1));
                        string name = string.IsNullOrEmpty(entry.Key) ? "unspecified" : entry.Key;
                        if (name.Length > 40) name = name.Substring(0, 40);
                        writer.WriteLine(name);

                        // Write each node as a group entity record (PAM-RTM style)
                        foreach (int nid in labels.OrderBy(x => x))
                        {
                            writer.WriteLine(string.Format(Inv, "{0,10}{1,10} 0 0 0 0 0 0 0", nid, 0));
                            writer.WriteLine("   0.0000000000000000D+00   0.0000000000000000D+00   0.0000000000000000D+00");
                            writer.WriteLine("   0.0000000000000000D+00   0.0000000000000000D+00   0.0000000000000000D+00");
                            writer.WriteLine("         0         0         0         0         0         0");
                        }
                        writer.WriteLine("    -1");
                        groupId++;
                    }
                }

                // ----- Dataset 748: shell local orientations (identity in-plane) -----
                writer.WriteLine("    -1");
                writer.WriteLine("   748");
                foreach (var entry in mesh.Elements.OrderBy(e => e.Key))
                {
                    FeElement el = entry.Value;
                    if (!(el is LinearTriangleElement || el is LinearQuadrilateralElement ||
                          el is ParabolicTriangleElement || el is ParabolicQuadrilateralElement))
                        continue;
                    int feDesc = elementFeType[el.Id];
                    writer.WriteLine(string.Format(Inv, "{0,10}{1,10}", el.Id, feDesc));
                    writer.WriteLine("     1.000000     0.000000     0.000000     0.000000     1.000000     0.000000");
                }
                writer.WriteLine("    -1");
            }
        }

        private static int GetFeDescriptor(FeElement el)
        {
            if (el is LinearTriangleElement) return 91;
            if (el is LinearQuadrilateralElement) return 94;
            if (el is ParabolicTriangleElement) return 92;
            if (el is ParabolicQuadrilateralElement) return 95;
            if (el is LinearTetraElement) return 111;
            if (el is LinearWedgeElement) return 112;
            if (el is LinearHexaElement) return 115;
            if (el is ParabolicTetraElement) return 118;
            if (el is ParabolicWedgeElement) return 113;
            if (el is ParabolicHexaElement) return 116;
            if (el is LinearBeamElement) return 21;
            return 91;
        }
    }
}

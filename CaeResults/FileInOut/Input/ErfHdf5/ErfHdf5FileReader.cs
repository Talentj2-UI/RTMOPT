using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Text;
using CaeGlobals;
using CaeMesh;

namespace CaeResults
{
    /// <summary>
    /// Reader for PAM-RTM / ESI ERF results stored as HDF5 (.hdf5 / .erfh5).
    /// Uses a bundled Python+h5py exporter to produce a binary cache, then loads FeResults.
    /// </summary>
    public static class ErfHdf5FileReader
    {
        private const string CacheMagic = "PPMRES04";
        private const int FamilyShell = 1;
        private const int FamilyTetra = 2;
        private const int FamilyHexa = 3;
        private const int FamilyWedge = 4;

        public static FeResults Read(string fileName)
        {
            if (string.IsNullOrEmpty(fileName) || !File.Exists(fileName)) return null;

            string cacheFile = EnsureCache(fileName);
            try
            {
                return ReadCache(fileName, cacheFile);
            }
            catch (CaeException)
            {
                throw;
            }
            catch (Exception ex)
            {
                throw new CaeException("Failed to read ERF/HDF5 file '" + Path.GetFileName(fileName) + "':" +
                                      Environment.NewLine + ex.Message);
            }
        }

        /// <summary>
        /// Read only the mesh (nodes + elements) from an ERF/HDF5 file for model import.
        /// </summary>
        public static FeMesh ReadMesh(string fileName)
        {
            if (string.IsNullOrEmpty(fileName) || !File.Exists(fileName)) return null;

            string cacheFile = EnsureCache(fileName);
            try
            {
                Dictionary<int, int> lookUp;
                return ReadMeshFromCache(cacheFile, MeshRepresentation.Mesh, out lookUp);
            }
            catch (CaeException)
            {
                throw;
            }
            catch (Exception ex)
            {
                throw new CaeException("Failed to read mesh from ERF/HDF5 file '" + Path.GetFileName(fileName) + "':" +
                                      Environment.NewLine + ex.Message);
            }
        }

        private static string EnsureCache(string fileName)
        {
            string cacheFile = Path.Combine(Path.GetDirectoryName(fileName),
                                            Path.GetFileNameWithoutExtension(fileName) + ".ppmcache");
            if (!IsCacheValid(fileName, cacheFile))
                ExportWithPython(fileName, cacheFile);
            if (!File.Exists(cacheFile))
                throw new CaeException("Failed to convert ERF/HDF5 results. Ensure Python 3 and h5py are installed (pip install h5py).");
            return cacheFile;
        }

        private static bool IsCacheValid(string hdf5File, string cacheFile)
        {
            if (!File.Exists(cacheFile)) return false;
            try
            {
                using (FileStream fs = File.OpenRead(cacheFile))
                {
                    byte[] magic = new byte[8];
                    if (fs.Read(magic, 0, 8) != 8) return false;
                    if (Encoding.ASCII.GetString(magic) != CacheMagic) return false;
                }
                return File.GetLastWriteTimeUtc(cacheFile) >= File.GetLastWriteTimeUtc(hdf5File);
            }
            catch
            {
                return false;
            }
        }

        private static void ExportWithPython(string hdf5File, string cacheFile)
        {
            string script = FindExportScript();
            if (script == null)
                throw new CaeException("ERF export script erf_export.py was not found next to PrePoMax.exe.");

            string pythonExe;
            string pythonPrefixArgs;
            if (!TryFindPython(out pythonExe, out pythonPrefixArgs))
                throw new CaeException("Python 3 with h5py was not found. Install Python 3 and run: pip install h5py");

            // Remove stale cache before export
            try { if (File.Exists(cacheFile)) File.Delete(cacheFile); } catch { }

            string args = (string.IsNullOrEmpty(pythonPrefixArgs) ? "" : pythonPrefixArgs + " ")
                          + "\"" + script + "\" \"" + hdf5File + "\" \"" + cacheFile + "\"";
            var psi = new ProcessStartInfo
            {
                FileName = pythonExe,
                Arguments = args,
                UseShellExecute = false,
                RedirectStandardOutput = true,
                RedirectStandardError = true,
                CreateNoWindow = true,
                WorkingDirectory = Path.GetDirectoryName(script)
            };

            using (Process p = Process.Start(psi))
            {
                string stdout = p.StandardOutput.ReadToEnd();
                string stderr = p.StandardError.ReadToEnd();
                // Large CSMEXP / solid meshes (e.g. PANEL_POST33) can take several minutes.
                if (!p.WaitForExit(600000))
                {
                    try { p.Kill(); } catch { }
                    throw new CaeException("ERF/HDF5 export timed out (10 min). The file may be too large.");
                }
                if (p.ExitCode != 0 || !File.Exists(cacheFile))
                {
                    throw new CaeException("ERF/HDF5 export failed:" + Environment.NewLine +
                                          (string.IsNullOrWhiteSpace(stderr) ? stdout : stderr));
                }
            }
        }

        private static string FindExportScript()
        {
            string baseDir = AppDomain.CurrentDomain.BaseDirectory;
            string[] candidates = new string[]
            {
                Path.Combine(baseDir, "erf_export.py"),
                Path.Combine(baseDir, "ErfHdf5", "erf_export.py"),
                Path.Combine(baseDir, "lib", "erf_export.py"),
                Path.GetFullPath(Path.Combine(baseDir, @"..\..\..\..\CaeResults\FileInOut\Input\ErfHdf5\erf_export.py")),
                Path.GetFullPath(Path.Combine(baseDir, @"..\..\..\CaeResults\FileInOut\Input\ErfHdf5\erf_export.py")),
            };
            foreach (string c in candidates)
            {
                if (File.Exists(c)) return c;
            }
            return null;
        }

        private static bool TryFindPython(out string exe, out string prefixArgs)
        {
            exe = null;
            prefixArgs = "";
            string[] locals = new string[]
            {
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                             @"Programs\Python\Python38\python.exe"),
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                             @"Programs\Python\Python39\python.exe"),
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                             @"Programs\Python\Python310\python.exe"),
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                             @"Programs\Python\Python311\python.exe"),
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                             @"Programs\Python\Python312\python.exe"),
                @"C:\Python38\python.exe",
                @"C:\Python39\python.exe",
            };
            foreach (string local in locals)
            {
                if (File.Exists(local) && PythonHasH5py(local, ""))
                {
                    exe = local;
                    return true;
                }
            }

            string[][] candidates = new string[][]
            {
                new string[] { "py", "-3" },
                new string[] { "python", "" },
                new string[] { "python3", "" },
            };
            foreach (string[] c in candidates)
            {
                if (PythonHasH5py(c[0], c[1]))
                {
                    exe = c[0];
                    prefixArgs = c[1];
                    return true;
                }
            }
            return false;
        }

        private static bool PythonHasH5py(string exe, string prefixArgs)
        {
            try
            {
                string args = (string.IsNullOrEmpty(prefixArgs) ? "" : prefixArgs + " ")
                              + "-c \"import h5py;print(1)\"";
                var psi = new ProcessStartInfo
                {
                    FileName = exe,
                    Arguments = args,
                    UseShellExecute = false,
                    RedirectStandardOutput = true,
                    RedirectStandardError = true,
                    CreateNoWindow = true
                };
                using (Process p = Process.Start(psi))
                {
                    string o = p.StandardOutput.ReadToEnd();
                    p.WaitForExit(15000);
                    return p.ExitCode == 0 && o.Trim().StartsWith("1");
                }
            }
            catch
            {
                return false;
            }
        }

        private static FeMesh ReadMeshFromCache(string cacheFile, MeshRepresentation representation,
                                                out Dictionary<int, int> nodeIdsLookUp)
        {
            using (BinaryReader br = new BinaryReader(File.OpenRead(cacheFile)))
            {
                string magic = Encoding.ASCII.GetString(br.ReadBytes(8));
                if (magic != CacheMagic)
                    throw new CaeException("Invalid ERF cache file (expected " + CacheMagic + ").");

                int nNodes = br.ReadInt32();
                if (nNodes <= 0) throw new CaeException("ERF cache contains no nodes.");

                Dictionary<int, FeNode> nodes = new Dictionary<int, FeNode>();
                nodeIdsLookUp = new Dictionary<int, int>();
                for (int i = 0; i < nNodes; i++)
                {
                    int id = br.ReadInt32();
                    double x = br.ReadSingle();
                    double y = br.ReadSingle();
                    double z = br.ReadSingle();
                    nodes[id] = new FeNode(id, x, y, z);
                    nodeIdsLookUp[id] = nodeIdsLookUp.Count;
                }

                int family = br.ReadInt32(); // 1=shell, 2=tetra, 3=hexa, 4=wedge
                int nElems = br.ReadInt32();
                if (nElems <= 0) throw new CaeException("ERF cache contains no elements.");

                Dictionary<int, FeElement> elements = new Dictionary<int, FeElement>();
                for (int i = 0; i < nElems; i++)
                {
                    int eid = br.ReadInt32();
                    int partId = br.ReadInt32();
                    if (partId <= 0) partId = 1;
                    int nn = br.ReadInt32();
                    int[] nids = new int[nn];
                    for (int k = 0; k < nn; k++) nids[k] = br.ReadInt32();

                    List<int> valid = new List<int>();
                    foreach (int nid in nids)
                    {
                        if (nodes.ContainsKey(nid)) valid.Add(nid);
                    }

                    if (family == FamilyShell || family == 0)
                    {
                        if (valid.Count == 4 && valid[2] == valid[3]) valid.RemoveAt(3);
                        if (valid.Count == 4 && valid[0] == valid[3]) valid.RemoveAt(3);
                    }

                    FeElement el = CreateElement(family, eid, partId, valid);
                    if (el == null) continue;
                    elements[eid] = el;
                }

                if (elements.Count == 0)
                    throw new CaeException("ERF cache contains no valid elements (family=" + family + ").");

                FeMesh mesh = new FeMesh(nodes, elements, representation);
                mesh.ResetPartsColor();
                return mesh;
            }
        }

        private static FeResults ReadCache(string originalFileName, string cacheFile)
        {
            using (BinaryReader br = new BinaryReader(File.OpenRead(cacheFile)))
            {
                string magic = Encoding.ASCII.GetString(br.ReadBytes(8));
                if (magic != CacheMagic)
                    throw new CaeException("Invalid ERF cache file (expected " + CacheMagic + ").");

                int nNodes = br.ReadInt32();
                if (nNodes <= 0) throw new CaeException("ERF cache contains no nodes.");

                Dictionary<int, FeNode> nodes = new Dictionary<int, FeNode>();
                Dictionary<int, int> nodeIdsLookUp = new Dictionary<int, int>();
                for (int i = 0; i < nNodes; i++)
                {
                    int id = br.ReadInt32();
                    double x = br.ReadSingle();
                    double y = br.ReadSingle();
                    double z = br.ReadSingle();
                    nodes[id] = new FeNode(id, x, y, z);
                    nodeIdsLookUp[id] = nodeIdsLookUp.Count;
                }

                int family = br.ReadInt32(); // 1=shell, 2=tetra, 3=hexa, 4=wedge
                int nElems = br.ReadInt32();
                if (nElems <= 0) throw new CaeException("ERF cache contains no elements.");

                Dictionary<int, FeElement> elements = new Dictionary<int, FeElement>();
                Dictionary<int, List<int>> elementIdNodeIds = new Dictionary<int, List<int>>();

                for (int i = 0; i < nElems; i++)
                {
                    int eid = br.ReadInt32();
                    int partId = br.ReadInt32();
                    if (partId <= 0) partId = 1;
                    int nn = br.ReadInt32();
                    int[] nids = new int[nn];
                    for (int k = 0; k < nn; k++) nids[k] = br.ReadInt32();

                    List<int> valid = new List<int>();
                    foreach (int nid in nids)
                    {
                        if (nodes.ContainsKey(nid)) valid.Add(nid);
                    }

                    if (family == FamilyShell || family == 0)
                    {
                        if (valid.Count == 4 && valid[2] == valid[3]) valid.RemoveAt(3);
                        if (valid.Count == 4 && valid[0] == valid[3]) valid.RemoveAt(3);
                    }

                    FeElement el = CreateElement(family, eid, partId, valid);
                    if (el == null) continue;

                    elements[eid] = el;
                    elementIdNodeIds[eid] = valid;
                }

                if (elements.Count == 0)
                    throw new CaeException("ERF cache contains no valid elements (family=" + family + ").");

                FeMesh mesh = new FeMesh(nodes, elements, MeshRepresentation.Results);
                mesh.ResetPartsColor();

                FeResults results = new FeResults(originalFileName);
                results.HashName = Tools.GetRandomString(8);
                results.UnitSystem = new UnitSystem(UnitSystemType.Undefined);
                results.SetMesh(mesh, nodeIdsLookUp);

                int nStates = br.ReadInt32();
                if (nStates <= 0) throw new CaeException("ERF cache contains no result states.");

                int stepId = 1;
                for (int s = 0; s < nStates; s++)
                {
                    float time = br.ReadSingle();
                    int nFields = br.ReadInt32();
                    int incrementId = s + 1;
                    int globalInc = s + 1;

                    for (int f = 0; f < nFields; f++)
                    {
                        int nameLen = br.ReadInt32();
                        string rawName = Encoding.UTF8.GetString(br.ReadBytes(nameLen));
                        if (string.IsNullOrWhiteSpace(rawName)) rawName = "FIELD" + f.ToString();

                        byte et = br.ReadByte(); // 0 node, 1 element
                        int nComp = br.ReadInt32();
                        int nEnt = br.ReadInt32();
                        if (nComp <= 0 || nEnt < 0) throw new CaeException("Invalid field dimensions for " + rawName);

                        int[] entIds = new int[nEnt];
                        for (int i = 0; i < nEnt; i++) entIds[i] = br.ReadInt32();
                        float[][] comps = new float[nComp][];
                        for (int c = 0; c < nComp; c++) comps[c] = new float[nEnt];
                        for (int i = 0; i < nEnt; i++)
                        {
                            for (int c = 0; c < nComp; c++)
                                comps[c][i] = br.ReadSingle();
                        }

                        float[][] nodeValues = ExpandToNodal(et, nComp, entIds, comps, nodeIdsLookUp, elementIdNodeIds);

                        string fieldName;
                        string[] componentNames;
                        MapErfFieldName(rawName, nComp, out fieldName, out componentNames);
                        fieldName = NamedClass.GetErrorFreeName(fieldName);

                        FieldData fieldData = new FieldData(fieldName);
                        fieldData.Component = null;
                        fieldData.StepId = stepId;
                        fieldData.StepIncrementId = incrementId;
                        fieldData.GlobalIncrementId = globalInc;
                        fieldData.Time = time;
                        fieldData.StepType = StepTypeEnum.Static;

                        Field field = new Field(fieldName);
                        if (nComp == 1)
                        {
                            field.AddComponent(componentNames[0], nodeValues[0]);
                        }
                        else
                        {
                            DataTypeEnum dataType = FOFieldNames.GetDataType(fieldName);
                            bool isTensor = dataType == DataTypeEnum.Tensor ||
                                            (nComp == 6 && (rawName.ToUpperInvariant().Contains("STRESS") ||
                                                            rawName.ToUpperInvariant().Contains("STRAIN")));
                            if (!isTensor)
                            {
                                float[] mag = new float[nodeValues[0].Length];
                                for (int i = 0; i < mag.Length; i++)
                                {
                                    double sum = 0;
                                    for (int c = 0; c < nComp; c++) sum += nodeValues[c][i] * (double)nodeValues[c][i];
                                    mag[i] = (float)Math.Sqrt(sum);
                                }
                                field.AddComponent(FOComponentNames.All, mag, true);
                            }
                            for (int c = 0; c < nComp; c++)
                                field.AddComponent(componentNames[c], nodeValues[c]);
                        }
                        results.ReplaceOrAddField(fieldData, field);
                    }
                }

                results.Preprocess();
                return results;
            }
        }

        /// <summary>
        /// Map ESI / PAM-RTM / CSMEXP variable names onto PrePoMax FOFieldNames / FOComponentNames.
        /// </summary>
        private static void MapErfFieldName(string rawName, int nComp, out string fieldName, out string[] componentNames)
        {
            string key = (rawName ?? "").ToUpperInvariant()
                .Replace("_NOD", "").Replace("_ELE", "").Replace("_NODE", "").Replace("_ELEMENT", "")
                .Replace("_GAU", "");

            if (key.Contains("DISPLACEMENT") || key == "DISP" || key == "U")
            {
                fieldName = FOFieldNames.Disp;
                componentNames = new string[] { FOComponentNames.U1, FOComponentNames.U2, FOComponentNames.U3 };
            }
            else if (key.Contains("VELOCITY") || key == "VELO" || key == "V")
            {
                fieldName = FOFieldNames.Velo;
                componentNames = new string[] { FOComponentNames.V1, FOComponentNames.V2, FOComponentNames.V3 };
            }
            else if (key.Contains("REACTION") || key == "FORC" || key == "FORCE")
            {
                fieldName = FOFieldNames.Forc;
                componentNames = new string[] { FOComponentNames.F1, FOComponentNames.F2, FOComponentNames.F3 };
            }
            else if (key.Contains("INTERNAL_STRESS"))
            {
                // Keep distinct from STRESS when both exist in the same file
                fieldName = "INTERNAL_STRESS";
                componentNames = new string[] {
                    FOComponentNames.S11, FOComponentNames.S22, FOComponentNames.S33,
                    FOComponentNames.S12, FOComponentNames.S23, FOComponentNames.S13 };
            }
            else if (key.Contains("STRESS"))
            {
                fieldName = FOFieldNames.Stress;
                componentNames = new string[] {
                    FOComponentNames.S11, FOComponentNames.S22, FOComponentNames.S33,
                    FOComponentNames.S12, FOComponentNames.S23, FOComponentNames.S13 };
            }
            else if (key.Contains("THERMAL_STRAIN"))
            {
                fieldName = "THERMAL_STRAIN";
                componentNames = new string[] {
                    FOComponentNames.E11, FOComponentNames.E22, FOComponentNames.E33,
                    FOComponentNames.E12, FOComponentNames.E23, FOComponentNames.E13 };
            }
            else if (key.Contains("CHEMICAL_STRAIN"))
            {
                fieldName = "CHEMICAL_STRAIN";
                componentNames = new string[] {
                    FOComponentNames.E11, FOComponentNames.E22, FOComponentNames.E33,
                    FOComponentNames.E12, FOComponentNames.E23, FOComponentNames.E13 };
            }
            else if (key.Contains("EXPANSION_STRAIN"))
            {
                fieldName = "EXPANSION_STRAIN";
                componentNames = new string[] {
                    FOComponentNames.E11, FOComponentNames.E22, FOComponentNames.E33,
                    FOComponentNames.E12, FOComponentNames.E23, FOComponentNames.E13 };
            }
            else if (key.Contains("STRAIN") && !key.Contains("ENERGY"))
            {
                fieldName = FOFieldNames.ToStrain;
                componentNames = new string[] {
                    FOComponentNames.E11, FOComponentNames.E22, FOComponentNames.E33,
                    FOComponentNames.E12, FOComponentNames.E23, FOComponentNames.E13 };
            }
            else if (key.Contains("TEMPERATURE") || key == "TEMP" || key == "NDTEMP")
            {
                fieldName = FOFieldNames.NdTemp;
                componentNames = new string[] { FOComponentNames.T };
            }
            else if (key.Contains("STRAIN_ENERGY_DENSITY"))
            {
                fieldName = FOFieldNames.Ener;
                componentNames = new string[] { "VAL" };
            }
            else if (key.Contains("CURE"))
            {
                fieldName = "CURE_DEGREE";
                componentNames = new string[] { "VAL" };
            }
            else if (key.Contains("FILLING_FACTOR") || key == "FILL")
            {
                fieldName = "FILLING_FACTOR";
                componentNames = new string[] { "VAL" };
            }
            else if (key.Contains("PRESSURE") || key == "PRES")
            {
                fieldName = "PRESSURE";
                componentNames = new string[] { "VAL" };
            }
            else if (key.Contains("VISCOSITY"))
            {
                fieldName = "VISCOSITY";
                componentNames = new string[] { "VAL" };
            }
            else
            {
                fieldName = rawName;
                if (nComp <= 1) componentNames = new string[] { "VAL" };
                else if (nComp == 3)
                    componentNames = new string[] { "VAL1", "VAL2", "VAL3" };
                else if (nComp >= 6)
                    componentNames = new string[] { "VAL1", "VAL2", "VAL3", "VAL4", "VAL5", "VAL6" };
                else
                {
                    componentNames = new string[nComp];
                    for (int i = 0; i < nComp; i++) componentNames[i] = "VAL" + (i + 1);
                }
                return;
            }

            // Pad / trim component list to actual component count
            if (componentNames.Length != nComp)
            {
                string[] resized = new string[nComp];
                for (int i = 0; i < nComp; i++)
                    resized[i] = i < componentNames.Length ? componentNames[i] : ("VAL" + (i + 1));
                componentNames = resized;
            }
        }

        private static FeElement CreateElement(int family, int eid, int partId, List<int> valid)
        {
            if (valid == null || valid.Count < 3) return null;
            int[] nids = valid.ToArray();

            if (family == FamilyTetra)
            {
                if (nids.Length >= 4) return new LinearTetraElement(eid, partId, nids.Take(4).ToArray());
                return null;
            }
            if (family == FamilyHexa)
            {
                if (nids.Length >= 8) return new LinearHexaElement(eid, partId, nids.Take(8).ToArray());
                return null;
            }
            if (family == FamilyWedge)
            {
                if (nids.Length >= 6) return new LinearWedgeElement(eid, partId, nids.Take(6).ToArray());
                return null;
            }

            // Shell / unknown: decide by node count
            if (nids.Length == 3) return new LinearTriangleElement(eid, partId, nids);
            if (nids.Length == 4) return new LinearQuadrilateralElement(eid, partId, nids);
            if (nids.Length == 8) return new LinearHexaElement(eid, partId, nids);
            if (nids.Length == 6) return new LinearWedgeElement(eid, partId, nids);
            if (nids.Length >= 4) return new LinearTetraElement(eid, partId, nids.Take(4).ToArray());
            return null;
        }

        private static float[][] ExpandToNodal(byte entityType, int nComp, int[] entIds, float[][] comps,
                                               Dictionary<int, int> nodeIdsLookUp,
                                               Dictionary<int, List<int>> elementIdNodeIds)
        {
            int nNodes = nodeIdsLookUp.Count;
            float[][] nodeValues = new float[nComp][];
            for (int c = 0; c < nComp; c++) nodeValues[c] = new float[nNodes];

            if (entityType == 0)
            {
                for (int i = 0; i < entIds.Length; i++)
                {
                    int nid = entIds[i];
                    int local;
                    if (!nodeIdsLookUp.TryGetValue(nid, out local)) continue;
                    for (int c = 0; c < nComp; c++) nodeValues[c][local] = comps[c][i];
                }
            }
            else
            {
                float[] counts = new float[nNodes];
                for (int i = 0; i < entIds.Length; i++)
                {
                    int eid = entIds[i];
                    List<int> nids;
                    if (!elementIdNodeIds.TryGetValue(eid, out nids)) continue;
                    foreach (int nid in nids)
                    {
                        int local;
                        if (!nodeIdsLookUp.TryGetValue(nid, out local)) continue;
                        for (int c = 0; c < nComp; c++) nodeValues[c][local] += comps[c][i];
                        counts[local] += 1f;
                    }
                }
                for (int i = 0; i < nNodes; i++)
                {
                    if (counts[i] > 0)
                    {
                        for (int c = 0; c < nComp; c++) nodeValues[c][i] /= counts[i];
                    }
                }
            }
            return nodeValues;
        }
    }
}

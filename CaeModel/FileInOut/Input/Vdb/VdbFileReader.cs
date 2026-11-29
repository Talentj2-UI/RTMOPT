using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using CaeGlobals;
using CaeMesh;
using CaeResults;

namespace FileInOut.Input
{
    /// <summary>
    /// Import ESI Visual-Environment / Visual-RTM .vdb preprocessing models.
    ///
    /// .vdb is a proprietary ModelDB object database (not OpenVDB). Node coordinates
    /// are not stored as plain IEEE floats and require the VE runtime (vdb.dll) to decode.
    /// When a companion *_RESULT.erfh5 (or matching .erfh5/.hdf5) exists beside the .vdb
    /// (or in the parent folder), the mesh is loaded from that ERF file.
    /// VE 13.5 / 18.0 / other versions are all accepted — version is metadata only.
    /// </summary>
    [Serializable]
    public static class VdbFileReader
    {
        public static FeMesh Read(string fileName)
        {
            if (string.IsNullOrEmpty(fileName) || !File.Exists(fileName)) return null;

            VdbHeader header = ReadHeader(fileName);
            string erfFile = FindCompanionErf(fileName);
            if (erfFile == null)
            {
                throw new CaeException(
                    "Cannot decode mesh from '" + Path.GetFileName(fileName) + "' without a companion result file." +
                    Environment.NewLine +
                    "Put '*_RESULT.erfh5' (or .hdf5) next to the .vdb (or in the parent folder) and try again." +
                    Environment.NewLine +
                    "VE 13.5 / 18.0 and other Visual-Environment versions are supported; " +
                    "the .vdb itself is a proprietary ModelDB and needs the matching ERF mesh export." +
                    FormatHeaderNote(header));
            }

            FeMesh mesh = ErfHdf5FileReader.ReadMesh(erfFile);
            if (mesh == null)
                throw new CaeException("Failed to read mesh from companion file '" + Path.GetFileName(erfFile) + "'.");
            return mesh;
        }

        public static string FindCompanionErf(string vdbFileName)
        {
            if (string.IsNullOrEmpty(vdbFileName)) return null;
            string dir = Path.GetDirectoryName(vdbFileName);
            string baseName = Path.GetFileNameWithoutExtension(vdbFileName);
            if (string.IsNullOrEmpty(dir) || string.IsNullOrEmpty(baseName)) return null;

            // Same folder, then parent folder (common for Reference\01b\Case.vdb + Reference\Case_RESULT.erfh5)
            string parent = Directory.GetParent(dir) != null ? Directory.GetParent(dir).FullName : null;
            string[] searchDirs = parent == null
                ? new string[] { dir }
                : new string[] { dir, parent };

            foreach (string searchDir in searchDirs)
            {
                string hit = FindCompanionErfInDirectory(searchDir, baseName);
                if (hit != null) return hit;
            }
            return null;
        }

        private static string FindCompanionErfInDirectory(string dir, string baseName)
        {
            string[] candidates = new string[]
            {
                Path.Combine(dir, baseName + "_RESULT.erfh5"),
                Path.Combine(dir, baseName + "_RESULT.hdf5"),
                Path.Combine(dir, baseName + "_RESULT.h5"),
                Path.Combine(dir, baseName + ".erfh5"),
                Path.Combine(dir, baseName + ".hdf5"),
                Path.Combine(dir, baseName + ".h5"),
                Path.Combine(dir, baseName + "RESULT.erfh5"),
            };
            foreach (string c in candidates)
            {
                if (File.Exists(c)) return c;
            }

            try
            {
                List<string> fuzzy = new List<string>();
                fuzzy.AddRange(Directory.GetFiles(dir, baseName + "*RESULT*.erfh5"));
                fuzzy.AddRange(Directory.GetFiles(dir, baseName + "*RESULT*.hdf5"));
                fuzzy.AddRange(Directory.GetFiles(dir, baseName + "*RESULT*.h5"));
                fuzzy.Sort(StringComparer.OrdinalIgnoreCase);
                if (fuzzy.Count > 0) return fuzzy[0];
            }
            catch { }

            return null;
        }

        private static string FormatHeaderNote(VdbHeader header)
        {
            if (header == null) return "";
            List<string> parts = new List<string>();
            if (!string.IsNullOrEmpty(header.VeVersion))
                parts.Add("detected VE " + header.VeVersion);
            if (!string.IsNullOrEmpty(header.Application))
                parts.Add("app " + header.Application);
            if (parts.Count == 0) return "";
            return Environment.NewLine + "(Info: " + string.Join(", ", parts.ToArray()) + " — not an error.)";
        }

        public static VdbHeader ReadHeader(string fileName)
        {
            VdbHeader header = new VdbHeader();
            try
            {
                using (FileStream fs = File.OpenRead(fileName))
                {
                    int n = (int)Math.Min(4096, fs.Length);
                    byte[] buf = new byte[n];
                    int read = fs.Read(buf, 0, n);
                    string ascii = Encoding.ASCII.GetString(buf, 0, read);
                    header.HasVeAppInfo = ascii.Contains("VE_APP_INFO");
                    int idx = ascii.IndexOf("File saved in", StringComparison.Ordinal);
                    if (idx >= 0)
                    {
                        int end = ascii.IndexOf('\0', idx);
                        if (end < 0) end = Math.Min(ascii.Length, idx + 180);
                        header.Summary = ascii.Substring(idx, end - idx).Trim();
                        int ve = header.Summary.IndexOf("VISUAL-ENVIRONMENT", StringComparison.OrdinalIgnoreCase);
                        if (ve >= 0)
                        {
                            string rest = header.Summary.Substring(ve + "VISUAL-ENVIRONMENT".Length).TrimStart();
                            int sp = rest.IndexOf(' ');
                            header.VeVersion = sp > 0 ? rest.Substring(0, sp) : rest;
                        }
                        int app = header.Summary.IndexOf("application ", StringComparison.OrdinalIgnoreCase);
                        if (app >= 0)
                        {
                            string rest = header.Summary.Substring(app + "application ".Length);
                            int on = rest.IndexOf(" on ", StringComparison.OrdinalIgnoreCase);
                            header.Application = on > 0 ? rest.Substring(0, on).Trim() : rest.Trim();
                        }
                    }
                }
            }
            catch
            {
                // header is best-effort
            }
            return header;
        }

        public class VdbHeader
        {
            public bool HasVeAppInfo;
            public string Summary;
            public string VeVersion;
            public string Application;
        }
    }
}

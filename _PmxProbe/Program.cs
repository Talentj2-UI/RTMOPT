using System;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Runtime.Serialization.Formatters.Binary;
using System.Text;
using CaeGlobals;
using CaeModel;
using CaeResults;
using PrePoMax;

class Program
{
    static Stream Decompress(Stream input)
    {
        var output = new MemoryStream();
        using (var d = new DeflateStream(input, CompressionMode.Decompress, true))
            d.CopyTo(output);
        output.Position = 0;
        return output;
    }

    static void Main(string[] args)
    {
        string file = args.Length > 0 ? args[0]
            : @"D:\07-Nanjing\08-RTM\BM\5-VDB-testing\DCase01\Case_01b.vdb.pmx";
        try
        {
            byte[] vb = new byte[32];
            using (var fs = new FileStream(file, FileMode.Open, FileAccess.Read))
            {
                fs.Read(vb, 0, 32);
                string ver = Encoding.ASCII.GetString(vb).TrimEnd('\0');
                Console.WriteLine("ver=[" + ver + "]");

                using (var br = new BinaryReader(Decompress(fs)))
                {
                    object[] data = Tools.LoadDumpFromFile<object[]>(br);
                    Console.WriteLine("dump OK len=" + data.Length);
                    var tmp = (Controller)data[0];
                    FeModel model = tmp.Model;
                    Console.WriteLine("geomParts=" + (model.Geometry == null ? -1 : model.Geometry.Parts.Count));
                    Console.WriteLine("meshParts=" + (model.Mesh == null ? -1 : model.Mesh.Parts.Count));

                    // version parse
                    var versions = ver.Split(new[] { " ", ".", "v" }, StringSplitOptions.RemoveEmptyEntries);
                    var nums = new System.Collections.Generic.List<int>();
                    foreach (var t in versions)
                    {
                        int n;
                        if (int.TryParse(t, out n)) nums.Add(n);
                    }
                    int major = 0, minor = 0, build = 0;
                    if (nums.Count >= 3) { major = nums[nums.Count - 3]; minor = nums[nums.Count - 2]; build = nums[nums.Count - 1]; }
                    else if (nums.Count == 2) { major = nums[0]; minor = nums[1]; }
                    int version = major * 1000000 + minor * 1000 + build;
                    Console.WriteLine("parsedVersion=" + version);

                    FeModel.ReadFromFile(model, br, version);
                    Console.WriteLine("FeModel.ReadFromFile OK nodes=" +
                        (model.Mesh != null && model.Mesh.Nodes != null ? model.Mesh.Nodes.Count.ToString() : "n/a"));

                    // results
                    FieldInfo fi = typeof(Controller).GetField("_allResults", BindingFlags.NonPublic | BindingFlags.Instance);
                    var allResults = (ResultsCollection)fi.GetValue(tmp);
                    ResultsCollection.ReadFromFile(allResults, br, version);
                    Console.WriteLine("ResultsCollection.ReadFromFile OK");
                    model.UpdateMeshPartsElementTypes();
                    Console.WriteLine("UpdateMeshPartsElementTypes OK");
                }
            }
            Console.WriteLine("ALL OK");
        }
        catch (Exception ex)
        {
            Console.WriteLine("FAIL: " + ex);
            Environment.Exit(1);
        }
    }
}

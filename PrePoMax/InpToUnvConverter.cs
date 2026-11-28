using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Reflection;
using System.Text;
using System.Windows.Forms;
using System.Xml.Linq;
using CaeGlobals;
using CaeMesh;
using CaeModel;

namespace PrePoMax
{
    /*
     * string inpFilePath = "path/to/inp/file";
     * string unvFilePath = "path/to/unv/file";
     * InpToUnvConverter converter = new InpToUnvConverter(inpFilePath, 
     * unvFilePath);converter.Convert();
    */

    public class InpToUnvConverter
    {
        private string unvFilePath;
        private string inpFilePath;
        private string unvType;
        private FeModel nModel;
        private List<UnvNode> UnvNodes;
        private List<UnvElement> UnvElements;

        public InpToUnvConverter(FeModel AModel, string AUnvFile)
        {
            this.nModel = AModel;
            //this.inpFilePath = AinpFile;
            this.unvFilePath = AUnvFile;
            this.UnvNodes = new List<UnvNode>();
            this.UnvElements = new List<UnvElement>();
        }

        private static int StringToInt(string str) 
        { 
            int result; 
            str = str.Replace(",", "");
            int.TryParse(str, out result); 
            return result;
        }

        private static double StrToDouble(string str)
        {
            str = str.Replace(",", "");
            double result;
            result = double.Parse(str); 
            return result;
        }

        private void ReadUnvNode()
        {
            /*using (StreamReader reader = new StreamReader(inpFilePath))
            {
                string line;
                while ((line = reader.ReadLine()) != null)
                {
                    string[] tokens = line.Split(new char[] { ' ', '\t' }, StringSplitOptions.RemoveEmptyEntries);
                    if (tokens.Length == 0)
                    {
                        continue;
                    }
                    if (tokens[0].Replace(",", "") == "*Node")
                    {
                        while ((line = reader.ReadLine()) != null && line.Trim() != "")
                        {
                            tokens = line.Split(new char[] { ' ', '\t', ',' }, StringSplitOptions.RemoveEmptyEntries);
                            
                            if (tokens[0].Replace(",", "") == "*ELEMENT")
                            {
                                //reader.Close();
                                continue;
                            }
                            if (tokens.Length == 4)
                            {
                                try
                                {
                                    int id = StringToInt(tokens[0]);
                                    double x = StrToDouble(tokens[1]);
                                    double y = StrToDouble(tokens[2]);
                                    double z = StrToDouble(tokens[3]);
                                    UnvNodes.Add(new UnvNode(id, x, y, z));
                                }
                                catch (Exception e)
                                {
                                    //string s = "Error: ";
                                }
                            }
                        }
                    }
                }
                reader.Close();
            }*/

            FeNode node;
            Dictionary<int, FeNode> Fnodes = nModel.Mesh.Nodes;
            foreach (var entry in Fnodes)
            {
                node = entry.Value;
                int id  = node.Id+1;
                double x = node.X;
                double y = node.Y;
                double z = node.Z;

                UnvNodes.Add(new UnvNode(id, x, y, z));
            }
        }

        private void ReadUnvElement()
        {
            /*using (StreamReader reader = new StreamReader(inpFilePath))
            {
                string line;
                while ((line = reader.ReadLine()) != null)
                {
                    string[] tokens = line.Split(new char[] { ' ', '\t', ',' }, StringSplitOptions.RemoveEmptyEntries);
                    if (tokens.Length == 0)
                    {
                        continue;
                    }
                    if (tokens[0].Replace(",", "") == "*ELEMENT")
                    {
                        while ((line = reader.ReadLine()) != null && line.Trim() != "")
                        {
                            tokens = line.Split(new char[] { ' ', '\t', ',' }, StringSplitOptions.RemoveEmptyEntries);

                            if ((tokens[0].Replace(",", "") == "*End") )
                            {
                                //reader.Close();
                                continue;
                            }
                            try
                            {
                                int id = StringToInt(tokens[0]);
                                int type = StringToInt(tokens[1]);

                                int[] nodeIds = new int[tokens.Length - 2];

                                for (int j = 2; j < tokens.Length; j++)
                                {
                                    nodeIds[j - 2] = StringToInt(tokens[j]);
                                }
                                UnvElements.Add(new UnvElement(id, type, nodeIds));
                            }
                            catch (Exception ex)
                            {
                                ExceptionTools.Show(this, ex);
                            }
                        }
                    }
                }
                reader.Close();
            }*/            

            StringBuilder sb = new StringBuilder();
            Dictionary<int, FeElement> elements = nModel.Mesh.Elements;
            Dictionary<string, List<FeElement>> elementTypes = new Dictionary<string, List<FeElement>>();
            // get separate lists of element types
            foreach (var entry in elements)
            {
                // Shell
                if (entry.Value is LinearTriangleElement)
                {
                    if (elementTypes.ContainsKey("S3")) elementTypes["S3"].Add(entry.Value);
                    else elementTypes.Add("S3", new List<FeElement>() { entry.Value });
                }
                else if (entry.Value is LinearQuadrilateralElement)
                {
                    if (elementTypes.ContainsKey("S4")) elementTypes["S4"].Add(entry.Value);
                    else elementTypes.Add("S4", new List<FeElement>() { entry.Value });
                }
                else if (entry.Value is ParabolicTriangleElement)
                {
                    if (elementTypes.ContainsKey("STRI65")) elementTypes["STRI65"].Add(entry.Value);
                    else elementTypes.Add("STRI65", new List<FeElement>() { entry.Value });
                }
                else if (entry.Value is ParabolicQuadrilateralElement)
                {
                    if (elementTypes.ContainsKey("S8R")) elementTypes["S8R"].Add(entry.Value);
                    else elementTypes.Add("S8R", new List<FeElement>() { entry.Value });
                }
                // Solid
                else if (entry.Value is LinearTetraElement)
                {
                    if (elementTypes.ContainsKey("C3D4")) elementTypes["C3D4"].Add(entry.Value);
                    else elementTypes.Add("C3D4", new List<FeElement>() { entry.Value });
                }
                else if (entry.Value is LinearWedgeElement)
                {
                    if (elementTypes.ContainsKey("C3D6")) elementTypes["C3D6"].Add(entry.Value);
                    else elementTypes.Add("C3D6", new List<FeElement>() { entry.Value });
                }
                else if (entry.Value is LinearHexaElement)
                {
                    if (elementTypes.ContainsKey("C3D8")) elementTypes["C3D8"].Add(entry.Value);
                    else elementTypes.Add("C3D8", new List<FeElement>() { entry.Value });
                }
                else if (entry.Value is ParabolicTetraElement)
                {
                    if (elementTypes.ContainsKey("C3D10")) elementTypes["C3D10"].Add(entry.Value);
                    else elementTypes.Add("C3D10", new List<FeElement>() { entry.Value });
                }
                else if (entry.Value is ParabolicWedgeElement)
                {
                    if (elementTypes.ContainsKey("C3D15")) elementTypes["C3D15"].Add(entry.Value);
                    else elementTypes.Add("C3D15", new List<FeElement>() { entry.Value });
                }
                else
                    throw new NotImplementedException();
            }
            // write elements by type
            int count;
            foreach (var entry in elementTypes)
            {
                //sb.Append("*ELEMENT, TYPE=").AppendLine(entry.Key);
                unvType = ReadUnvElementType(entry.Key);

                foreach (FeElement element in entry.Value)
                {
                    sb.AppendFormat("{0}", element.Id + 1);
                    count = 1;
                    foreach (int nodeId in element.NodeIds)
                    {
                        count++;
                        if (count == 17)        // 16 entries per line; 17th entry goes in new line
                        {
                            sb.AppendLine();
                            sb.Append(nodeId + 1);
                        }
                        else
                            sb.AppendFormat(", {0}", nodeId + 1);

                    }
                    sb.AppendLine();
                }
            }

            string str = sb.ToString();
            string[] strArray = str.Split('\n'); 
            List<string> strList = new List<string>();
            strList.AddRange(strArray);
            string line = "";

            for (int i = 0; i <= strList.Count-1; i++)
            {
                line = strList[i];
                if (line.Length > 0)
                {
                    string[] tokens = line.Split(new char[] { ' ', '\t', ',' }, StringSplitOptions.RemoveEmptyEntries);
                    try
                    {
                        int id = StringToInt(tokens[0]);
                        int type = StringToInt(tokens[1]);

                        int[] nodeIds = new int[tokens.Length - 2];

                        for (int j = 2; j < tokens.Length; j++)
                        {
                            nodeIds[j - 2] = StringToInt(tokens[j]);
                        }
                        UnvElements.Add(new UnvElement(id, type, nodeIds));
                    }
                    catch (Exception ex)
                    {
                        ExceptionTools.Show(this, ex);
                    }
                }
            }           
        }

        private string ReadUnvElementType(string strkey)
        {
            string sTrpe = "";
            if (strkey == "S3")
            {
                sTrpe = "91";
            }
            else if (strkey == "S4")
            {
                sTrpe = "94";
            }
            else if (strkey == "STRI65")
            {
                sTrpe = "93";
            }
            else if (strkey == "S8R")
            {
                sTrpe = "30";
            }
            else if (strkey == "C3D4")
            {
                sTrpe = "111";
            }
            else if (strkey == "C3D6")
            {
                sTrpe = "111";
            }
            else if (strkey == "C3D8")
            {
                sTrpe = "111";
            }
            else if (strkey == "C3D10")
            {
                sTrpe = "111";
            }
            else if (strkey == "C3D15")
            {
                sTrpe = "111";
            }

            return sTrpe;
        }

        private void WriterUnvFile()
        {
            // 写入 unv 文件
            using (StreamWriter writer = new StreamWriter(unvFilePath))
            {
                string strval1 = "", strval2 = "",tmp = "";

                writer.WriteLine("    -1");
                writer.WriteLine("  2411");
                foreach (UnvNode node in UnvNodes)
                {
                    tmp = "         1         1         2";
                    strval1 = "    " + node.Id.ToString() + tmp;
                    strval2 = "  " + node.X.ToString("E") + " " + node.Y.ToString("E") + " " + node.Z.ToString("E");
                    writer.WriteLine(strval1);
                    writer.WriteLine(strval2);
                }
                writer.WriteLine("    -1");
                writer.WriteLine("    -1");
                writer.WriteLine("  2412");
                foreach (UnvElement element in UnvElements)
                {
                    int type = element.Type;
                    int[] nodeIds = element.NodeIds;
                    int nLength = nodeIds.Length+1;
                    
                    tmp = "       " + unvType + "         1         1         1         " + nLength.ToString(); 
                    strval1 = "    " + element.Id.ToString() + tmp;
                    strval2 = "    " + type.ToString();
                    for (int i = 0; i <= nLength - 2; i++)
                    {
                        strval2 = strval2 + "    " + nodeIds[i].ToString();
                    }
                    writer.WriteLine(strval1);
                    writer.WriteLine(strval2);
                }
                writer.WriteLine("    -1"); 
                writer.WriteLine("    -1"); 
                writer.WriteLine("   748");
                writer.WriteLine("    -1");
                writer.Close();
            }            
        }

        public void AConvert()
        {
            ReadUnvNode();
            ReadUnvElement();
            WriterUnvFile();
            if (File.Exists(unvFilePath))
            {
                MessageBox.Show(" UNV文件保存成功","提示");
            }
            else
            {
                MessageBox.Show(" UNV文件保存失败", "提示");
            }
        }

        private class UnvNode
        {
            public int Id;
            public double X;
            public double Y;
            public double Z;
            public UnvNode(int id, double x, double y, double z)
            {
                this.Id = id;
                this.X = x;
                this.Y = y;
                this.Z = z;
            }

        }

        private class UnvElement
        {
            public int Id;
            public int Type;
            public int[] NodeIds;

            public UnvElement(int id, int type, int[] nodeIds)
            {
                this.Id = id;
                this.Type = type;
                this.NodeIds = nodeIds;
            }
        }
    }
}
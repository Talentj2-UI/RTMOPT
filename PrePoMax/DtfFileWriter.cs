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
    /// Writes a PAM-RTM *.dtf calculation/property file from the current FE model.
    /// Layout matches ESI PAM-RTM .dtf samples (generator / General_Parameters / material / zone / group / solvers).
    /// </summary>
    public static class DtfFileWriter
    {
        private static readonly CultureInfo Inv = CultureInfo.InvariantCulture;

        public static void Write(FeModel model, string dtfFileName)
        {
            if (model == null) throw new ArgumentNullException("model");
            if (string.IsNullOrEmpty(dtfFileName)) throw new ArgumentNullException("dtfFileName");

            string geometryName = Path.GetFileNameWithoutExtension(dtfFileName) + ".unv";
            StringBuilder sb = new StringBuilder(64 * 1024);

            sb.AppendLine("generator : \"PrePoMax / PAM-RTM\";");
            sb.AppendLine("format_version : 2004;");
            sb.AppendFormat(Inv, "date : \"{0}\";{1}", DateTime.Now.ToString("ddd MMM dd HH:mm:ss yyyy", Inv), Environment.NewLine);
            sb.AppendLine("injected_resin : \"Default Resin\";");

            WriteGeneralParameters(sb, geometryName);
            WriteDefaultResin(sb);
            WriteDefaultFabric(sb);
            WriteDefaultMold(sb);
            WriteZones(sb, model);
            WriteGroups(sb, model);
            WriteSolverBlocks(sb);

            File.WriteAllText(dtfFileName, sb.ToString(), Encoding.ASCII);
        }

        private static void WriteGeneralParameters(StringBuilder sb, string geometryName)
        {
            sb.AppendLine("General_Parameters {");
            sb.AppendFormat(Inv, "\tgeometry_file : \"{0}\";{1}", geometryName, Environment.NewLine);
            sb.AppendLine("\tsimulation_type : isothermal_filling;");
            sb.AppendLine("\toutput_format : erf;");
            sb.AppendLine("\tsampling_period : 5;");
            sb.AppendLine("\trecover_sampling_period : 50;");
            sb.AppendLine("\tmax_experiment_time : 1.000000E+009;");
            sb.AppendLine("\tfixed_dt_max : 1.000000E+025;");
            sb.AppendLine("\tmax_nb_steps : 100000;");
            sb.AppendLine("\toverfill_factor : 1.200000E+000;");
            sb.AppendLine("\tuse_gravity : 0;");
            sb.AppendLine("\tgravity_x : 0.000000E+000;");
            sb.AppendLine("\tgravity_y : 0.000000E+000;");
            sb.AppendLine("\tgravity_z : -1.000000E+000;");
            sb.AppendLine("\tgravity_norm : 9.800000E+000;");
            sb.AppendLine("\tuse_air_entrapment : 0;");
            sb.AppendLine("\tmin_elts_air_entrapment : 3;");
            sb.AppendLine("\tuse_kinetic : 0;");
            sb.AppendLine("\tinitial_fibers_temperature : 3.000000E+002;");
            sb.AppendLine("\tinitial_mold_temperature : 3.000000E+002;");
            sb.AppendLine("\tinitial_resin_cure : 1.000000E-005;");
            sb.AppendLine("\tsave_filling : 0;");
            sb.AppendLine("\tsave_filling_compact : 1;");
            sb.AppendLine("\tsave_pressure : 1;");
            sb.AppendLine("\tsave_porosity : 0;");
            sb.AppendLine("\tsave_fiber_content : 0;");
            sb.AppendLine("\tsave_thickness : 0;");
            sb.AppendLine("\tsave_permeability : 0;");
            sb.AppendLine("\tsave_velocity : 0;");
            sb.AppendLine("\tsave_temperature : 0;");
            sb.AppendLine("\tsave_curing : 0;");
            sb.AppendLine("\tsave_exothermy : 0;");
            sb.AppendLine("\tsave_closing_force : 0;");
            sb.AppendLine("\tuse_local_thickness_file : 0;");
            sb.AppendLine("\tuse_local_porosity_file : 0;");
            sb.AppendLine("\tuse_local_permeability_files : 0;");
            sb.AppendLine("\tuse_temperature_dof_file : 0;");
            sb.AppendLine("\ttemperature_dof_file : \"\";");
            sb.AppendLine("\tuse_extent_of_cure_dof_file : 0;");
            sb.AppendLine("\textent_of_cure_dof_file : \"\";");
            sb.AppendLine("}");
        }

        private static void WriteConstantFunction(StringBuilder sb, string name, double value)
        {
            sb.AppendFormat(Inv, "\t{0} {{{1}", name, Environment.NewLine);
            sb.AppendLine("\t\tfamily : function;");
            sb.AppendLine("\t\tname : noname;");
            sb.AppendLine("\t\tnb_ind_vars : 1;");
            sb.AppendLine("\t\ttype : Constant;");
            sb.AppendFormat(Inv, "\t\tC : {0:0.000000E+000};{1}", value, Environment.NewLine);
            sb.AppendLine("\t}");
        }

        private static void WriteDefaultResin(StringBuilder sb)
        {
            sb.AppendLine("material {");
            sb.AppendLine("\tname : \"Default Resin\";");
            sb.AppendLine("\tfamily : material;");
            sb.AppendLine("\ttype : resin;");
            sb.AppendLine("\tdensity : 0.700000;");
            sb.AppendLine("\tnb_vars_specific_heat : 0;");
            WriteConstantFunction(sb, "specific_heat", 1.5e3);
            sb.AppendLine("\tnb_vars_thermal_conductivity_K1 : 0;");
            WriteConstantFunction(sb, "thermal_conductivity_k1", 0.9);
            sb.AppendLine("\tnb_vars_thermal_conductivity_K2 : 0;");
            WriteConstantFunction(sb, "thermal_conductivity_k2", 0.9);
            sb.AppendLine("\tnb_vars_thermal_conductivity_K3 : 0;");
            WriteConstantFunction(sb, "thermal_conductivity_k3", 0.9);
            sb.AppendLine("\tnb_vars_viscosity : 0;");
            WriteConstantFunction(sb, "viscosity_func", 0.1);
            sb.AppendLine("}");
        }

        private static void WriteDefaultFabric(StringBuilder sb)
        {
            sb.AppendLine("material {");
            sb.AppendLine("\tname : \"Default Fabric\";");
            sb.AppendLine("\tfamily : material;");
            sb.AppendLine("\ttype : fabric;");
            sb.AppendLine("\tdensity : 1.000000;");
            sb.AppendLine("\tnb_vars_specific_heat : 0;");
            WriteConstantFunction(sb, "specific_heat", 7.0e2);
            sb.AppendLine("\tnb_vars_thermal_conductivity_K1 : 0;");
            WriteConstantFunction(sb, "thermal_conductivity_k1", 0.1);
            sb.AppendLine("\tnb_vars_thermal_conductivity_K2 : 0;");
            WriteConstantFunction(sb, "thermal_conductivity_k2", 0.1);
            sb.AppendLine("\tnb_vars_thermal_conductivity_K3 : 0;");
            WriteConstantFunction(sb, "thermal_conductivity_k3", 0.1);
            WriteConstantFunction(sb, "permeability_curve_k1", 1.0e-9);
            WriteConstantFunction(sb, "permeability_curve_k2", 1.0e-10);
            WriteConstantFunction(sb, "permeability_curve_k3", 1.0e-9);
            sb.AppendLine("\tnatural_thickness : 5.000000E-003;");
            sb.AppendLine("\tsuperficial_density : 0.000000E+000;");
            sb.AppendLine("}");
        }

        private static void WriteDefaultMold(StringBuilder sb)
        {
            sb.AppendLine("material {");
            sb.AppendLine("\tname : \"Default Mold\";");
            sb.AppendLine("\tfamily : material;");
            sb.AppendLine("\ttype : mold;");
            sb.AppendLine("\tdensity : 1.000000;");
            sb.AppendLine("\tnb_vars_specific_heat : 0;");
            WriteConstantFunction(sb, "specific_heat", 7.0e2);
            sb.AppendLine("\tnb_vars_thermal_conductivity_K1 : 0;");
            WriteConstantFunction(sb, "thermal_conductivity_k1", 0.1);
            sb.AppendLine("\tnb_vars_thermal_conductivity_K2 : 0;");
            WriteConstantFunction(sb, "thermal_conductivity_k2", 0.1);
            sb.AppendLine("\tnb_vars_thermal_conductivity_K3 : 0;");
            WriteConstantFunction(sb, "thermal_conductivity_k3", 0.1);
            sb.AppendLine("}");
        }

        private static void WriteZones(StringBuilder sb, FeModel model)
        {
            FeMesh mesh = model.Mesh;
            int zoneId = 1;
            if (mesh != null && mesh.Parts != null && mesh.Parts.Count > 0)
            {
                foreach (var entry in mesh.Parts)
                {
                    string partName = entry.Key;
                    // Prefer numeric suffix from names like PART_2 / zone_11
                    int id = zoneId;
                    string digits = new string(partName.Where(char.IsDigit).ToArray());
                    if (digits.Length > 0) int.TryParse(digits, out id);
                    if (id <= 0) id = zoneId;

                    sb.AppendFormat(Inv, "zone_{0} {{{1}", id, Environment.NewLine);
                    sb.AppendLine("\tfamily : zone;");
                    sb.AppendFormat(Inv, "\tzone_id : {0};{1}", id, Environment.NewLine);
                    sb.AppendFormat(Inv, "\tzone_name : \"{0}\";{1}", Escape(partName), Environment.NewLine);
                    sb.AppendLine("\tmaterial_name : \"Default Fabric\";");
                    sb.AppendLine("\tzone_porosity : 0.500000;");
                    sb.AppendLine("\tshell_thickness : 0.005000;");
                    sb.AppendLine("}");
                    zoneId++;
                }
            }
            else
            {
                sb.AppendLine("zone_1 {");
                sb.AppendLine("\tfamily : zone;");
                sb.AppendLine("\tzone_id : 1;");
                sb.AppendLine("\tzone_name : \"noname\";");
                sb.AppendLine("\tmaterial_name : \"Default Fabric\";");
                sb.AppendLine("\tzone_porosity : 0.500000;");
                sb.AppendLine("\tshell_thickness : 0.005000;");
                sb.AppendLine("}");
            }
        }

        private static void WriteGroups(StringBuilder sb, FeModel model)
        {
            FeMesh mesh = model.Mesh;
            int groupId = 1;
            bool any = false;

            if (mesh != null && mesh.NodeSets != null)
            {
                foreach (var entry in mesh.NodeSets)
                {
                    string name = entry.Key;
                    string lower = name.ToLowerInvariant();
                    string groupType = "pressure";
                    if (lower.Contains("vent") || lower.Contains("outlet") || lower.Contains("bc3"))
                        groupType = "vent";
                    else if (lower.Contains("inj") || lower.Contains("inlet") || lower.Contains("bc1") || lower.Contains("press"))
                        groupType = "pressure";

                    WriteGroup(sb, name, groupId, groupType,
                               groupType == "pressure" ? 2.0e5 : 1.0e5,
                               1.0);
                    groupId++;
                    any = true;
                }
            }

            if (!any)
            {
                // Minimal default inlet / vent so the .dtf is a valid PAM-RTM property file.
                WriteGroup(sb, "inlet", 1, "pressure", 2.0e5, 1.0);
                WriteGroup(sb, "vent", 3, "vent", 1.0e5, 1.0);
            }
        }

        private static void WriteGroup(StringBuilder sb, string name, int id, string groupType,
                                       double pressure, double state)
        {
            sb.AppendLine("group {");
            sb.AppendLine("\tfamily : group;");
            sb.AppendFormat(Inv, "\tgroup_name : \"{0}\";{1}", Escape(name), Environment.NewLine);
            sb.AppendFormat(Inv, "\tgroup_id : {0};{1}", id, Environment.NewLine);
            sb.AppendFormat(Inv, "\tgroup_type : {0};{1}", groupType, Environment.NewLine);

            sb.AppendLine("\t{");
            sb.AppendLine("\t\tfamily : group_coefficient;");
            sb.AppendLine("\t\tname : Pressure;");
            sb.AppendLine("\t\tcurve {");
            sb.AppendLine("\t\t\tfamily : function;");
            sb.AppendLine("\t\t\tname : noname;");
            sb.AppendLine("\t\t\tnb_ind_vars : 1;");
            sb.AppendLine("\t\t\ttype : Constant;");
            sb.AppendFormat(Inv, "\t\t\tC : {0:0.000000E+000};{1}", pressure, Environment.NewLine);
            sb.AppendLine("\t\t}");
            sb.AppendLine("\t}");

            if (groupType == "pressure")
            {
                sb.AppendLine("\t{");
                sb.AppendLine("\t\tfamily : group_coefficient;");
                sb.AppendLine("\t\tname : Resin_Temperature;");
                sb.AppendLine("\t\tcurve {");
                sb.AppendLine("\t\t\tfamily : function;");
                sb.AppendLine("\t\t\tname : noname;");
                sb.AppendLine("\t\t\tnb_ind_vars : 1;");
                sb.AppendLine("\t\t\ttype : Constant;");
                sb.AppendLine("\t\t\tC : 3.000000E+002;");
                sb.AppendLine("\t\t}");
                sb.AppendLine("\t}");
            }

            sb.AppendLine("\t{");
            sb.AppendLine("\t\tfamily : group_coefficient;");
            sb.AppendLine("\t\tname : State;");
            sb.AppendLine("\t\tcurve {");
            sb.AppendLine("\t\t\tfamily : function;");
            sb.AppendLine("\t\t\tname : noname;");
            sb.AppendLine("\t\t\tnb_ind_vars : 1;");
            sb.AppendLine("\t\t\ttype : Constant;");
            sb.AppendFormat(Inv, "\t\t\tC : {0:0.000000E+000};{1}", state, Environment.NewLine);
            sb.AppendLine("\t\t}");
            sb.AppendLine("\t}");

            if (groupType == "pressure")
                sb.AppendLine("\tmax_pressure : 2.00000E+006;");

            sb.AppendLine("}");
        }

        private static void WriteSolverBlocks(StringBuilder sb)
        {
            sb.AppendLine("darcy_solver {");
            sb.AppendLine("\tsolver : cg;");
            sb.AppendLine("\tpreconditioner : diag;");
            sb.AppendLine("\tpreconditioner_2 : diag;");
            sb.AppendLine("\tmax_iter : 1000;");
            sb.AppendLine("\ttolerance : 1.000000E-005;");
            sb.AppendLine("\teig_min : 1.000000E-002;");
            sb.AppendLine("\teig_max : 3.000000E+000;");
            sb.AppendLine("\tgmres_restart : 32;");
            sb.AppendLine("}");

            sb.AppendLine("thermic_solver {");
            sb.AppendLine("\tsolver : gmres;");
            sb.AppendLine("\tpreconditioner : ilu;");
            sb.AppendLine("\tpreconditioner_2 : diag;");
            sb.AppendLine("\tmax_iter : 1000;");
            sb.AppendLine("\ttolerance : 1.000000E-005;");
            sb.AppendLine("\teig_min : 1.000000E-002;");
            sb.AppendLine("\teig_max : 3.000000E+000;");
            sb.AppendLine("\tgmres_restart : 32;");
            sb.AppendLine("}");

            sb.AppendLine("displacement_solver {");
            sb.AppendLine("\tsolver : cg;");
            sb.AppendLine("\tpreconditioner : diag;");
            sb.AppendLine("\tpreconditioner_2 : diag;");
            sb.AppendLine("\tmax_iter : 1000;");
            sb.AppendLine("\ttolerance : 1.000000E-005;");
            sb.AppendLine("\teig_min : 1.000000E-002;");
            sb.AppendLine("\teig_max : 3.000000E+000;");
            sb.AppendLine("\tgmres_restart : 32;");
            sb.AppendLine("}");
        }

        private static string Escape(string s)
        {
            if (string.IsNullOrEmpty(s)) return "noname";
            return s.Replace("\"", "'");
        }
    }
}

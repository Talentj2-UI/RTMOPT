using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Data;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using System.Windows.Forms;

namespace PrePoMax.Forms
{
    public partial class FrmSplash : Form
    {
        public FrmSplash()
        {
            InitializeComponent();
            TryApplySplashImageFromFile();

            ShowHelp = false;
            labProgramName.Text = Globals.ProgramName;
        }

        private void TryApplySplashImageFromFile()
        {
            try
            {
                string baseDir = AppDomain.CurrentDomain.BaseDirectory;
                string[] candidates = new string[]
                {
                    Path.Combine(baseDir, "Splash_01.png"),
                    Path.Combine(baseDir, "Images", "Splash_01.png"),
                    Path.GetFullPath(Path.Combine(baseDir, @"..\..\..\..\Images\Splash_01.png")),
                    Path.GetFullPath(Path.Combine(baseDir, @"..\..\..\Images\Splash_01.png")),
                };

                string path = null;
                foreach (string candidate in candidates)
                {
                    if (File.Exists(candidate))
                    {
                        path = candidate;
                        break;
                    }
                }
                if (path == null) return;

                Image img = Image.FromFile(path);
                if (BackgroundImage != null) BackgroundImage.Dispose();
                BackgroundImage = img;
                BackgroundImageLayout = ImageLayout.Stretch;

                Size size = new Size(img.Width, img.Height);
                MinimumSize = size;
                MaximumSize = size;
                ClientSize = size;

                int bottom = Math.Max(0, size.Height - 32);
                progressBar.Location = new Point(Math.Max(0, (size.Width - progressBar.Width) / 2), bottom);
                labHomePage.Location = new Point(6, bottom);
                labClose.Location = new Point(Math.Max(6, size.Width - 54), bottom);
            }
            catch
            {
                // Keep designer/resource splash if file load fails.
            }
        }

        public bool ShowHelp
        {
            set
            {
                labHomePage.Visible = value;
                labClose.Visible = value;
                progressBar.Visible = !value;
            }
        }


        public void Close(int miliseconds)
        {
            System.Threading.Thread.Sleep(miliseconds);
            this.Close();
        }

        private void labClose_LinkClicked(object sender, LinkLabelLinkClickedEventArgs e)
        {
            this.Close();
        }

        private void labHomePage_LinkClicked(object sender, LinkLabelLinkClickedEventArgs e)
        {
            System.Diagnostics.Process.Start(Globals.HomePage);
        }

        private void FrmSplash_Shown(object sender, EventArgs e)
        {
            labHomePage.Text = "首页";
            labClose.Text = "关闭";
        }
    }
}

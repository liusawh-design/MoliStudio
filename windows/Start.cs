// GPL-3.0. Portable folder launcher for Windows x64.
using System;
using System.IO;
using System.Diagnostics;
using System.Drawing;
using System.Globalization;
using System.Reflection;
using System.Threading;
using System.Windows.Forms;

partial class Start : Form {
    static readonly string Root = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "Moli-0.2.0");
    static readonly string Runtime = Path.Combine(Root, "runtime");
    static readonly string Cache = Path.Combine(Root, "cache");
    static readonly string Build = Assembly.GetExecutingAssembly().ManifestModule.ModuleVersionId.ToString();
    static string L(string en,string zh) {
        return CultureInfo.CurrentUICulture.TwoLetterISOLanguageName=="zh" ? zh : en;
    }
    static Stream Resource(string key) {return Assembly.GetExecutingAssembly().GetManifestResourceStream(key);}
    ProgressBar bar=new ProgressBar();
    Label status=new Label();
    Button begin=new Button();
    ComboBox model=new ComboBox();
    CheckBox demo=new CheckBox();
    bool working;
    Start() {
        AutoScaleMode=AutoScaleMode.Dpi;
        AutoScaleDimensions=new SizeF(96,96);
        Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        Text="Moli Studio"; StartPosition=FormStartPosition.CenterScreen;
        ClientSize=new Size(552,355); FormBorderStyle=FormBorderStyle.FixedDialog;
        MaximizeBox=false;
        BackColor=Color.FromArgb(24,25,34); ForeColor=Color.WhiteSmoke;
        Font=new Font("Segoe UI",10);
        var head=new Label { Text="Moli Studio",Font=new Font("Segoe UI",20,FontStyle.Bold),ForeColor=Color.FromArgb(204,179,255) };
        head.SetBounds(24,16,490,46);Controls.Add(head);
        var intro=new Label {Text=L("One-time setup · 300 MB from Python.org, PyPI and FFmpeg (Gyan). Keep the EXE with the Moli-0.2.0 folder for offline use.",
            "首次从 Python 官网、PyPI 和 Gyan 下载约 300 MB 组件。请将本程序与 Moli-0.2.0 文件夹放在一起，以后可以离线使用。")};
        intro.SetBounds(26,72,501,52);Controls.Add(intro);
        model.DropDownStyle=ComboBoxStyle.DropDownList;
        model.Items.AddRange(new object[]{L("Built-in filters only · no AI download","仅用内置滤镜 · 不下载模型"),"Real-ESR General x4v3    +5 MB    ·    Hugging Face","Real-ESRGAN x2plus    +67 MB    ·    Hugging Face"});
        model.SelectedIndex=1;model.SetBounds(27,133,497,29);Controls.Add(model);
        demo.Checked=true;demo.Text=L("Open the 2-second Solstice sample on first launch","首次启动时打开 2 秒测试片 Solstice");
        demo.SetBounds(27,171,497,32);Controls.Add(demo);
        bar.SetBounds(27,212,497,9);Controls.Add(bar);
        status.SetBounds(26,232,504,50);Controls.Add(status);
        status.Text=L("Use a writable folder with 2 GB free. No admin rights needed.","请放在可写文件夹中，预留 2 GB 空间，无需管理员权限。");
        begin.SetBounds(27,290,497,42);Controls.Add(begin);
        begin.FlatStyle=FlatStyle.Flat;begin.FlatAppearance.BorderSize=0;
        begin.BackColor=Color.FromArgb(194,164,255);begin.ForeColor=Color.FromArgb(30,19,48);
        begin.Text=L("Download & launch","下载并启动");
        begin.Click+=delegate {
            int choice=model.SelectedIndex;
            working=true;begin.Enabled=model.Enabled=demo.Enabled=false;
            new Thread(delegate() {
                try {
                    Setup(choice);
                    Invoke((MethodInvoker)delegate { Launch(demo.Checked); working=false;Close(); });
                } catch(Exception e) {
                    Invoke((MethodInvoker)delegate {
                        working=false;begin.Enabled=model.Enabled=demo.Enabled=true;
                        begin.Text=L("Retry","重试");
                        status.Text=L("Check the connection and folder permissions. You can retry without a model.","请检查网络和目录权限。模型下载失败时，可选内置滤镜后重试。");
                        MessageBox.Show(e.Message,Text);
                    });
                }
            }) {IsBackground=true}.Start();
        };
        FormClosing+=delegate(object s,FormClosingEventArgs a){
            if(working) a.Cancel=MessageBox.Show(L("Stop setup? Completed downloads will be kept.","停止安装？已完成的下载将保留。"),Text,MessageBoxButtons.YesNo)!=DialogResult.Yes;
        };
    }
    void Report(string msg,int percent) {
        if(IsHandleCreated)BeginInvoke((MethodInvoker)delegate { status.Text=msg;bar.Value=Math.Min(100,percent); });
    }
    static ProcessStartInfo Command(string dir,string args) {
        var info=new ProcessStartInfo(Path.Combine(dir,"pythonw.exe"),args) { WorkingDirectory=dir, UseShellExecute=false, CreateNoWindow=true };
        info.EnvironmentVariables["PATH"]=Path.Combine(dir,"bin")+";"+dir+";"+Environment.SystemDirectory+";"+Environment.GetFolderPath(Environment.SpecialFolder.Windows);
        return info;
    }
    static void Launch(bool sample) {
        Process.Start(Command(Runtime,"-B studio.py"+(sample?" Solstice.mp4":"")));
    }
    [STAThread]
    static int Main(string[] args) {
        Application.EnableVisualStyles();
        bool test=args.Length==1 && (args[0]=="--direct-test"||args[0]=="--self-test");
        try {
            using(var m=new Mutex(false,"Local\\MoliStudio.Setup."+Build)) {
                try { if(!m.WaitOne(0))return 2; }catch(AbandonedMutexException) {}
                try {
                    if(test) {
                        if(!Installed())new Start().Setup(args[0]=="--direct-test"?1:0);
                        using(var p=Process.Start(Command(Runtime,"-B studio.py "+args[0]))){p.WaitForExit();return p.ExitCode;}
                    }
                    if(Installed())Launch(false);
                    else Application.Run(new Start());
                    return 0;
                } finally {m.ReleaseMutex();}
            }
        } catch(Exception ex) {
            if(test) Console.Error.WriteLine(ex.ToString());
            else MessageBox.Show(ex.Message,"Moli Studio");
            return 1;
        }
    }
}

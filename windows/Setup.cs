// Only use verified packages pinned in the embedded manifest.
using System;
using System.IO;
using System.IO.Compression;
using System.Net;
using System.Diagnostics;
using System.Security.Cryptography;
using System.Threading;

partial class Start {
    static bool Installed() {
        string ready=Path.Combine(Runtime,"ready.txt");
        return File.Exists(ready) && File.ReadAllText(ready)==Build
            && File.Exists(Path.Combine(Runtime,"pythonw.exe")) && File.Exists(Path.Combine(Runtime,"studio.py"))
            && File.Exists(Path.Combine(Runtime,"bin","ffmpeg.exe")) && File.Exists(Path.Combine(Runtime,"bin","ffprobe.exe"));
    }
    static bool Valid(string file,string[] p) {
        if(!File.Exists(file)||new FileInfo(file).Length!=long.Parse(p[1]))return false;
        using(var sha=SHA256.Create())using(var f=File.OpenRead(file))
            return BitConverter.ToString(sha.ComputeHash(f)).Replace("-","").ToLowerInvariant()==p[2];
    }
    string Fetch(string[] p,long offset,long total) {
        string file=Path.Combine(Cache,p[0]+".zip"),tmp=file+".part";
        long size=long.Parse(p[1]);
        if(Valid(file,p))return file;
        for(int attempt=1;attempt<=3;attempt++) {
            string url=p[3];
            if(p[0]=="ffmpeg"&&attempt==2)url="https://www.gyan.dev/ffmpeg/builds/packages/ffmpeg-9.1-essentials_build.zip";
            try {
                Report(p[0]+"   ·   "+L("Connecting","正在连接")+"   "+attempt+"/3",(int)(offset*100/total));
                var req=(HttpWebRequest)WebRequest.Create(url);
                req.UserAgent="MoliStudio/0.2";req.Timeout=30000;req.ReadWriteTimeout=30000;
                using(var res=req.GetResponse())using(var input=res.GetResponseStream())using(var output=File.Create(tmp)) {
                    if(res.ResponseUri.Scheme!="https")throw new IOException("HTTPS required");
                    byte[] buf=new byte[131072];int n;
                    var timer=Stopwatch.StartNew();
                    while((n=input.Read(buf,0,buf.Length))>0) {
                        if(output.Length+n>size)throw new IOException("File larger than expected");
                        output.Write(buf,0,n);
                        if(timer.ElapsedMilliseconds>150) {
                            Report(p[0]+"    "+(output.Length/1000000)+" / "+(size/1000000)+" MB",(int)((offset+output.Length)*100/total));
                            timer.Restart();
                        }
                    }
                }
                if(!Valid(tmp,p))throw new IOException("SHA-256 verification failed");
                if(File.Exists(file))File.Delete(file);
                File.Move(tmp,file);return file;
            } catch(Exception ex) {
                if(File.Exists(tmp))File.Delete(tmp);
                if(attempt==3)throw new IOException(p[0]+"  ·  "+ex.Message+"\n"+url);
                Thread.Sleep(1200*attempt);
            }
        }
        throw new IOException();
    }
    void Setup(int choice) {
        ServicePointManager.SecurityProtocol=SecurityProtocolType.Tls12;
        Directory.CreateDirectory(Cache);
        string[] lines;
        using(var reader=new StreamReader(Resource("packages")))lines=reader.ReadToEnd().Trim().Split('\n');
        long total=0,offset=0;
        for(int i=0;i<lines.Length;i++)if(i<lines.Length-2 || i==lines.Length-3+choice)total+=long.Parse(lines[i].Split(' ')[1]);
        var paths=new string[lines.Length];
        for(int i=0;i<lines.Length;i++) {
            if(i>=lines.Length-2&&i!=lines.Length-3+choice)continue;
            var p=lines[i].Trim().Split(' ');
            paths[i]=Fetch(p,offset,total);
            offset+=long.Parse(p[1]);
        }
        string stage=Path.Combine(Root,"setup-"+Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(stage);
        for(int i=0;i<lines.Length;i++) {
            string f=paths[i];if(f==null)continue;
            var p=lines[i].Trim().Split(' ');
            Report(L("Installing ","正在安装 ")+p[0],95);
            if(!Valid(f,p))throw new IOException("Cache verification failed: "+p[0]);
            if(i>=lines.Length-2) {
                Directory.CreateDirectory(Path.Combine(stage,"models"));
                File.Copy(f,Path.Combine(stage,"models",p[0]+".onnx"));
            } else if(p[0]=="ffmpeg") {
                var dest=Directory.CreateDirectory(Path.Combine(stage,"bin")).FullName;
                using(var z=ZipFile.OpenRead(f))foreach(var entry in z.Entries)
                    if(entry.Name=="ffmpeg.exe"||entry.Name=="ffprobe.exe"||entry.Name=="LICENSE"||entry.Name=="README.txt")
                        entry.ExtractToFile(Path.Combine(dest,entry.Name));
            } else ZipFile.ExtractToDirectory(f,stage);
        }
        using(var z=new ZipArchive(Resource("payload"),ZipArchiveMode.Read))z.ExtractToDirectory(stage);
        Report(L("Checking components…","正在检查运行组件…"),99);
        var psi=Command(stage,"-B check_runtime.py");
        psi.RedirectStandardError=true;
        using(var child=Process.Start(psi)) {
            string err=child.StandardError.ReadToEnd();
            child.WaitForExit();
            if(child.ExitCode!=0)throw new IOException(L("Runtime check failed. Check Microsoft VC++ x64 runtime.","运行组件检查失败，请检查微软 VC++ x64 运行库。")+"\n"+err);
        }
        File.WriteAllText(Path.Combine(stage,"ready.txt"),Build);
        if(Directory.Exists(Runtime))Directory.Move(Runtime,Path.Combine(Root,"previous-"+Guid.NewGuid().ToString("N")));
        Directory.Move(stage,Runtime);
        Report(L("Opening Moli Studio","正在打开茉莉"),100);
    }
}

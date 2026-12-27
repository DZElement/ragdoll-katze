// Ragdoll-Katze fuer die Taskleiste. C# 5 / .NET Framework 4, keine weiteren Abhaengigkeiten.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.Drawing.Text;
using System.Globalization;
using System.IO;
using System.Media;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Threading;
using System.Windows.Forms;

[assembly: AssemblyTitle("Ragdoll-Katze")]
[assembly: AssemblyProduct("Ragdoll-Katze")]
[assembly: AssemblyVersion("1.0.0.0")]

static class Native
{
    [StructLayout(LayoutKind.Sequential)] public struct PT { public int x, y; public PT(int a, int b) { x = a; y = b; } }
    [StructLayout(LayoutKind.Sequential)] public struct RC { public int l, t, r, b; }
    [StructLayout(LayoutKind.Sequential, Pack = 1)] public struct BLEND { public byte op, flags, alpha, fmt; }
    [StructLayout(LayoutKind.Sequential)] public struct LII { public uint size, time; }
    [DllImport("user32.dll")] public static extern bool UpdateLayeredWindow(IntPtr h, IntPtr dst, ref PT pos, ref PT size, IntPtr src, ref PT sp, int key, ref BLEND b, int fl);
    [DllImport("user32.dll")] public static extern IntPtr GetDC(IntPtr h);
    [DllImport("user32.dll")] public static extern int ReleaseDC(IntPtr h, IntPtr dc);
    [DllImport("gdi32.dll")] public static extern IntPtr CreateCompatibleDC(IntPtr h);
    [DllImport("gdi32.dll")] public static extern bool DeleteDC(IntPtr h);
    [DllImport("gdi32.dll")] public static extern IntPtr SelectObject(IntPtr dc, IntPtr o);
    [DllImport("gdi32.dll")] public static extern bool DeleteObject(IntPtr o);
    [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int w, int hh, uint f);
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RC r);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern int GetClassName(IntPtr h, System.Text.StringBuilder s, int n);
    [DllImport("user32.dll")] public static extern bool GetLastInputInfo(ref LII i);
    [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
    [DllImport("user32.dll")] public static extern bool DestroyIcon(IntPtr h);
}

static class Pak
{
    static readonly Dictionary<string, byte[]> D = new Dictionary<string, byte[]>();
    public static void Load()
    {
        using (Stream s = Assembly.GetExecutingAssembly().GetManifestResourceStream("cat.pak"))
        using (BinaryReader r = new BinaryReader(s))
        {
            int n = r.ReadInt32();
            for (int i = 0; i < n; i++) { string k = System.Text.Encoding.ASCII.GetString(r.ReadBytes(r.ReadInt32())); D[k] = r.ReadBytes(r.ReadInt32()); }
        }
    }
    public static byte[] Get(string n) { return D[n]; }
    public static bool Has(string n) { return D.ContainsKey(n + ".png"); }
    public static Bitmap Img(string n) { using (MemoryStream m = new MemoryStream(D[n + ".png"])) using (Image i = Image.FromStream(m)) return new Bitmap(i); }

    static readonly Dictionary<string, Bitmap> cache = new Dictionary<string, Bitmap>();
    static readonly Queue<string> order = new Queue<string>();
    static double cs = -1;
    /// <summary>Hellt nur braune Toene auf; Augen, Pupillen und weisses Fell bleiben unveraendert.</summary>
    static void Choc(Bitmap m)
    {
        BitmapData d = m.LockBits(new Rectangle(0, 0, m.Width, m.Height), ImageLockMode.ReadWrite, PixelFormat.Format32bppPArgb); byte[] q = new byte[d.Stride * d.Height]; Marshal.Copy(d.Scan0, q, 0, q.Length);
        for (int i = 0; i < q.Length; i += 4)
        {
            int a = q[i + 3]; if (a == 0) continue; double B = q[i], G = q[i + 1], r = q[i + 2], w = Math.Max(0, Math.Min(1, (r - B) / a * 14)); if (w <= 0) continue;
            double u = Math.Max(0, Math.Min(1, (r / a - .12) / .62)); u = u * u * (3 - 2 * u); double k = 1 + (1 - u) * .85 * w;
            q[i] = (byte)Math.Min(a, B * k * (1 - .06 * w)); q[i + 1] = (byte)Math.Min(a, G * k); q[i + 2] = (byte)Math.Min(a, r * k * (1 + .06 * w));
        }
        Marshal.Copy(q, 0, d.Scan0, q.Length); m.UnlockBits(d);
    }
    public static Bitmap Scaled(string n, double s, bool flip, bool choc)
    {
        if (s != cs) { foreach (Bitmap b in cache.Values) b.Dispose(); cache.Clear(); order.Clear(); cs = s; }
        string k = n + (flip ? "<" : ">") + (choc ? "2" : ""); Bitmap o;
        if (cache.TryGetValue(k, out o)) return o;
        using (Bitmap src = Img(n))
        {
            if (flip) src.RotateFlip(RotateFlipType.RotateNoneFlipX);
            o = new Bitmap(Math.Max(1, (int)Math.Round(src.Width * s)), Math.Max(1, (int)Math.Round(src.Height * s)), PixelFormat.Format32bppPArgb);
            using (Graphics g = Graphics.FromImage(o)) { g.InterpolationMode = InterpolationMode.HighQualityBicubic; g.PixelOffsetMode = PixelOffsetMode.HighQuality; g.DrawImage(src, new Rectangle(0, 0, o.Width, o.Height)); }
        }
        if (choc) Choc(o);
        cache[k] = o; order.Enqueue(k);
        if (order.Count > Math.Max(80, Math.Min(320, 90000000 / (o.Width * o.Height * 4)))) { string q = order.Dequeue(); cache[q].Dispose(); cache.Remove(q); }
        return o;
    }
}

class Layer : Form
{
    readonly bool through; IntPtr hdc;
    public Layer(bool clickThrough)
    {
        through = clickThrough; FormBorderStyle = FormBorderStyle.None; ShowInTaskbar = false; StartPosition = FormStartPosition.Manual; TopMost = true; AutoScaleMode = AutoScaleMode.None; Text = "Ragdoll-Katze";
    }
    protected override bool ShowWithoutActivation { get { return true; } }
    protected override CreateParams CreateParams
    {
        get { CreateParams c = base.CreateParams; c.ExStyle |= 0x80000 | 0x80 | 0x08000000 | 0x8 | (through ? 0x20 : 0); return c; }
    }
    protected override void WndProc(ref Message m)
    {
        if (m.Msg == 0x21) { m.Result = (IntPtr)3; return; } // nie den Fokus stehlen
        base.WndProc(ref m);
    }
    public void Put(Bitmap b, int x, int y)
    {
        if (!Visible) return;
        IntPtr scr = Native.GetDC(IntPtr.Zero); if (hdc == IntPtr.Zero) hdc = Native.CreateCompatibleDC(scr);
        IntPtr h = b.GetHbitmap(Color.FromArgb(0)), old = Native.SelectObject(hdc, h);
        Native.PT p = new Native.PT(x, y), s = new Native.PT(b.Width, b.Height), z = new Native.PT(0, 0);
        Native.BLEND bl = new Native.BLEND(); bl.alpha = 255; bl.fmt = 1;
        Native.UpdateLayeredWindow(Handle, scr, ref p, ref s, hdc, ref z, 0, ref bl, 2);
        Native.SelectObject(hdc, old); Native.DeleteObject(h); Native.ReleaseDC(IntPtr.Zero, scr);
    }
    public void Raise() { if (Visible) Native.SetWindowPos(Handle, (IntPtr)(-1), 0, 0, 0, 0, 0x13); }
    protected override void Dispose(bool d) { if (hdc != IntPtr.Zero) { Native.DeleteDC(hdc); hdc = IntPtr.Zero; } base.Dispose(d); }
}

/// <summary>Wollknaeuel, Napf oder Leckerli mit einfacher Physik.</summary>
class Prop : Layer
{
    public readonly string Kind; public double X, Y, VX, VY, Ang; public bool Held; readonly World w; readonly double k; Bitmap img; double ks = -1; string last = ""; PointF grab; double lx, ly; public double Age;
    public static int TestX = -1; public event Action<Prop> Remove;
    public Prop(World world, string kind, double kk, bool through) : base(through)
    {
        w = world; Kind = kind; k = kk; if (!through) Cursor = Cursors.Hand;
        MouseDown += delegate(object o, MouseEventArgs e)
        {
            if (e.Button == MouseButtons.Right) { if (Remove != null) Remove(this); return; }
            Held = true; Point p = Cursor.Position; grab = new PointF((float)(X - p.X), (float)(Y - p.Y)); lx = X; ly = Y; VX = VY = 0;
        };
        MouseUp += delegate { Held = false; };
    }
    public double R { get { return Kind == "ball" ? 68 * k * w.S : 0; } }
    public void Step(double dt)
    {
        Age += dt;
        if (Kind == "laser") { Point p = Cursor.Position; X = p.X; Y = p.Y; if (TestX >= 0) { X = TestX; Y = w.Ground - 90; } }
        else if (Held)
        {
            Point p = Cursor.Position; X = p.X + grab.X; Y = p.Y + grab.Y;
            if (dt > 0) { VX = VX * .7 + (X - lx) / dt * .3; VY = VY * .7 + (Y - ly) / dt * .3; } lx = X; ly = Y;
        }
        else
        {
            double fl = w.Ground - R; VY += 2600 * w.S * dt; X += VX * dt; Y += VY * dt;
            if (Y >= fl) { Y = fl; if (Kind == "ball") { VY = VY > 160 * w.S ? -VY * .55 : 0; VX *= Math.Exp(-.75 * dt); if (Math.Abs(VX) < 6) VX = 0; } else { VY = 0; VX = 0; } }
            double m = Kind == "ball" ? R : 30 * w.S;
            if (X < w.Left + m) { X = w.Left + m; VX = Math.Abs(VX) * .6; } if (X > w.Right - m) { X = w.Right - m; VX = -Math.Abs(VX) * .6; }
            if (R > 0) Ang += VX * dt / R * 180 / Math.PI;
        }
        Draw();
    }
    void Draw()
    {
        double s = k * w.S; if (img == null || ks != s) { if (img != null) img.Dispose(); img = Kind == "laser" ? Dot(w.S) : Fit(s); ks = s; last = ""; }
        int a = Kind == "ball" ? (int)(Ang / 3) % 120 : 0; int x = (int)Math.Round(X - img.Width / 2.0), y;
        if (Kind == "ball" || Kind == "laser") y = (int)Math.Round(Y - img.Height / 2.0); else if (Kind == "bowl") y = (int)Math.Round(Y - img.Height * .93); else y = (int)Math.Round(Y - img.Height * .82);
        string key = x + "," + y + "," + a; if (key == last) return; last = key;
        if (a == 0) { Put(img, x, y); return; }
        using (Bitmap c = new Bitmap(img.Width, img.Height, PixelFormat.Format32bppPArgb)) using (Graphics g = Graphics.FromImage(c))
        { g.InterpolationMode = InterpolationMode.HighQualityBilinear; g.TranslateTransform(c.Width / 2f, c.Height / 2f); g.RotateTransform(a * 3); g.DrawImage(img, -c.Width / 2f, -c.Height / 2f, c.Width, c.Height); Put(c, x, y); }
    }
    Bitmap Fit(double s)
    {
        using (Bitmap b = Pak.Img(Kind))
        {
            Bitmap o = new Bitmap(Math.Max(1, (int)(b.Width * s)), Math.Max(1, (int)(b.Height * s)), PixelFormat.Format32bppPArgb);
            using (Graphics g = Graphics.FromImage(o)) { g.InterpolationMode = InterpolationMode.HighQualityBicubic; g.PixelOffsetMode = PixelOffsetMode.HighQuality; g.DrawImage(b, 0, 0, o.Width, o.Height); }
            return o;
        }
    }
    static Bitmap Dot(double s)
    {
        int n = Math.Max(16, (int)(44 * s)); Bitmap b = new Bitmap(n, n, PixelFormat.Format32bppPArgb);
        using (Graphics g = Graphics.FromImage(b)) using (GraphicsPath p = new GraphicsPath())
        {
            g.SmoothingMode = SmoothingMode.AntiAlias; p.AddEllipse(0, 0, n, n);
            using (PathGradientBrush q = new PathGradientBrush(p)) { q.CenterColor = Color.FromArgb(220, 255, 30, 40); q.SurroundColors = new[] { Color.FromArgb(0, 255, 0, 20) }; g.FillPath(q, p); }
            using (Brush q = new SolidBrush(Color.FromArgb(255, 255, 190, 190))) g.FillEllipse(q, n * .39f, n * .39f, n * .22f, n * .22f);
        }
        return b;
    }
}

class World { public double S = .6, Ground, Left, Right, Top; }
class Part { public double x, y, vx, vy, t, life, size; public int kind; } // 0 Herz, 1 Zzz, 2 Kruemel, 3 Stern

public enum Pose { Stand, Sit, Loaf, Sleep, Flop, Pet, Groom }
public enum Goal { Watch, Wander, Zoom, Loaf, Sleep, Flop, Groom, Pet, Food, Ball, Laser, Meow, Paw, Stretch, Call, Duo }

class CatForm : Layer
{
    public static readonly List<CatForm> Cats = new List<CatForm>(); public static bool Two = true; readonly int idx; Duo duo; static CatForm purrer; static readonly World w = new World(); static readonly Random R = new Random(); readonly Stopwatch sw = Stopwatch.StartNew(); readonly System.Windows.Forms.Timer timer = new System.Windows.Forms.Timer();
    double now, lastT, x, y, vx, vy, ang, angV; bool left, hidden;
    Pose pose = Pose.Stand; Goal goal = Goal.Wander; double goalEnd, targetX; bool goalRun; int hits;
    // laufende Animation
    string clip; int clipLen, clipFps; bool clipRev; double clipT; Action clipDone; bool flipAtEnd; double phase; string frame = "stand_00";
    bool air, held; string airFrame = "jump_01"; double wiggle = -1; Action afterWiggle; double grabDX;
    double yawI = 2, pitI = 1, blinkAt = 2, blinkT = -1, lookStep, tailT, attentive; Point lastMouse; double lastMouseMove;
    // Maus
    bool down, dragged; Point downPt, lastPt; double stroke, strokeT, pendingClick = -1; double petUntil; readonly bool test; Point testPt; bool useTestPt; readonly string log;
    readonly List<Part> parts = new List<Part>(); double partT; double worldT; bool userAway;
    static Prop ball, bowl, laser; static readonly List<Prop> fish = new List<Prop>(); double eatT;
    // Beduerfnisse und Einstellungen
    public string CatName = "Luna"; double hunger = 25, energy = 80, love = 60; static int size = 1; static bool sound = true; static readonly double[] Sizes = { .36, .50, .75 };
    readonly SoundPlayer[] snd = new SoundPlayer[6]; bool purring; readonly NotifyIcon tray; ContextMenuStrip menu; string drawn = ""; readonly string cfg;

    public CatForm(string[] args, int index) : base(false)
    {
        idx = index; Cats.Add(this); if (idx == 1) { CatName = "Milo"; hunger = 35; energy = 70; }
        cfg = Path.Combine(Path.GetDirectoryName(Application.ExecutablePath), "katze-einstellungen.txt");
        for (int i = 0; i + 1 < args.Length; i++) if (args[i] == "--log") { log = args[i + 1]; test = true; }
        LoadCfg(); UpdateWorld(); x = w.Left + (w.Right - w.Left) * (idx == 0 ? .5 : .66); y = 0; left = idx == 1;
        string[] sn = { "purr", "meow1", "meow2", "chirp", "crunch", "meow3" }; for (int i = 0; i < 6; i++) { snd[i] = LoadSnd(sn[i], idx == 1); }
        Cursor = Cursors.Hand; BuildMenu();
        MouseDown += OnDown; MouseMove += OnMove; MouseUp += OnUp; SetGoal(Goal.Watch, 6 + 3 * idx); timer.Interval = 15; timer.Tick += delegate { Tick(); }; timer.Start(); if (idx > 0) return;
        tray = new NotifyIcon(); tray.Text = CatName; tray.ContextMenuStrip = menu; tray.Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); tray.Visible = true;
        tray.MouseClick += delegate(object o, MouseEventArgs e) { if (e.Button == MouseButtons.Left) CallCat(); };
        Shown += delegate { if (Two) Cats[1].Show(); };
    }
    /// <summary>Eigene Aufnahmen neben dem Programm (miau.wav, miau2.wav, miau3.wav, schnurren.wav) haben Vorrang.</summary>
    static SoundPlayer LoadSnd(string n, bool second)
    {
        string dir = Path.GetDirectoryName(Application.ExecutablePath); string[] own = n == "purr" ? new[] { "schnurren.wav" } : n == "meow1" ? new[] { "miau.wav" } : n == "meow2" ? new[] { "miau2.wav", "miau.wav" } : n == "meow3" ? new[] { "miau3.wav", "miau.wav" } : new string[0];
        foreach (string f in own) try { string p = Path.Combine(dir, f); if (File.Exists(p)) { SoundPlayer s = new SoundPlayer(new MemoryStream(File.ReadAllBytes(p))); s.Load(); return s; } } catch { }
        SoundPlayer d = new SoundPlayer(new MemoryStream(Pak.Get(n + (second && (n.StartsWith("meow") || n == "chirp") ? "b" : "") + ".wav"))); d.Load(); return d;
    }
    void Log(string s) { if (log != null) try { File.AppendAllText(log, now.ToString("0.00", CultureInfo.InvariantCulture) + " K" + (idx + 1) + " " + s + "\r\n"); } catch { } }

    // ------------------------------------------------------------ Umgebung
    void UpdateWorld()
    {
        Screen s = Screen.PrimaryScreen; w.Left = s.Bounds.Left; w.Right = s.Bounds.Right; w.Top = s.Bounds.Top; w.Ground = s.WorkingArea.Bottom + 1;
        double dpi; using (Graphics g = Graphics.FromHwnd(IntPtr.Zero)) dpi = g.DpiX / 96.0; w.S = Math.Round(Sizes[size] * dpi, 3);
    }
    bool Fullscreen()
    {
        IntPtr h = Native.GetForegroundWindow(); if (h == IntPtr.Zero) return false;
        System.Text.StringBuilder sb = new System.Text.StringBuilder(64); Native.GetClassName(h, sb, 64); string c = sb.ToString();
        if (c == "WorkerW" || c == "Progman" || c == "Shell_TrayWnd" || c.StartsWith("Windows.UI") || c.StartsWith("XamlExplorer")) return false;
        Native.RC r; Native.GetWindowRect(h, out r); Rectangle b = Screen.PrimaryScreen.Bounds; return r.l <= b.Left && r.t <= b.Top && r.r >= b.Right && r.b >= b.Bottom;
    }
    static double IdleSec() { Native.LII i = new Native.LII(); i.size = 8; Native.GetLastInputInfo(ref i); return unchecked((uint)Environment.TickCount - i.time) / 1000.0; }
    static bool Night { get { int h = DateTime.Now.Hour; return h >= 23 || h < 6; } }

    // ------------------------------------------------------------ Klang
    void Play(int i) { if (sound && !hidden) { if (purrer != null) return; snd[i].Play(); } }
    void Purr(bool on) { if (on == purring) return; if (on && (!sound || hidden)) return; purring = on; if (on) { if (purrer == null) { purrer = this; snd[0].PlayLooping(); } } else if (purrer == this) { purrer = null; snd[0].Stop(); } }

    // ------------------------------------------------------------ Verhalten
    void SetGoal(Goal g, double sec) { if (duo != null && g != Goal.Duo) { Duo o = duo; duo = null; CatForm m = o.A == this ? o.B : o.A; if (m.duo == o) { m.duo = null; m.wiggle = -1; m.goal = Goal.Watch; m.goalEnd = m.now + Rnd(3, 7); m.Purr(false); m.Log("goal Watch"); } } goal = g; goalEnd = now + sec; hits = 0; eatT = 0; if (g != Goal.Pet) Purr(false); Log("goal " + g); }
    static void Both(Action<CatForm> a) { foreach (CatForm c in Cats.ToArray()) if (c.idx == 0 || Two) a(c); }
    CatForm Mate { get { return Two && Cats.Count == 2 ? Cats[1 - idx] : null; } }
    bool Free4Duo { get { return Visible && !held && !air && !hidden && duo == null && !down && (goal == Goal.Watch || goal == Goal.Wander || goal == Goal.Loaf || goal == Goal.Groom || goal == Goal.Sleep || goal == Goal.Flop); } }
    public bool StartDuo(int kind)
    {
        CatForm m = Mate; if (m == null || !m.Free4Duo || held || air || laser != null || ball != null || bowl != null || fish.Count > 0) return false;
        if (m.goal == Goal.Sleep && kind != 4) return false; Duo d = new Duo(this, m, kind); SetGoal(Goal.Duo, 9999); m.SetGoal(Goal.Duo, 9999); duo = d; m.duo = d; Log("duo " + d.Kind); return true;
    }
    static double Rnd(double a, double b) { return a + R.NextDouble() * (b - a); }
    void WalkTo(double tx, bool run) { double m = 130 * w.S; targetX = Math.Max(w.Left + m, Math.Min(w.Right - m, tx)); goalRun = run; }
    void Next()
    {
        if (laser != null) { SetGoal(Goal.Laser, 60); return; }
        if (fish.Count > 0 || bowl != null && hunger > 15) { SetGoal(Goal.Food, 40); return; }
        if ((userAway || energy < 8) && Mate != null && StartDuo(4)) return;
        if (userAway || energy < 8) { SetGoal(Goal.Sleep, Rnd(60, 150)); return; }
        double r = R.NextDouble(); if (Mate != null && r < .42 && StartDuo(energy < 50 ? 4 : Duo.Pick(R))) return; r = R.NextDouble();
        if (Night && r < .45) { SetGoal(Goal.Sleep, Rnd(50, 140)); return; }
        r = R.NextDouble();
        if (hunger > 75 && r < .3) SetGoal(Goal.Meow, 4);
        else if (r < .30) { double tx = Rnd(w.Left, w.Right); if (Mate != null && Math.Abs(tx - Mate.x) < 230 * w.S) tx = Mate.x + (Mate.x < (w.Left + w.Right) / 2 ? 1 : -1) * Rnd(260, 700) * w.S; WalkTo(tx, false); SetGoal(Goal.Wander, 40); }
        else if (r < .56) SetGoal(Goal.Watch, Rnd(7, 18));
        else if (r < .68) SetGoal(Goal.Groom, Rnd(4, 9));
        else if (r < .79) SetGoal(Goal.Loaf, Rnd(12, 30));
        else if (r < .85) SetGoal(energy < 55 ? Goal.Sleep : Goal.Stretch, energy < 55 ? Rnd(40, 90) : 5);
        else if (r < .90) SetGoal(Goal.Flop, Rnd(5, 9));
        else if (r < .95 && energy > 40) { WalkTo(x < (w.Left + w.Right) / 2 ? w.Right : w.Left, true); SetGoal(Goal.Zoom, 12); }
        else SetGoal(Goal.Meow, 4);
    }
    static Pose Parent(Pose p) { return p == Pose.Sit ? Pose.Stand : p == Pose.Sleep ? Pose.Loaf : p == Pose.Stand ? Pose.Stand : Pose.Sit; }
    static readonly string[] InClip = { "", "sitdown", "loafin", "sleepin", "flopin", "petin", "groomin" };
    static readonly int[] InLen = { 0, 8, 7, 6, 10, 4, 4 }; static readonly int[] InFps = { 0, 16, 13, 9, 18, 14, 14 };
    static bool Under(Pose a, Pose of) { while (true) { if (a == of) return true; if (a == Pose.Stand) return false; a = Parent(a); } }
    /// <summary>Fuehrt einen Schritt Richtung Haltung aus; true, wenn sie erreicht ist.</summary>
    bool Go(Pose t)
    {
        if (pose == t) return true; if (clip != null) return false;
        if (Under(t, pose)) { Pose n = t; while (Parent(n) != pose) n = Parent(n); Pose nn = n; PlayClip(InClip[(int)n], InLen[(int)n], InFps[(int)n], false, delegate { pose = nn; }); }
        else { Pose p = pose; PlayClip(InClip[(int)p], InLen[(int)p], InFps[(int)p] + 3, true, delegate { pose = Parent(p); }); }
        return false;
    }
    void PlayClip(string c, int len, int fps, bool rev, Action done) { clip = c; clipLen = len; clipFps = fps; clipRev = rev; clipT = 0; clipDone = done; flipAtEnd = false; Log("clip " + c + (rev ? " rueckwaerts" : "")); }
    bool Face(bool l)
    {
        if (left == l) return true; if (clip != null) return false;
        PlayClip("turn", 4, 24, false, delegate { left = l; PlayClip("turn", 4, 24, true, null); }); return false;
    }
    /// <summary>Laufen; true am Ziel.</summary>
    bool Move(double dt)
    {
        double d = targetX - x; if (Math.Abs(d) < 4 * w.S) return true;
        if (!Go(Pose.Stand) || !Face(d < 0) || clip != null) return false;
        double v = (goalRun ? 400 : 88) * w.S, st = Math.Min(Math.Abs(d), v * dt); x += Math.Sign(d) * st;
        phase += st / ((goalRun ? 163 : 74.8) * w.S); int n = goalRun ? 10 : 16; frame = (goalRun ? "run_" : "walk_") + ((int)(phase * n) % n).ToString("00"); moved = true; return false;
    }
    bool moved;
    void Jump(double tx, double height)
    {
        double g = 2600 * w.S; vy = Math.Sqrt(2 * g * Math.Max(30 * w.S, height)); double T = 2 * vy / g; vx = Math.Max(-900 * w.S, Math.Min(900 * w.S, (tx - x) / T)); air = true; ang = 0; angV = 0; airFrame = "jump_01"; Log("jump" + (vx * Dir < -30 * w.S ? " RUECKWAERTS" : ""));
    }
    /// <summary>Sprung auf ein Ziel, immer mit dem Gesicht voran.</summary>
    void JumpAt(double px, double off, double height)
    {
        if (Math.Abs(px - x) > 40 * w.S) left = px < x; double tx = px - Dir * off * w.S; if ((tx - x) * Dir < 0) tx = x; Jump(tx, height);
    }
    /// <summary>Ziel des laufenden Anschleichens ist hinter die Katze gewandert.</summary>
    bool Behind() { Prop p = goal == Goal.Laser ? laser : goal == Goal.Ball ? ball : null; return p != null && (p.X - x) * Dir < -50 * w.S; }
    void Pounce(Action a) { if (wiggle < 0) { wiggle = 0; afterWiggle = a; } }
    double Dir { get { return left ? -1 : 1; } }

    void Think(double dt)
    {
        if (wiggle >= 0 && Behind()) { wiggle = -1; afterWiggle = null; }
        if (wiggle >= 0) { wiggle += dt; frame = "crouch_" + ((int)(wiggle * 16) % 8).ToString("00"); moved = true; if (wiggle > .62) { wiggle = -1; Action a = afterWiggle; afterWiggle = null; if (a != null) a(); } return; }
        if (clip != null) return;
        bool over = now > goalEnd;
        switch (goal)
        {
            case Goal.Watch: if (Go(Pose.Sit) && over) Next(); break;
            case Goal.Wander: case Goal.Zoom: if (Move(dt) || over) Next(); break;
            case Goal.Call: if (Move(dt) || over) { SetGoal(Goal.Meow, 5); } break;
            case Goal.Loaf: if (Go(Pose.Loaf) && over) Next(); break;
            case Goal.Sleep: if (Go(Pose.Sleep) && (over && !userAway || energy > 99)) { SetGoal(Goal.Stretch, 6); } break;
            case Goal.Flop: if (Go(Pose.Flop) && over) SetGoal(Goal.Watch, 5); break;
            case Goal.Groom: if (Go(Pose.Groom) && over) SetGoal(Goal.Watch, Rnd(3, 8)); break;
            case Goal.Pet:
                Pose pp = pose == Pose.Sleep || pose == Pose.Flop ? pose : Pose.Pet;
                if (Go(pp)) { Purr(true); love = Math.Min(100, love + dt * 3); } if (now > petUntil) { Purr(false); if (pose == Pose.Sleep) SetGoal(Goal.Sleep, 40); else if (R.NextDouble() < .3) SetGoal(Goal.Flop, 6); else SetGoal(Goal.Watch, 7); } break;
            case Goal.Meow: if (Go(Pose.Sit)) { Play(new[] { 1, 2, 5 }[R.Next(3)]); PlayClip("meow", 9, 13, false, null); SetGoal(Goal.Watch, 6); } break;
            case Goal.Paw: if (Go(Pose.Sit)) { Play(3); PlayClip("paw", 12, 13, false, null); Burst(3, 5); SetGoal(Goal.Watch, 7); } break;
            case Goal.Stretch: if (Go(Pose.Stand)) { PlayClip("stretch", 16, 9, false, null); SetGoal(Goal.Watch, 6); } break;
            case Goal.Food: Eat(dt); break;
            case Goal.Ball: Chase(dt); break;
            case Goal.Laser: Laser(dt); break;
            case Goal.Duo: if (duo == null) SetGoal(Goal.Watch, 5); else duo.Step(this, dt); break;
        }
    }
    void Eat(double dt)
    {
        Prop f = bowl; if (f == null) foreach (Prop p in fish) if (!p.Held && (f == null || Math.Abs(p.X - x) < Math.Abs(f.X - x))) f = p;
        if (f == null) { if (fish.Count == 0) SetGoal(Goal.Watch, 6); else Go(Pose.Sit); return; }
        double off = (f == bowl ? 118 : 104) * w.S; bool l = f.X < x; if (f == bowl && Mate != null && Mate.goal == Goal.Food && !Mate.held) { bool ml = Mate.x > f.X; if (idx == 1 && (ml == l) || Mate.eatT > 0 && ml == l) l = !ml; }
        double tx = f.X + (l ? off : -off); if (tx < w.Left + 90 * w.S) { tx = f.X + off; l = true; } if (tx > w.Right - 90 * w.S) { tx = f.X - off; l = false; }
        if (Math.Abs(tx - x) > 4 * w.S) { if (eatT > 0 && f != bowl) eatT = 0; targetX = tx; goalRun = f != bowl || Math.Abs(tx - x) > 500 * w.S; Move(dt); return; }
        if (f.Y < w.Ground - 3 || !Go(Pose.Stand) || !Face(l)) return;
        if (eatT == 0) Play(4); double before = eatT; eatT += dt; frame = "eat_" + ((int)(eatT * 11) % 8).ToString("00"); moved = true;
        if ((int)(eatT / 1.6) != (int)(before / 1.6)) Play(4);
        if (R.NextDouble() < dt * 6) parts.Add(new Part { kind = 2, x = 200 + Dir * 102, y = 330, vx = Rnd(-50, 50), vy = Rnd(-90, -40), life = .5, size = Rnd(2.5, 4.5) });
        if (eatT > (f == bowl ? 7.5 : 1.7))
        {
            eatT = 0; if (f == bowl) { hunger = 0; bool other = Mate != null && Mate.goal == Goal.Food && Mate.eatT > 0; SetGoal(Goal.Groom, 6); if (!other) RemoveProp(ref bowl); love = Math.Min(100, love + 8); Burst(0, 3); return; } else { hunger = Math.Max(0, hunger - 15); fish.Remove(f); f.Close(); }
            love = Math.Min(100, love + 8); Burst(0, 3); if (fish.Count == 0 && bowl == null) SetGoal(Goal.Groom, 6);
        }
    }
    void Chase(double dt)
    {
        if (ball == null) { SetGoal(Goal.Watch, 5); return; }
        if (hits >= 7 || now > goalEnd) { SetGoal(R.NextDouble() < .5 ? Goal.Flop : Goal.Watch, 7); return; }
        double d = ball.X - x; if (ball.Held || ball.Y < w.Ground - 260 * w.S) { if (Go(Pose.Sit)) { } goalEnd = Math.Max(goalEnd, now + 6); return; }
        if (Math.Abs(d) > 210 * w.S) { targetX = ball.X; goalRun = true; Move(dt); return; }
        if (!Go(Pose.Stand) || !Face(d < 0)) return;
        Pounce(delegate { if (ball != null) JumpAt(ball.X, 40, 45 * w.S); });
    }
    void HitBall()
    {
        if (ball == null || ball.Held || goal != Goal.Ball) return; if (Math.Abs(ball.X - x) > 150 * w.S) return;
        double s = ball.X < w.Left + 250 * w.S ? 1 : ball.X > w.Right - 250 * w.S ? -1 : Dir; ball.VX = s * Rnd(500, 1150) * w.S; ball.VY = -Rnd(250, 800) * w.S; hits++; energy = Math.Max(0, energy - 2); Log("ball " + hits); if (R.NextDouble() < .35) Play(3);
    }
    void Laser(double dt)
    {
        if (laser == null) { SetGoal(Goal.Watch, 5); return; }
        if (now > goalEnd) { RemoveProp(ref laser); Both(delegate(CatForm c) { c.SetGoal(Goal.Loaf, 15); }); return; }
        double d = laser.X - x, h = w.Ground - laser.Y; if (Math.Abs(d) > 190 * w.S) { targetX = laser.X; goalRun = true; Move(dt); return; }
        if (Math.Abs(d) > 50 * w.S && !Face(d < 0)) return;
        if (h > 700 * w.S) { Go(Pose.Sit); return; }
        if (!Go(Pose.Stand)) return;
        Pounce(delegate { if (laser != null) JumpAt(laser.X, 30, Math.Max(40, Math.Min(420, (w.Ground - laser.Y) / w.S - 110)) * w.S); });
    }

    // ------------------------------------------------------------ Bausteine fuer Duo
    public static World Wd { get { return w; } } public double PosX { get { return x; } } public bool Lft { get { return left; } } public bool Away { get { return userAway; } }
    public bool At(double tx, bool run, bool l, Pose p, double dt)
    {
        if (Math.Abs(tx - x) > 5 * w.S) { targetX = tx; goalRun = run || Math.Abs(tx - x) > 520 * w.S; Move(dt); return false; }
        if (left != l) { if (Go(Pose.Stand)) Face(l); return false; } if (!Go(p)) return false; return clip == null;
    }
    public bool RunTo(double tx, double dt) { targetX = tx; goalRun = true; return Move(dt); }
    public void Clip(string c, int len, int fps) { PlayClip(c, len, fps, false, null); }
    public void Idle(double dt) { if (clip == null && pose == Pose.Stand && Math.Abs(targetX - x) < 6 * w.S) { } }
    public void Lick(double t) { frame = t < .25 ? "lickin_0" + Math.Min(2, (int)(t * 12)) : "lick_" + ((int)(t * 9) % 8).ToString("00"); moved = true; }
    public void Hearts(int n) { Burst(0, n); } public void Stars(int n) { Burst(3, n); } public void Chirp() { Play(3); }
    public void Leap(double tx, double h) { Pounce(delegate { Jump(tx, h); }); }
    public void Startle() { if (held || air) return; clip = null; clipDone = null; pose = Pose.Stand; Jump(x, 75 * w.S); Burst(3, 4); }
    public void Lose() { SetGoal(Goal.Flop, 6); }
    public void Leave(double sec) { duo = null; if (sec < 0) SetGoal(Goal.Stretch, 6); else SetGoal(Goal.Watch, sec + Rnd(0, 5)); }

    // ------------------------------------------------------------ Partikel
    void Burst(int kind, int n) { for (int i = 0; i < n; i++) AddPart(kind, i * .13); }
    void AddPart(int kind, double delay)
    {
        double hx = pose == Pose.Sleep || pose == Pose.Loaf ? 262 : pose == Pose.Flop ? 295 : 222, hy = pose == Pose.Sleep ? 235 : pose == Pose.Flop ? 225 : pose == Pose.Loaf ? 180 : 120; if (left) hx = 400 - hx;
        parts.Add(new Part { kind = kind, x = hx + Rnd(-45, 45), y = hy + Rnd(-10, 15), vx = Rnd(-12, 12), vy = Rnd(-52, -34), t = -delay, life = Rnd(1.3, 1.9), size = kind == 1 ? Rnd(17, 27) : Rnd(15, 25) });
    }
    static void DrawPart(Graphics g, Part p)
    {
        if (p.t < 0) return; double f = p.t / p.life; int a = (int)(255 * Math.Min(1, Math.Min(f * 8, (1 - f) * 2.2))); if (a <= 0) return; float s = (float)(p.size * (.6 + .4 * Math.Min(1, f * 5))), X = (float)(p.x + 6 * Math.Sin(p.t * 4 + p.size)), Y = (float)p.y;
        if (p.kind == 2) { using (Brush b = new SolidBrush(Color.FromArgb(a, 150, 85, 40))) g.FillEllipse(b, X, Y, s, s); return; }
        using (GraphicsPath q = new GraphicsPath())
        {
            if (p.kind == 0) { q.AddBezier(X, Y + s * .5f, X - s * .75f, Y, X - s * .45f, Y - s * .6f, X, Y - s * .18f); q.AddBezier(X, Y - s * .18f, X + s * .45f, Y - s * .6f, X + s * .75f, Y, X, Y + s * .5f); }
            else if (p.kind == 1) using (FontFamily ff = new FontFamily("Segoe UI")) q.AddString("z", ff, 1, s * 1.35f, new PointF(X, Y), StringFormat.GenericTypographic);
            else { PointF[] st = new PointF[8]; for (int i = 0; i < 8; i++) { double r = (i % 2 == 0 ? .55 : .2) * s, an = i * Math.PI / 4; st[i] = new PointF((float)(X + r * Math.Cos(an)), (float)(Y + r * Math.Sin(an))); } q.AddPolygon(st); }
            Color c = p.kind == 0 ? Color.FromArgb(a, 245, 84, 120) : p.kind == 1 ? Color.FromArgb(a, 255, 255, 255) : Color.FromArgb(a, 255, 208, 70);
            using (Pen o = new Pen(p.kind == 1 ? Color.FromArgb(a, 70, 90, 140) : Color.FromArgb(a, 255, 255, 255), 3f)) { o.LineJoin = LineJoin.Round; g.DrawPath(o, q); } using (Brush b = new SolidBrush(c)) g.FillPath(b, q);
        }
    }

    // ------------------------------------------------------------ Takt
    void Tick()
    {
        now = sw.Elapsed.TotalSeconds; double dt = Math.Min(.05, now - lastT); lastT = now;
        if (idx == 1 && !Two) return; if (now - worldT > 1) { worldT = now; Slow(); } if (hidden) return;
        Point m = Mouse(); if (Math.Abs(m.X - lastMouse.X) + Math.Abs(m.Y - lastMouse.Y) > 2) { lastMouse = m; lastMouseMove = now; }
        if (pendingClick > 0 && now > pendingClick) { pendingClick = -1; Clicked(); }
        moved = false;
        if (held) Hang(dt, m); else if (air) Fly(dt); else { Think(dt); if (!moved && !air) Animate(dt); }
        partT -= dt; if (partT <= 0) { partT = .32; if (purring || goal == Goal.Pet && (pose == Pose.Pet || pose == Pose.Flop || pose == Pose.Sleep)) AddPart(0, 0); else if (pose == Pose.Sleep) { AddPart(1, 0); partT = 1.5; } }
        for (int i = parts.Count - 1; i >= 0; i--) { Part p = parts[i]; p.t += dt; if (p.t > 0) { p.x += p.vx * dt; p.y += p.vy * dt; if (p.kind == 2) p.vy += 420 * dt; } if (p.t > p.life) parts.RemoveAt(i); }
        if (idx > 0) { DrawCat(); return; } if (bowl != null && bowl.Age > 60) RemoveProp(ref bowl); if (ball != null) ball.Step(dt); if (bowl != null) bowl.Step(dt); if (laser != null) laser.Step(dt); foreach (Prop f in fish.ToArray()) f.Step(dt);
        DrawCat();
    }
    void Slow()
    {
        UpdateWorld(); double m = 60 * w.S; x = Math.Max(w.Left + m, Math.Min(w.Right - m, x));
        hunger = Math.Min(100, hunger + 100 / 9000.0); energy = Math.Max(0, Math.Min(100, energy + (pose == Pose.Sleep ? .55 : -.022))); love = Math.Max(0, love - .006);
        bool fs = !test && Fullscreen(); if (fs != hidden) { hidden = fs; if (fs) Purr(false); Visible = !fs; if (idx == 0) foreach (Prop p in Props()) p.Visible = !fs; drawn = ""; }
        bool away = !test && IdleSec() > 240; if (away && !userAway) { userAway = true; if (!air && !held && duo == null && !StartDuo(4)) SetGoal(Goal.Sleep, 60); } else if (!away && userAway) { userAway = false; SetGoal(Goal.Stretch, 6); }
        if (!hidden && !(menu != null && menu.Visible)) { Raise(); if (idx == Cats.Count - 1 || !Two) foreach (Prop p in Props()) p.Raise(); }
        if ((int)now % 60 == 0) SaveCfg();
    }
    IEnumerable<Prop> Props() { List<Prop> l = new List<Prop>(fish); if (ball != null) l.Add(ball); if (bowl != null) l.Add(bowl); if (laser != null) l.Add(laser); return l; }
    void Animate(double dt)
    {
        if (clip != null)
        {
            clipT += dt; int i = (int)(clipT * clipFps);
            if (i >= clipLen) { Action d = clipDone; clip = null; clipDone = null; if (d != null) d(); if (clip != null) { frame = clip + "_" + (clipRev ? clipLen - 1 : 0).ToString("00"); return; } }
            else { frame = clip + "_" + (clipRev ? clipLen - 1 - i : i).ToString("00"); return; }
        }
        switch (pose)
        {
            case Pose.Stand: frame = "stand_00"; break;
            case Pose.Sit: LookFrame(dt); break;
            case Pose.Loaf: Blink(dt); frame = "loaf_0" + BlinkLevel(); break;
            case Pose.Sleep: frame = "sleep_" + ((int)(now * 3.2) % 10).ToString("00"); break;
            case Pose.Flop: frame = "flop_" + ((int)(now * 11) % 14).ToString("00"); break;
            case Pose.Pet: frame = "pet_" + ((int)(now * 9) % 14).ToString("00"); break;
            case Pose.Groom: frame = "groom_" + ((int)(now * 11) % 12).ToString("00"); break;
        }
    }
    int BlinkLevel() { return blinkT < 0 ? 0 : blinkT < .05 || blinkT > .17 ? 1 : 2; }
    void Blink(double dt) { if (blinkT >= 0) { blinkT += dt; if (blinkT > .22) { blinkT = -1; blinkAt = now + (R.NextDouble() < .15 ? .15 : Rnd(1.8, 6)); } } else if (now > blinkAt) blinkT = 0; }
    static readonly double[] Defl = { -44, -22, 0, 18, 34, 50, 66 };
    void LookFrame(double dt)
    {
        double wantY = 2, wantP = 1; Prop toy = goal == Goal.Ball ? ball : null; CatForm mt = Mate; bool friend = toy == null && mt != null && (goal == Goal.Duo || now - lastMouseMove > 5 && (mt.air || mt.held || mt.goal == Goal.Zoom || now % 9 < 3)); bool see = toy != null || friend || now - lastMouseMove < 5;
        if (see)
        {
            double tx = toy != null ? toy.X : friend ? mt.x : lastMouse.X, ty = toy != null ? toy.Y : friend ? w.Ground - mt.y - (mt.pose == Pose.Sit || mt.pose == Pose.Stand ? 150 : 60) * w.S : lastMouse.Y; double dx = (tx - (x + Dir * 20 * w.S)) * Dir / w.S, dy = (w.Ground - 165 * w.S - ty) / w.S;
            double a = Math.Atan2(dx, 300) * 180 / Math.PI, p = Math.Atan2(dy, Math.Abs(dx) * .6 + 260) * 180 / Math.PI; int best = 0; for (int i = 1; i < 7; i++) if (Math.Abs(Defl[i] - a) < Math.Abs(Defl[best] - a)) best = i; wantY = best; wantP = p > 24 ? 2 : p < -16 ? 0 : 1;
        }
        else { if (now > attentive) { attentive = now + Rnd(1.5, 4.5); idleY = R.Next(0, 6); idleP = R.NextDouble() < .75 ? 1 : R.Next(3); } wantY = idleY; wantP = idleP; }
        lookStep += dt; if (lookStep > (see ? .05 : .085)) { lookStep = 0; if (yawI != wantY) yawI += Math.Sign(wantY - yawI); else if (pitI != wantP) pitI += Math.Sign(wantP - pitI); }
        if (blinkT < 0) tailT += dt; int t = (int)Math.Round(2 + 2 * Math.Sin(tailT * 2.3) * (Math.Sin(tailT * .5) > -.3 ? 1 : 0)); if (t == 2 || blinkT >= 0) Blink(dt);
        int b = BlinkLevel(); frame = b > 0 ? "blink_" + pitI + yawI + (b - 1) : "look_" + pitI + yawI + t;
    }
    double idleY = 2, idleP = 1;
    void Hang(double dt, Point m)
    {
        double nx = m.X, ny = w.Ground - m.Y; double ax = dt > 0 ? (nx - x) / dt : 0; double nvx = vx * .75 + ax * .25, acc = dt > 0 ? (nvx - vx) / dt : 0; vy = vy * .75 + (dt > 0 ? (ny - 182 * w.S - y) / dt : 0) * .25; vx = nvx; x = nx; y = ny - 182 * w.S;
        angV += (-ang * 60 - angV * 4.5 - acc * .035 / w.S * .6) * dt; angV = Math.Max(-500, Math.Min(500, angV)); ang = Math.Max(-48, Math.Min(48, ang + angV * dt)); phase += dt; frame = "dangle_" + ((int)(phase * 7) % 8).ToString("00");
    }
    double wall = -1; int kicks;
    void Fly(double dt)
    {
        double wm = 112 * w.S;
        if (wall > 0) // am Bildschirmrand: kurz festhalten, dann abstossen
        {
            wall -= dt; frame = "jump_02"; if (wall > 0) { ang = left ? 74 : -74; return; }
            left = !left; vx = Dir * Rnd(520, 860) * w.S; vy = Rnd(520, 760) * w.S; ang = left ? 22 : -22; kicks++; Play(3); Log("abgestossen vom Rand"); return;
        }
        double nx = x + vx * dt; bool hr = vx > 0 && nx > w.Right - wm, hl = vx < 0 && nx < w.Left + wm;
        if ((hr || hl) && Math.Abs(vx) > 220 * w.S && y > 25 * w.S && kicks < 2) { x = hr ? w.Right - wm : w.Left + wm; left = hl; vx = vy = 0; wall = .17; ang = left ? 74 : -74; frame = "jump_02"; Log("am Rand"); return; }
        vy -= 2600 * w.S * dt; x += vx * dt; y += vy * dt; ang *= Math.Exp(-7 * dt); double m = 70 * w.S;
        if (x < w.Left + m) { x = w.Left + m; vx = Math.Abs(vx) * .4; } if (x > w.Right - m) { x = w.Right - m; vx = -Math.Abs(vx) * .4; }
        double lim = w.Ground - w.Top - 100 * w.S; if (y > lim) { y = lim; vy = Math.Min(vy, 0); }
        frame = vy > 200 * w.S ? "jump_01" : vy > -350 * w.S ? "jump_02" : "jump_03";
        if (y <= 0) { double v = -vy; y = 0; vx = vy = ang = 0; air = false; kicks = 0; pose = Pose.Stand; clip = null; Log("land"); HitBall(); PlayClip("crouch", v > 900 * w.S ? 3 : 2, 16, false, null); }
    }
    void DrawCat()
    {
        double s = w.S; int W = (int)(400 * s), H = (int)(375 * s); double gy = 75 + 277; // Bodenlinie im Bild
        int px = (int)Math.Round(x - 200 * s), py = (int)Math.Round(w.Ground - gy * s - y); int an = (int)Math.Round(ang);
        string key = frame + left + an + "," + px + "," + py + "," + s; if (key == drawn && parts.Count == 0) return; bool hadParts = parts.Count > 0; drawn = hadParts ? "" : key;
        using (Bitmap c = new Bitmap(W, H, PixelFormat.Format32bppPArgb)) using (Graphics g = Graphics.FromImage(c))
        {
            if (!Pak.Has(frame)) { Log("FEHLT " + frame); frame = "stand_00"; }
            Bitmap f = Pak.Scaled(frame, s, left, idx == 1);
            if (an != 0) { float cx = W / 2f, cy = (float)((75 + 95) * s); g.InterpolationMode = InterpolationMode.HighQualityBilinear; g.TranslateTransform(cx, cy); g.RotateTransform(an); g.TranslateTransform(-cx, -cy); }
            g.DrawImage(f, new Rectangle(0, (int)Math.Round(75 * s), f.Width, f.Height)); g.ResetTransform();
            if (parts.Count > 0) { g.SmoothingMode = SmoothingMode.AntiAlias; g.ScaleTransform((float)s, (float)s); g.TranslateTransform(0, 75); foreach (Part p in parts) DrawPart(g, p); }
            Put(c, px, py); if (test && now - shotT > .5) { shotT = now; try { c.Save(log + idx + ".png", ImageFormat.Png); } catch { } }
        }
    }
    double shotT;

    // ------------------------------------------------------------ Maus
    Point Mouse() { return useTestPt ? testPt : Cursor.Position; }
    Point Scr(MouseEventArgs e) { Native.RC r; Native.GetWindowRect(Handle, out r); return new Point(r.l + e.X, r.t + e.Y); }
    void OnDown(object o, MouseEventArgs e) { if (e.Button != MouseButtons.Left) return; down = true; dragged = false; downPt = Scr(e); }
    void OnMove(object o, MouseEventArgs e)
    {
        Point p = Scr(e); if (test) { testPt = p; useTestPt = true; }
        if (down)
        {
            if (!dragged && Math.Abs(p.X - downPt.X) + Math.Abs(p.Y - downPt.Y) > 8) { dragged = held = true; air = false; wall = -1; kicks = 0; wiggle = -1; clip = null; clipDone = null; vx = vy = ang = angV = 0; pose = Pose.Stand; SetGoal(Goal.Watch, 6); Play(3); Log("held"); }
            return;
        }
        double d = Math.Abs(p.X - lastPt.X) + Math.Abs(p.Y - lastPt.Y); lastPt = p; if (d > 200) return; if (now - strokeT > .6) stroke = 0; strokeT = now; stroke += d;
        if (stroke > 150 * w.S + 40 && !air && !held && goal != Goal.Food && goal != Goal.Laser && !(goal == Goal.Ball) && !(goal == Goal.Zoom)) { if (goal != Goal.Pet) { SetGoal(Goal.Pet, 999); } petUntil = now + 1.5; }
    }
    void OnUp(object o, MouseEventArgs e)
    {
        if (e.Button == MouseButtons.Right) { ShowMenu(); return; } if (e.Button != MouseButtons.Left || !down) return; down = false;
        if (held) { held = false; air = true; vx = Math.Max(-1500, Math.Min(1500, vx)); vy = Math.Max(-1500, Math.Min(1700, vy)); if (Math.Abs(vx) > 150) left = vx < 0; Log("drop"); return; }
        if (pendingClick > 0) { pendingClick = -1; if (!air) { SetGoal(Goal.Flop, 7); Play(3); Log("doubleclick"); } } else pendingClick = now + .28;
    }
    void Clicked()
    {
        if (air || held) return; Log("click"); if (pose == Pose.Sleep) { SetGoal(Goal.Stretch, 6); Play(3); return; }
        if (pose == Pose.Flop) { Play(3); Burst(0, 4); return; } SetGoal(R.NextDouble() < .55 ? Goal.Paw : Goal.Meow, 5);
    }

    // ------------------------------------------------------------ Menue
    void Free() { if (pose == Pose.Sleep) energy = Math.Max(energy, 30); }
    void CallCat() { Free(); double cx = Cursor.Position.X; WalkTo(cx, Math.Abs(cx - x) > 350 * w.S); SetGoal(Goal.Call, 25); }
    Prop NewProp(string kind, double k, bool through, double px, double py) { Prop p = new Prop(w, kind, k, through); p.X = px; p.Y = py; p.Show(); return p; }
    void RemoveProp(ref Prop p) { if (p != null) { p.Close(); p.Dispose(); p = null; } }
    void ToggleBall()
    {
        if (ball != null) { RemoveProp(ref ball); return; } Free(); ball = NewProp("ball", .42, false, Math.Max(w.Left + 80, Math.Min(w.Right - 80, x + Dir * 260 * w.S)), w.Ground - 420 * w.S); ball.VX = Rnd(-200, 200) * w.S;
        ball.Remove += delegate { BeginInvoke((Action)delegate { RemoveProp(ref ball); }); }; ball.MouseUp += delegate { Both(delegate(CatForm c) { if (!c.held && !c.air && c.goal != Goal.Food) c.SetGoal(Goal.Ball, 45); }); }; Both(delegate(CatForm c) { c.Free(); c.SetGoal(Goal.Ball, 45); });
    }
    void Feed() { if (bowl != null) return; Free(); double bx = x + (x < (w.Left + w.Right) / 2 ? 1 : -1) * 330 * w.S; bowl = NewProp("bowl", .5, true, bx, w.Ground - 120 * w.S); Both(delegate(CatForm c) { c.Free(); c.SetGoal(Goal.Food, 60); }); }
    void Treat() { if (fish.Count >= 6) return; Free(); double fx = Math.Max(w.Left + 60 * w.S, Math.Min(w.Right - 60 * w.S, Cursor.Position.X + Rnd(-60, 60))); fish.Add(NewProp("fish", .42, false, fx, Math.Min(Cursor.Position.Y, w.Ground - 150 * w.S))); Both(delegate(CatForm c) { if (c.goal != Goal.Food) { c.Free(); c.SetGoal(Goal.Food, 60); } }); }
    void ToggleLaser() { if (laser != null) { RemoveProp(ref laser); Both(delegate(CatForm c) { c.SetGoal(Goal.Watch, 6); }); return; } laser = NewProp("laser", 1, true, Cursor.Position.X, Cursor.Position.Y); Both(delegate(CatForm c) { c.Free(); c.SetGoal(Goal.Laser, 45); }); }
    string Mood() { string a = hunger > 75 ? "hungrig" : hunger > 45 ? "könnte was essen" : "satt"; string b = pose == Pose.Sleep ? "schläft" : energy < 25 ? "müde" : energy > 75 ? "munter" : "entspannt"; string c = love > 75 ? "liebt dich" : love > 40 ? "mag dich" : "will gestreichelt werden"; return a + ", " + b + ", " + c; }
    static string LinkPath { get { return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Startup), "Ragdoll-Katze.lnk"); } }
    void ToggleAuto()
    {
        try
        {
            if (File.Exists(LinkPath)) { File.Delete(LinkPath); return; }
            Type t = Type.GetTypeFromProgID("WScript.Shell"); object sh = Activator.CreateInstance(t); object l = t.InvokeMember("CreateShortcut", BindingFlags.InvokeMethod, null, sh, new object[] { LinkPath });
            l.GetType().InvokeMember("TargetPath", BindingFlags.SetProperty, null, l, new object[] { Application.ExecutablePath }); l.GetType().InvokeMember("Save", BindingFlags.InvokeMethod, null, l, null);
        }
        catch (Exception ex) { MessageBox.Show("Der Autostart ließ sich nicht ändern:\n" + ex.Message, "Ragdoll-Katze"); }
    }
    ToolStripMenuItem Item(string t, Action a) { ToolStripMenuItem i = new ToolStripMenuItem(t); i.Click += delegate { a(); }; return i; }
    void BuildMenu() { menu = new ContextMenuStrip(); menu.Opening += delegate { Fill(); }; Fill(); }
    void Fill()
    {
        menu.Items.Clear(); ToolStripMenuItem h = new ToolStripMenuItem(CatName + ": " + Mood()); h.Enabled = false; menu.Items.Add(h); menu.Items.Add(new ToolStripSeparator());
        menu.Items.Add(Item("Leckerli geben", Treat)); menu.Items.Add(Item("Napf füllen", Feed)); menu.Items.Add(Item(ball == null ? "Wollknäuel holen" : "Wollknäuel wegräumen", ToggleBall)); menu.Items.Add(Item(laser == null ? "Laserpointer an" : "Laserpointer aus", ToggleLaser)); menu.Items.Add(new ToolStripSeparator());
        menu.Items.Add(Item("Herrufen", CallCat)); menu.Items.Add(Item("Pfötchen geben", delegate { Free(); SetGoal(Goal.Paw, 9); })); menu.Items.Add(Item("Bauch zeigen", delegate { SetGoal(Goal.Flop, 10); })); menu.Items.Add(Item("Flitzen lassen", delegate { Free(); WalkTo(x < (w.Left + w.Right) / 2 ? w.Right : w.Left, true); SetGoal(Goal.Zoom, 15); })); menu.Items.Add(Item(pose == Pose.Sleep ? "Aufwecken" : "Schlafen legen", delegate { if (pose == Pose.Sleep) { Free(); SetGoal(Goal.Stretch, 6); } else { energy = Math.Min(energy, 60); SetGoal(Goal.Sleep, 180); } })); menu.Items.Add(new ToolStripSeparator());
        if (Two) { ToolStripMenuItem du = new ToolStripMenuItem("Zusammen"); string[] dn = { "Köpfchen geben", "Putzen", "Raufen", "Fangen spielen", "Kuscheln und schlafen", "Anschleichen" }; for (int i = 0; i < 6; i++) { int k = i; du.DropDownItems.Add(Item(dn[i], delegate { Both(delegate(CatForm c) { c.Free(); if (c.goal != Goal.Watch) c.SetGoal(Goal.Watch, 5); }); StartDuo(k); })); } menu.Items.Add(du); }
        ToolStripMenuItem tw = Item("Zwei Katzen", ToggleTwo); tw.Checked = Two; menu.Items.Add(tw);
        ToolStripMenuItem sz = new ToolStripMenuItem("Größe"); string[] n = { "Klein", "Mittel", "Groß" }; for (int i = 0; i < 3; i++) { int k = i; ToolStripMenuItem q = Item(n[i], delegate { size = k; UpdateWorld(); foreach (CatForm c in Cats) c.drawn = ""; SaveCfg(); }); q.Checked = size == i; sz.DropDownItems.Add(q); } menu.Items.Add(sz);
        ToolStripMenuItem so = Item("Geräusche", delegate { sound = !sound; if (!sound) { Purr(false); snd[1].Stop(); } SaveCfg(); }); so.Checked = sound; menu.Items.Add(so);
        ToolStripMenuItem au = Item("Mit Windows starten", ToggleAuto); au.Checked = File.Exists(LinkPath); menu.Items.Add(au); menu.Items.Add(Item("Umbenennen …", Rename)); menu.Items.Add(Item("Über die Aufnahmen …", About)); menu.Items.Add(new ToolStripSeparator()); menu.Items.Add(Item("Beenden", delegate { Cats[0].Close(); }));
    }
    static void About() { MessageBox.Show("Miauen: „Felis silvestris catus meows“ von Tobias Puderer, Wikimedia Commons, Lizenz CC BY-SA 3.0 (creativecommons.org/licenses/by-sa/3.0). Geschnitten, gefiltert und für die zweite Katze höher abgespielt. Die bearbeiteten Miaus stehen unter derselben Lizenz.\n\nSchnurren: „Purring cat bertie“ von jim_mowatt, gemeinfrei.", "Ragdoll-Katze"); }
    void ToggleTwo()
    {
        if (Two) { Cats[1].SetGoal(Goal.Watch, 5); Cats[1].Purr(false); Two = false; Cats[1].Hide(); if (idx == 1) Cats[0].SaveCfg(); }
        else { Two = true; Cats[1].x = x + (x < (w.Left + w.Right) / 2 ? 1 : -1) * 400 * w.S; Cats[1].drawn = ""; Cats[1].hidden = false; Cats[1].Show(); Cats[1].SetGoal(Goal.Meow, 5); }
        SaveCfg();
    }
    void ShowMenu() { Fill(); menu.Show(Cursor.Position, ToolStripDropDownDirection.AboveRight); Native.SetWindowPos(menu.Handle, (IntPtr)(-1), 0, 0, 0, 0, 0x13); }
    void Rename()
    {
        using (Form f = new Form())
        {
            f.Text = "Wie heißt deine Katze?"; f.Font = new Font("Segoe UI", 10); f.FormBorderStyle = FormBorderStyle.FixedDialog; f.MinimizeBox = f.MaximizeBox = false; f.StartPosition = FormStartPosition.CenterScreen; f.TopMost = true; f.AutoSize = true; f.AutoSizeMode = AutoSizeMode.GrowAndShrink; f.Padding = new Padding(14);
            FlowLayoutPanel p = new FlowLayoutPanel(); p.AutoSize = true; p.Dock = DockStyle.Fill; TextBox t = new TextBox(); t.Width = 260; t.MaxLength = 24; t.Text = CatName; Button b = new Button(); b.Text = "Übernehmen"; b.AutoSize = true; b.DialogResult = DialogResult.OK; p.Controls.Add(t); p.Controls.Add(b); f.Controls.Add(p); f.AcceptButton = b;
            if (f.ShowDialog() == DialogResult.OK && t.Text.Trim() != "") { CatName = t.Text.Trim(); if (tray != null) tray.Text = CatName; SaveCfg(); }
        }
    }
    void LoadCfg()
    {
        try
        {
            if (test || !File.Exists(cfg)) return; foreach (string l in File.ReadAllLines(cfg))
            {
                int i = l.IndexOf('='); if (i < 0) continue; string k = l.Substring(0, i), v = l.Substring(i + 1); if (k == "zwei") { Two = v != "0"; continue; } bool sec = k.EndsWith("2"); if (sec) k = k.Substring(0, k.Length - 1); if (sec != (idx == 1) && k != "groesse" && k != "ton") continue; double d; double.TryParse(v, NumberStyles.Float, CultureInfo.InvariantCulture, out d);
                if (k == "name" && v != "") CatName = v.Length > 24 ? v.Substring(0, 24) : v; else if (k == "groesse") size = Math.Max(0, Math.Min(2, (int)d)); else if (k == "ton") sound = v == "1"; else if (k == "hunger") hunger = Math.Max(0, Math.Min(100, d)); else if (k == "energie") energy = Math.Max(20, Math.Min(100, d)); else if (k == "liebe") love = Math.Max(0, Math.Min(100, d));
            }
        }
        catch { }
    }
    void SaveCfg()
    {
        if (test) return; try
        {
            CultureInfo c = CultureInfo.InvariantCulture; List<string> l = new List<string>(new[] { "zwei=" + (Two ? 1 : 0), "groesse=" + size, "ton=" + (sound ? 1 : 0) });
            foreach (CatForm k in Cats) { string n = k.idx == 1 ? "2" : ""; l.Add("name" + n + "=" + k.CatName); l.Add("hunger" + n + "=" + k.hunger.ToString("0.0", c)); l.Add("energie" + n + "=" + k.energy.ToString("0.0", c)); l.Add("liebe" + n + "=" + k.love.ToString("0.0", c)); }
            File.WriteAllLines(cfg, l.ToArray());
        }
        catch { }
    }
    protected override void WndProc(ref Message m)
    {
        if (test && m.Msg == 0x8001) { int c = (int)m.WParam; Log("cmd " + c); if (c == 0) ToggleBall(); if (c == 1) Feed(); if (c == 2) Treat(); if (c == 3) ToggleLaser(); if (c == 4) SetGoal(Goal.Sleep, 6); if (c == 5) { WalkTo(w.Right, true); SetGoal(Goal.Zoom, 15); } if (c == 6) SetGoal(Goal.Groom, 3); if (c == 7) SetGoal(Goal.Loaf, 3); if (c == 8) { useTestPt = false; } if (c == 9) Close(); if (c == 10) { WalkTo(w.Left + 400, false); SetGoal(Goal.Wander, 15); } if (c == 11) sound = false; if (c == 13 || c == 14) { SetGoal(Goal.Watch, 30); clip = null; x = c == 13 ? w.Right - 420 * w.S : w.Left + 420 * w.S; y = 200 * w.S; vx = (c == 13 ? 1 : -1) * 1300; vy = 420 * w.S; left = c == 14; air = true; } if (c == 15) Prop.TestX = (int)m.LParam; if (c == 12) { Purr(false); SetGoal(Goal.Watch, 30); } if (c >= 20 && c < 26) { Mate.SetGoal(Goal.Watch, 30); SetGoal(Goal.Watch, 30); if (!StartDuo(c - 20)) Log("DUO ABGELEHNT"); } return; }
        base.WndProc(ref m);
    }
    protected override void OnFormClosing(FormClosingEventArgs e) { timer.Stop(); Purr(false); SaveCfg(); if (tray != null) { tray.Visible = false; tray.Dispose(); } base.OnFormClosing(e); }
}

/// <summary>Ein gemeinsames Erlebnis zweier Katzen. Beide rufen Step auf; Phasen wechseln erst, wenn beide bereit sind.</summary>
class Duo
{
    public CatForm A, B; public readonly int Kind; int phase, n; bool ra, rb; double age, t, dist, ax, bx, side; bool started;
    public static int Pick(Random r) { double v = r.NextDouble(); return v < .22 ? 0 : v < .42 ? 1 : v < .60 ? 2 : v < .80 ? 3 : v < .90 ? 4 : 5; }
    public Duo(CatForm a, CatForm b, int kind) { A = a; B = b; Kind = kind; }
    void Next() { phase++; t = 0; ra = rb = false; }
    void Place(double d)
    {
        double S = CatForm.Wd.S, L = CatForm.Wd.Left + 130 * S, R = CatForm.Wd.Right - 130 * S; dist = d * S; bx = Math.Max(L, Math.Min(R, B.PosX)); side = A.PosX < bx ? -1 : 1; ax = bx + side * dist; if (ax < L || ax > R) { side = -side; ax = bx + side * dist; }
    }
    public void Step(CatForm c, double dt)
    {
        bool a = c == A; double S = CatForm.Wd.S; if (!started) { started = true; Place(Kind == 0 ? 285 : Kind == 1 ? 165 : Kind == 2 ? 200 : Kind == 4 ? 165 : 520); }
        if (a) { age += dt; t += dt; } if (age > 45 && !(Kind == 4 && phase > 0)) { End(5); return; }
        bool face = a ? side > 0 : side < 0; // einander ansehen
        switch (Kind)
        {
            case 0: // Koepfchen geben
                if (phase == 0) { if (Ready(a, c.At(a ? ax : bx, false, face, Pose.Stand, dt))) { Next(); A.Clip("bump", 9, 11); B.Clip("bump", 9, 11); A.Hearts(4); A.Chirp(); } }
                else if (Ready(a, true) && t > .9) { if (n++ == 0) { phase = 0; Next(); A.Clip("bump", 9, 11); B.Clip("bump", 9, 11); B.Hearts(4); } else End(8); }
                break;
            case 1: // gegenseitig putzen
                if (phase % 2 == 0) { if (Ready(a, c.At(a ? ax : bx, false, face, (phase == 0) == a ? Pose.Sit : Pose.Pet, dt))) Next(); }
                else { bool licker = (phase == 1) == a; if (licker) c.Lick(t); else c.Idle(dt); if (a && t > 6.5) { A.Hearts(2); B.Hearts(2); if (phase == 1) Next(); else End(8); } }
                break;
            case 2: // Raufen
                if (phase == 0) { if (Ready(a, c.At(a ? ax : bx, false, face, Pose.Sit, dt))) Next(); }
                else if (t > .62 && (n % 2 == 0) == a) { t = 0; n++; if (n > 7) { CatForm l = a ? B : A; End(6); l.Lose(); return; } c.Clip("swat", 8, 15); (a ? B : A).Stars(2); if (n % 4 == 1) c.Chirp(); }
                else if (!a) c.Idle(dt); else c.Idle(dt);
                break;
            case 3: Tag(c, a, dt); break;
            case 4: // zusammen schlafen
                if (phase == 0) { if (Ready(a, c.At(a ? ax : B.PosX, false, B.Lft, Pose.Sleep, dt))) { Next(); A.Hearts(3); n = 0; } }
                else { c.Idle(dt); if (a && t > 90 && !A.Away) End(-1); }
                break;
            case 5: // Anschleichen, Erschrecken, dann Fangen
                if (phase == 0) { if (Ready(a, c.At(a ? ax : bx, false, a ? face : !face, a ? Pose.Stand : Pose.Sit, dt))) Next(); }
                else if (phase == 1) { if (a) { Next(); phase = 2; double to = bx - side * 170 * S; A.Leap(to, 130 * S); } }
                else if (phase == 2) { if (a) { phase = 3; t = 0; B.Startle(); A.Chirp(); } else c.Idle(dt); }
                else { if (a && t > .8) { phase = 10; t = 0; n = 1; CatForm x = A; A = B; B = x; side = A.PosX < B.PosX ? -1 : 1; } }
                if (phase >= 10) Tag(c, c == A, dt);
                break;
        }
    }
    /// <summary>Fangen: A flieht, B jagt; am Rand werden die Rollen getauscht.</summary>
    void Tag(CatForm c, bool a, double dt)
    {
        double S = CatForm.Wd.S, L = CatForm.Wd.Left + 150 * S, R = CatForm.Wd.Right - 150 * S; if (phase == 0) { phase = 10; side = A.PosX < B.PosX ? -1 : 1; t = 0; }
        double goal = side < 0 ? L : R;
        if (a) { if (c.RunTo(goal, dt)) { n++; if (n >= 4) { CatForm lo = A, wi = B; End(6); lo.Lose(); wi.Chirp(); return; } CatForm x = A; A = B; B = x; side = -side; t = 0; } }
        else { double to = A.PosX - side * 260 * S; if ((to - c.PosX) * side > 6 * S && t > .25) c.RunTo(to, dt); else c.Idle(dt); }
    }
    bool Ready(bool a, bool r) { if (a) ra = r; else rb = r; return ra && rb; }
    void End(double sec) { CatForm x = A, y = B; x.Leave(sec); y.Leave(sec); }
}

static class Program
{
    [STAThread]
    static void Main(string[] args)
    {
        bool first; using (Mutex m = new Mutex(true, "RagdollKatzeTaskleiste", out first))
        {
            if (!first) return; Native.SetProcessDPIAware(); Application.EnableVisualStyles(); Application.SetCompatibleTextRenderingDefault(false); Pak.Load(); CatForm one = new CatForm(args, 0); new CatForm(args, 1); Application.Run(one);
        }
    }
}

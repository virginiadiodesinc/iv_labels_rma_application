# pin-setup.ps1
# Creates a per-user Start Menu shortcut tagged with the same app ID that
# main.py sets, so Windows treats the running window and the pin as one app.

$ErrorActionPreference = "Stop"

$AppId   = "IVLabels.Components.App"   # must match APP_ID in main.py
$RootDir = Split-Path -Parent $PSScriptRoot
$LnkPath = Join-Path ([Environment]::GetFolderPath("Programs")) "IV Labels App.lnk"

$shortcut = (New-Object -ComObject WScript.Shell).CreateShortcut($LnkPath)
$shortcut.TargetPath       = "$env:SystemRoot\System32\cmd.exe"
$shortcut.Arguments        = "/c `"$RootDir\launcher.bat`""
$shortcut.WorkingDirectory = $RootDir
$shortcut.IconLocation     = "$RootDir\app\static\img\IVL.ico,0"
$shortcut.Save()

# WScript.Shell can't set the app ID, so use the Windows property store directly
Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
using System.Runtime.InteropServices.ComTypes;

public static class ShortcutAppId
{
    [StructLayout(LayoutKind.Sequential, Pack = 4)]
    struct PropertyKey { public Guid fmtid; public uint pid; }

    [StructLayout(LayoutKind.Sequential)]
    struct PropVariant { public ushort vt, r1, r2, r3; public IntPtr p, p2; }

    [ComImport, Guid("886d8eeb-8cf2-4446-8d02-cdba1dbdcf99"),
     InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface IPropertyStore
    {
        void GetCount(out uint count);
        void GetAt(uint index, out PropertyKey key);
        void GetValue(ref PropertyKey key, out PropVariant value);
        void SetValue(ref PropertyKey key, ref PropVariant value);
        void Commit();
    }

    [ComImport, Guid("00021401-0000-0000-C000-000000000046")]
    class ShellLink { }

    public static void Set(string path, string appId)
    {
        object link = new ShellLink();
        IPersistFile file = (IPersistFile)link;
        file.Load(path, 2);  // read/write

        PropertyKey key = new PropertyKey();
        key.fmtid = new Guid("9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3");
        key.pid = 5;         // System.AppUserModel.ID

        PropVariant value = new PropVariant();
        value.vt = 31;       // string
        value.p = Marshal.StringToCoTaskMemUni(appId);
        try
        {
            IPropertyStore store = (IPropertyStore)link;
            store.SetValue(ref key, ref value);
            store.Commit();
            file.Save(path, true);
        }
        finally { Marshal.FreeCoTaskMem(value.p); }
    }
}
"@

[ShortcutAppId]::Set($LnkPath, $AppId)

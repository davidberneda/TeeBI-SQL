using System;
using System.Runtime.InteropServices;

public class Sales {
    const string Lib = "TeeBISQL.dll";
    [DllImport(Lib, CallingConvention = CallingConvention.Cdecl)]
    static extern IntPtr teebi_open();
    [DllImport(Lib, CallingConvention = CallingConvention.Cdecl)]
    static extern IntPtr teebi_query(IntPtr db, [MarshalAs(UnmanagedType.LPUTF8Str)] string sql);
    [DllImport(Lib, CallingConvention = CallingConvention.Cdecl)]
    static extern IntPtr teebi_error(IntPtr db);
    [DllImport(Lib, CallingConvention = CallingConvention.Cdecl)]
    static extern void teebi_free(IntPtr result);
    [DllImport(Lib, CallingConvention = CallingConvention.Cdecl)]
    static extern void teebi_close(IntPtr db);

    public static void Main() {
        IntPtr db = teebi_open();
        if (db == IntPtr.Zero) throw new Exception("Cannot open TeeBI");
        try {
            IntPtr result = teebi_query(db, "SELECT SUM(Amount) AS total FROM 'sales.csv'");
            if (result == IntPtr.Zero)
                throw new Exception(Marshal.PtrToStringUTF8(teebi_error(db)));
            try { Console.WriteLine(Marshal.PtrToStringUTF8(result)); }
            finally { teebi_free(result); }
        } finally { teebi_close(db); }
    }
}

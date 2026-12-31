using System;
using System.Runtime.InteropServices;

namespace TeeBI;

public static class Sql
{
    private const string Lib = "TeeBISQL";
    private static readonly object Gate = new();

    [DllImport(Lib, CallingConvention = CallingConvention.Cdecl)]
    private static extern IntPtr teebi_open();
    [DllImport(Lib, CallingConvention = CallingConvention.Cdecl)]
    private static extern IntPtr teebi_query_format(IntPtr db,
        [MarshalAs(UnmanagedType.LPUTF8Str)] string sql,
        [MarshalAs(UnmanagedType.LPUTF8Str)] string format);
    [DllImport(Lib, CallingConvention = CallingConvention.Cdecl)]
    private static extern IntPtr teebi_error(IntPtr db);
    [DllImport(Lib, CallingConvention = CallingConvention.Cdecl)]
    private static extern void teebi_free(IntPtr result);
    [DllImport(Lib, CallingConvention = CallingConvention.Cdecl)]
    private static extern void teebi_close(IntPtr db);

    public static string Query(string sql, string format = "json")
    {
        ArgumentNullException.ThrowIfNull(sql);
        ArgumentNullException.ThrowIfNull(format);
        if (sql.Contains('\0') || format.Contains('\0'))
            throw new ArgumentException("Embedded NUL");
        lock (Gate)
        {
            var db = teebi_open();
            if (db == IntPtr.Zero) throw new InvalidOperationException("Cannot open TeeBI-SQL");
            try
            {
                var result = teebi_query_format(db, sql, format);
                if (result == IntPtr.Zero)
                    throw new InvalidOperationException(Marshal.PtrToStringUTF8(teebi_error(db)));
                try { return Marshal.PtrToStringUTF8(result); }
                finally { teebi_free(result); }
            }
            finally { teebi_close(db); }
        }
    }
}

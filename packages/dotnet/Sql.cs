using System.Collections;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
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

    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    private delegate int Resolver(IntPtr user, [MarshalAs(UnmanagedType.LPUTF8Str)] string path, IntPtr sink);
    [DllImport(Lib, CallingConvention = CallingConvention.Cdecl)]
    private static extern void teebi_set_resolver(IntPtr db, Resolver callback, IntPtr user);
    [DllImport(Lib, CallingConvention = CallingConvention.Cdecl)]
    private static extern void teebi_source_error(IntPtr sink, [MarshalAs(UnmanagedType.LPUTF8Str)] string message);
    [DllImport(Lib, CallingConvention = CallingConvention.Cdecl)]
    private static extern int teebi_column(IntPtr sink, [MarshalAs(UnmanagedType.LPUTF8Str)] string name,
        int kind, int count, IntPtr data, byte[] missing);

    private static int Send(IntPtr sink, string name, object[] values, Type type)
    {
        type = Nullable.GetUnderlyingType(type) ?? type;
        var missing = values.Select(x => (byte)(x == null ? 1 : 0)).ToArray();
        int kind;
        Array data;
        if (type == typeof(string))
        {
            if (values.Any(x => ((string)x)?.Contains('\0') == true)) throw new ArgumentException("Embedded NUL");
            kind = 3;
            data = values.Select(x => Marshal.StringToCoTaskMemUTF8((string)x)).ToArray();
        }
        else if (type == typeof(bool))
        {
            kind = 4;
            data = values.Select(x => Convert.ToByte(x)).ToArray();
        }
        else if (type == typeof(DateTime))
        {
            kind = 5;
            data = values.Select(x => x == null ? 0 : ((DateTime)x).ToOADate()).ToArray();
        }
        else if (type == typeof(float) || type == typeof(double) || type == typeof(decimal))
        {
            kind = 2;
            data = values.Select(x => Convert.ToDouble(x)).ToArray();
        }
        else if (Type.GetTypeCode(type) is >= TypeCode.SByte and <= TypeCode.UInt64)
        {
            kind = 1;
            data = values.Select(x => Convert.ToInt64(x)).ToArray();
        }
        else throw new ArgumentException("Unsupported column " + name);
        var pin = GCHandle.Alloc(data, GCHandleType.Pinned);
        try { return teebi_column(sink, name, kind, values.Length, pin.AddrOfPinnedObject(), missing); }
        finally
        {
            pin.Free();
            if (data is IntPtr[] strings)
                foreach (var p in strings) Marshal.FreeCoTaskMem(p);
        }
    }

    private static int Resolve(IntPtr sink, object value)
    {
        if (value is string || value is not IEnumerable source)
            return Send(sink, "Value", new[] { value }, value?.GetType() ?? typeof(string));
        var rows = source.Cast<object>().ToArray();
        var type = source.GetType().GetInterfaces().FirstOrDefault(t => t.IsGenericType &&
            t.GetGenericTypeDefinition() == typeof(IEnumerable<>))?.GetGenericArguments()[0];
        if (type == null || type == typeof(object)) type = rows.FirstOrDefault(x => x != null)?.GetType() ?? typeof(string);
        if (Type.GetTypeCode(type) != TypeCode.Object || Nullable.GetUnderlyingType(type) != null)
            return Send(sink, "Value", rows, type);
        foreach (var p in type.GetProperties(BindingFlags.Instance | BindingFlags.Public))
            if (p.GetMethod?.IsPublic == true && p.GetIndexParameters().Length == 0 &&
                Send(sink, p.Name, rows.Select(x => p.GetValue(x)).ToArray(), p.PropertyType) != 0) return -1;
        foreach (var f in type.GetFields(BindingFlags.Instance | BindingFlags.Public))
            if (Send(sink, f.Name, rows.Select(f.GetValue).ToArray(), f.FieldType) != 0) return -1;
        return 0;
    }

    public static string Query(string sql, string format = "json") => Query(sql, null, format);

    public static string Query(string sql, IDictionary<string, IEnumerable> sources, string format = "json")
        => Query<IEnumerable>(sql, sources, format);

    public static string Query<T>(string sql, IDictionary<string, T> sources, string format = "json")
    {
        ArgumentNullException.ThrowIfNull(sql);
        ArgumentNullException.ThrowIfNull(format);
        if (sql.Contains('\0') || format.Contains('\0'))
            throw new ArgumentException("Embedded NUL");
        lock (Gate)
        {
            var db = teebi_open();
            if (db == IntPtr.Zero) throw new InvalidOperationException("Cannot open TeeBI-SQL");
            Resolver callback = null;
            try
            {
                if (sources != null)
                {
                    var lookup = new Dictionary<string, T>(sources, StringComparer.OrdinalIgnoreCase);
                    callback = (user, path, sink) =>
                    {
                        try { return lookup.TryGetValue(path, out var rows) ? Resolve(sink, rows) : -1; }
                        catch (Exception e) { teebi_source_error(sink, e.Message); return -1; }
                    };
                    teebi_set_resolver(db, callback, IntPtr.Zero);
                }
                var result = teebi_query_format(db, sql, format);
                if (result == IntPtr.Zero)
                    throw new InvalidOperationException(Marshal.PtrToStringUTF8(teebi_error(db)));
                try { return Marshal.PtrToStringUTF8(result); }
                finally { teebi_free(result); }
            }
            finally { teebi_close(db); GC.KeepAlive(callback); }
        }
    }
}

import 'dart:ffi';
import 'dart:io';
import 'package:ffi/ffi.dart';

typedef Handle = Pointer<Void>;
typedef TextPtr = Pointer<Utf8>;

void main() {
  final file = Platform.isWindows ? 'TeeBISQL.dll'
      : Platform.isMacOS ? 'libTeeBISQL.dylib' : 'libTeeBISQL.so';
  final lib = DynamicLibrary.open(File(file).absolute.path);
  final open = lib.lookupFunction<Handle Function(), Handle Function()>('teebi_open');
  final query = lib.lookupFunction<TextPtr Function(Handle, TextPtr),
      TextPtr Function(Handle, TextPtr)>('teebi_query');
  final error = lib.lookupFunction<TextPtr Function(Handle),
      TextPtr Function(Handle)>('teebi_error');
  final release = lib.lookupFunction<Void Function(Handle),
      void Function(Handle)>('teebi_free');
  final close = lib.lookupFunction<Void Function(Handle),
      void Function(Handle)>('teebi_close');

  final db = open();
  if (db == nullptr) throw StateError('Cannot open TeeBI');
  try {
    final sql = "SELECT SUM(Amount) AS total FROM 'sales.csv'".toNativeUtf8();
    try {
      final result = query(db, sql);
      if (result == nullptr) throw StateError(error(db).toDartString());
      try {
        print(result.toDartString());
      } finally {
        release(result.cast<Void>());
      }
    } finally {
      malloc.free(sql);
    }
  } finally {
    close(db);
  }
}

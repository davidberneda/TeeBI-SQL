# TeeBI-SQL for Android ARM64

Copy the Android arm64-v8a libTeeBISQL.so beside TeeBISQLDemo.dproj.
Open the project in RAD Studio 13.2, select Android 64-bit and Debug,
then run on a connected device. The native SQL library is built in Release.
From a RAD command prompt use `msbuild TeeBISQLDemo.dproj /t:Build;Deploy /p:Config=Debug /p:Platform=Android64`.

The app loads the shared library, passes the Java VM and a global application
context to teebi_android_init once, then creates a session and imports a
three-row CSV in app-private storage. The first query should return UK 30
and US 1. Edit the SQL and tap Run SQL to try another query on Sales.
Use trusted SQL only. The library and JNI context stay loaded for the life
of the process. Do not initialize concurrently.

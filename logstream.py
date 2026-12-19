import re
import sys
import pathlib

JAVA = r'''package org.telegram.messenger;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.InetSocketAddress;
import java.net.Socket;

// Отладка: пересылает логи этого приложения на 127.0.0.1:9999 (слушатель в Termux).
public class LogStream {
    private static boolean started;

    public static synchronized void start() {
        if (started) {
            return;
        }
        started = true;
        Thread t = new Thread(() -> {
            while (true) {
                Socket socket = null;
                Process proc = null;
                try {
                    socket = new Socket();
                    socket.connect(new InetSocketAddress("127.0.0.1", 9999), 2000);
                    OutputStream out = socket.getOutputStream();
                    proc = Runtime.getRuntime().exec(new String[]{"logcat", "-v", "time", "--pid=" + android.os.Process.myPid()});
                    BufferedReader r = new BufferedReader(new InputStreamReader(proc.getInputStream()));
                    String line;
                    while ((line = r.readLine()) != null) {
                        out.write((line + "\n").getBytes("UTF-8"));
                        out.flush();
                    }
                } catch (Throwable ignore) {
                } finally {
                    try {
                        if (proc != null) {
                            proc.destroy();
                        }
                    } catch (Throwable ignore) {
                    }
                    try {
                        if (socket != null) {
                            socket.close();
                        }
                    } catch (Throwable ignore) {
                    }
                }
                try {
                    Thread.sleep(3000);
                } catch (InterruptedException e) {
                    return;
                }
            }
        }, "LogStream");
        t.setDaemon(true);
        t.start();
    }
}
'''

root = pathlib.Path("TMessagesProj/src/main/java/org/telegram/messenger")
(root / "LogStream.java").write_text(JAVA, encoding="utf-8")

al = root / "ApplicationLoader.java"
s = al.read_text(encoding="utf-8")
if "LogStream.start()" not in s:
    s, n = re.subn(r"(public\s+void\s+onCreate\s*\(\s*\)\s*\{)",
                   r"\1\n        try { LogStream.start(); } catch (Throwable ignore) {}", s, count=1)
    if n == 0:
        sys.exit("ОШИБКА: onCreate не найден в ApplicationLoader.java")
    al.write_text(s, encoding="utf-8")

bv = root / "BuildVars.java"
b = bv.read_text(encoding="utf-8")
b = b.replace("LOGS_ENABLED = BuildConfig.DEBUG_VERSION;", "LOGS_ENABLED = true;")
b = b.replace('LOGS_ENABLED = DEBUG_VERSION || sharedPreferences.getBoolean("logsEnabled", DEBUG_VERSION);', "LOGS_ENABLED = true;")
bv.write_text(b, encoding="utf-8")
print("logstream: ok")

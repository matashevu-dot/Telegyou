import re
import sys
import pathlib

JAVA = r'''package org.telegram.messenger;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.InetSocketAddress;
import java.net.Socket;
import java.util.ArrayList;

// Отладка: каждую секунду снимает лог приложения (logcat -d) и шлёт новые строки на 127.0.0.1:9999.
public class LogStream {
    private static boolean started;

    public static synchronized void start() {
        if (started) {
            return;
        }
        started = true;
        Thread t = new Thread(() -> {
            String lastLine = null;
            while (true) {
                Socket socket = null;
                try {
                    socket = new Socket();
                    socket.connect(new InetSocketAddress("127.0.0.1", 9999), 2000);
                    OutputStream out = socket.getOutputStream();
                    while (true) {
                        ArrayList<String> lines = dump();
                        int from = 0;
                        if (lastLine != null) {
                            int idx = lines.lastIndexOf(lastLine);
                            if (idx >= 0) {
                                from = idx + 1;
                            }
                        }
                        if (from < lines.size()) {
                            StringBuilder sb = new StringBuilder();
                            for (int i = from; i < lines.size(); i++) {
                                sb.append(lines.get(i)).append('\n');
                            }
                            out.write(sb.toString().getBytes("UTF-8"));
                            out.flush();
                            lastLine = lines.get(lines.size() - 1);
                        }
                        Thread.sleep(1000);
                    }
                } catch (InterruptedException e) {
                    return;
                } catch (Throwable ignore) {
                } finally {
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

    private static ArrayList<String> dump() throws Exception {
        ArrayList<String> lines = new ArrayList<>();
        ProcessBuilder pb = new ProcessBuilder("logcat", "-d", "-v", "time", "--pid=" + android.os.Process.myPid());
        pb.redirectErrorStream(true);
        Process p = pb.start();
        try (BufferedReader r = new BufferedReader(new InputStreamReader(p.getInputStream(), "UTF-8"))) {
            String line;
            while ((line = r.readLine()) != null) {
                lines.add(line);
            }
        } finally {
            p.destroy();
        }
        return lines;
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

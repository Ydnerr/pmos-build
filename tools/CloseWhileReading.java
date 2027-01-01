import com.wolfssl.WolfSSLSession;
import com.wolfssl.provider.jsse.WolfSSLProvider;
import java.io.*;
import java.lang.reflect.Field;
import java.net.*;
import java.security.*;
import java.security.cert.X509Certificate;
import java.util.Random;
import javax.net.ssl.*;

/** Closes a TLS connection while another thread reads from it, as OkHttp does */
public class CloseWhileReading {
    /** what the server does after the first block: "talks" without end, "listens", or is "deaf" */
    static int port(final String server) throws Exception {
        final boolean talks = server.equals("talks");
        KeyStore ks = KeyStore.getInstance("JKS");
        ks.load(new FileInputStream("k.jks"), "secret".toCharArray());
        KeyManagerFactory kmf = KeyManagerFactory.getInstance("SunX509");
        kmf.init(ks, "secret".toCharArray());
        SSLContext c = SSLContext.getInstance("TLS", "SunJSSE");
        c.init(kmf.getKeyManagers(), null, null);
        final ServerSocket ss = c.getServerSocketFactory().createServerSocket(0);
        daemon(new Runnable() { public void run() {
            try {
                while (true) {
                    final Socket s = ss.accept();
                    daemon(new Runnable() { public void run() {
                        try {
                            byte[] b = new byte[16384];
                            s.getOutputStream().write(b);
                            while (talks) s.getOutputStream().write(b);
                            while (server.equals("listens") && s.getInputStream().read() >= 0) { }
                        } catch (IOException e) { }
                        try { if (talks) s.close(); else Thread.sleep(100000); } catch (Exception e) { }
                    } });
                }
            } catch (IOException e) { throw new RuntimeException(e); }
        } });
        return ss.getLocalPort();
    }

    static Thread daemon(Runnable r) { Thread t = new Thread(r); t.setDaemon(true); t.start(); return t; }

    static Object field(Object o, String name) throws Exception { Field f = o.getClass().getDeclaredField(name); f.setAccessible(true); return f.get(o); }

    /** kind: "over" a socket, by "itself", "keep" the socket under it open, "interrupted" closer, "writer" instead of a reader */
    static void run(SSLContext c, int port, int times, String kind) throws Exception {
        Random rnd = new Random(1);
        long worst = 0;
        int stuck = 0, notFreed = 0;
        final int[] noError = { 0 };
        for (int i = 0; i < times; i++) {
            Socket raw = kind.equals("itself") ? null : new Socket("127.0.0.1", port);
            SSLSocket s = (SSLSocket) (raw == null ? c.getSocketFactory().createSocket("127.0.0.1", port)
                                                   : c.getSocketFactory().createSocket(raw, "localhost", port, !kind.equals("keep")));
            final InputStream in = s.getInputStream();
            final byte[] buf = new byte[16384];
            for (int n = 0; n < buf.length; n += in.read(buf)) { }
            Object session = field(s, "ssl");
            final OutputStream out = s.getOutputStream();
            final boolean writes = kind.equals("writer");
            final long[] last = { System.nanoTime() };
            final boolean[] closed = { false };
            Thread r = daemon(new Runnable() { public void run() {
                try {
                    if (writes) while (true) { out.write(buf); if (closed[0]) { noError[0]++; return; } last[0] = System.nanoTime(); }
                    while (in.read(buf) > 0) { }
                    noError[0]++;
                } catch (IOException e) { }
            } });
            // a writer is stuck when nothing went out for a while
            if (writes) while (System.nanoTime() - last[0] < 100000000L) Thread.sleep(10);
            else Thread.sleep(rnd.nextInt(6));
            if (kind.equals("interrupted")) Thread.currentThread().interrupt();
            // the goodbye cannot go out either, and close() waits for that as long as the socket says (not part of the correction)
            if (writes) s.setSoTimeout(200);
            long t = System.nanoTime();
            closed[0] = true;
            s.close();
            worst = Math.max(worst, System.nanoTime() - t);
            if (kind.equals("interrupted") && !Thread.interrupted()) throw new Exception("the interruption is lost");
            if (kind.equals("keep")) raw.shutdownInput();
            r.join(3000);
            if (r.isAlive()) stuck++;
            if ((Boolean) field(session, "active")) notFreed++;
        }
        System.out.println(times + " closed, " + kind + ": slowest " + worst / 1000000 + " ms, readers left inside " + stuck + ", without an error " + noError[0] + ", sessions not freed " + notFreed);
        if (stuck + notFreed + noError[0] > 0) bad = true;
    }
    static boolean bad;

    public static void main(String[] a) throws Exception {
        int talks = port("talks"), silent = port("listens"), deaf = port("deaf");
        Security.addProvider(new WolfSSLProvider());
        SSLContext c = SSLContext.getInstance("TLS", "wolfJSSE");
        c.init(null, new TrustManager[] { new X509TrustManager() {
            public void checkClientTrusted(X509Certificate[] x, String t) { }
            public void checkServerTrusted(X509Certificate[] x, String t) { }
            public X509Certificate[] getAcceptedIssuers() { return new X509Certificate[0]; }
        } }, null);
        run(c, talks, 400, "over");
        run(c, talks, 400, "itself");
        run(c, talks, 200, "interrupted");
        run(c, silent, 200, "over");
        run(c, silent, 200, "itself");
        run(c, silent, 200, "interrupted");
        run(c, silent, 3, "keep");
        run(c, deaf, 40, "writer");
        System.out.println(bad ? "GAGAL" : "LOLOS");
        System.exit(bad ? 1 : 0);
    }
}

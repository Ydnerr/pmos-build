import com.wolfssl.provider.jsse.WolfSSLProvider;
import java.io.*;
import java.net.*;
import java.security.*;
import java.security.cert.X509Certificate;
import java.util.Random;
import javax.net.ssl.*;

/** Closes a TLS connection while another thread reads from it, as OkHttp does */
public class CloseWhileReading {
    static int port(final boolean talks) throws Exception {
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
                            s.getInputStream().read();
                            s.close();
                        } catch (IOException e) { }
                    } });
                }
            } catch (IOException e) { throw new RuntimeException(e); }
        } });
        return ss.getLocalPort();
    }

    static Thread daemon(Runnable r) { Thread t = new Thread(r); t.setDaemon(true); t.start(); return t; }

    static void run(SSLContext c, int port, int times, boolean layered) throws Exception {
        Random rnd = new Random(1);
        long worst = 0;
        int stuck = 0;
        for (int i = 0; i < times; i++) {
            SSLSocket s = (SSLSocket) (layered ? c.getSocketFactory().createSocket(new Socket("127.0.0.1", port), "localhost", port, true)
                                               : c.getSocketFactory().createSocket("127.0.0.1", port));
            final InputStream in = s.getInputStream();
            final byte[] buf = new byte[16384];
            for (int n = 0; n < buf.length; n += in.read(buf)) { }
            Thread r = daemon(new Runnable() { public void run() { try { while (in.read(buf) > 0) { } } catch (IOException e) { } } });
            Thread.sleep(rnd.nextInt(6));
            long t = System.nanoTime();
            s.close();
            worst = Math.max(worst, System.nanoTime() - t);
            r.join(3000);
            if (r.isAlive()) stuck++;
        }
        System.out.println(times + " closed, " + (layered ? "over a socket" : "by itself") + ", slowest " + worst / 1000000 + " ms, readers left inside: " + stuck);
        if (stuck > 0) System.exit(1);
    }

    public static void main(String[] a) throws Exception {
        int talks = port(true), silent = port(false);
        Security.addProvider(new WolfSSLProvider());
        SSLContext c = SSLContext.getInstance("TLS", "wolfJSSE");
        c.init(null, new TrustManager[] { new X509TrustManager() {
            public void checkClientTrusted(X509Certificate[] x, String t) { }
            public void checkServerTrusted(X509Certificate[] x, String t) { }
            public X509Certificate[] getAcceptedIssuers() { return new X509Certificate[0]; }
        } }, null);
        run(c, talks, 400, true);
        run(c, talks, 400, false);
        run(c, silent, 100, true);
        run(c, silent, 100, false);
        System.out.println("LOLOS");
    }
}

/* servo-suara.c: what a page does with a video, done with GstPlay on a sound card that can pause. Does it end?
 * servo-suara FILM ROUNDS [tambal]   "tambal" = pause by stopping, as on a card that cannot pause */
#include <dirent.h>
#include <gst/audio/gstaudiosink.h>
#include <gst/play/play.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>

static void tunggu(int ms) { g_usleep(ms * 1000); }

static void satu(const char *film, int cara, gboolean tambal) {
	gst_init(NULL, NULL);
	if (tambal) {
		GstPluginFeature *f = gst_plugin_feature_load(GST_PLUGIN_FEATURE(gst_element_factory_find("alsasink")));
		GstAudioSinkClass *k = g_type_class_ref(gst_element_factory_get_element_type(GST_ELEMENT_FACTORY(f)));
		k->pause = k->stop; k->resume = NULL;
	}
	GstPlay *p = gst_play_new(NULL);
	gst_play_set_uri(p, film);
	gst_play_pause(p); tunggu(300);
	gst_play_play(p); tunggu(600 + rand() % 500);
	if (cara == 1) { gst_play_pause(p); tunggu(rand() % 60); }                    /* pause, load */
	if (cara == 2) { gst_play_pause(p); tunggu(500 + rand() % 200); }              /* pause, wait, load */
	if (cara == 3) { for (int i = 0; i < 3; i++) { gst_play_pause(p); tunggu(rand() % 80); gst_play_play(p); tunggu(rand() % 80); } gst_play_pause(p); tunggu(rand() % 40); }
	if (cara == 4) { gst_play_pause(p); gst_play_seek(p, 0); tunggu(rand() % 100); }
	if (cara == 5) { gst_play_pause(p); tunggu(400); gst_play_play(p); tunggu(700); FILE *s = popen("cat /proc/asound/card0/pcm0p/sub0/status | head -n 1", "r"); char b[99] = ""; fgets(b, 99, s); pclose(s); if (!strstr(b, "RUNNING")) { printf("   tidak lanjut bunyi: %s", b); fflush(stdout); } }
	gst_play_stop(p);
	g_object_run_dispose(G_OBJECT(p));
	_exit(0);
}

static void keadaan(int pid) {
	char k[400];
	snprintf(k, sizeof k, "head -n 8 /proc/asound/card0/pcm0p/sub0/status | tr -s ' \\n' ' '; echo; for t in /proc/%d/task/*; do echo \"$(cat $t/comm):$(cat $t/wchan)\"; done | sort | uniq -c | tr -s ' \\n' ' '; echo", pid);
	fflush(stdout); if (system(k)) {}
	snprintf(k, sizeof k, "gdb -p %d -batch -ex 'set pagination off' -ex 'thread apply all bt 14' 2>/dev/null | grep -A12 'GstPlay\\|audiosink' | cut -c1-150", pid);
	if (system(k)) {}
}

int main(int n, char **a) {
	int putaran = atoi(a[2]), macet[6] = {0}, jumlah[6] = {0}, contoh = 0;
	double lama[6] = {0};
	for (int i = 0; i < putaran; i++) {
		int cara = i % 6, pid = fork(), s;
		srand(i);
		if (!pid) satu(a[1], cara, n > 3);
		gint64 t0 = g_get_monotonic_time(); jumlah[cara]++;
		while (waitpid(pid, &s, WNOHANG) == 0 && g_get_monotonic_time() - t0 < 12 * G_USEC_PER_SEC) tunggu(10);
		double t = (g_get_monotonic_time() - t0) / 1e6;
		if (t >= 12) { macet[cara]++; if (contoh++ < 3) { printf("== MACET putaran %d cara %d\n", i, cara); keadaan(pid); } kill(pid, SIGKILL); waitpid(pid, &s, 0); }
		else lama[cara] += t;
	}
	for (int c = 0; c < 6; c++) printf("%s cara %d: macet %d dari %d, rata-rata %.1f dtk\n", n > 3 ? "TAMBAL" : "ASLI  ", c, macet[c], jumlah[c], jumlah[c] > macet[c] ? lama[c] / (jumlah[c] - macet[c]) : 0);
	return 0;
}

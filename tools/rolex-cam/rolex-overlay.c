// SPDX-License-Identifier: GPL-2.0
/* A device tree overlay from a file, as long as this is loaded: tries hardware without touching the boot files */
#include <linux/kernel_read_file.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/sizes.h>
#include <linux/vmalloc.h>

static char *file;
module_param(file, charp, 0);
static int id;

static int __init rolex_overlay_init(void)
{
	void *buf = NULL;
	ssize_t n = kernel_read_file_from_path(file, 0, &buf, SZ_64K, NULL, READING_UNKNOWN);
	int ret;

	if (n < 0)
		return n;
	ret = of_overlay_fdt_apply(buf, n, &id, NULL);
	vfree(buf);
	if (ret && id)
		of_overlay_remove(&id);
	return ret;
}
module_init(rolex_overlay_init);

static void __exit rolex_overlay_exit(void)
{
	of_overlay_remove(&id);
}
module_exit(rolex_overlay_exit);

MODULE_DESCRIPTION("Device tree overlay from a file");
MODULE_LICENSE("GPL");

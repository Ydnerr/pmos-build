// SPDX-License-Identifier: GPL-2.0
/* Which sensor is behind the rear lens of the Redmi 4A? Its power comes on as in Xiaomi's device tree
 * (msm8917-camera-sensor-qrd-s88503.dtsi), then everyone on its I2C bus is asked for an ID: 30c2 at 0x0000 is an S5K3L2,
 * d850 at 0x300a an OV13850. All is put back after that, and loading it always "fails": there is nothing left to do */
#define pr_fmt(fmt) KBUILD_MODNAME ": " fmt

#include <dt-bindings/clock/qcom,gcc-msm8917.h>
#include <linux/clk.h>
#include <linux/delay.h>
#include <linux/i2c.h>
#include <linux/io.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/regulator/consumer.h>

#define PIN(n)	(tlmm + ((n) - 26) * 0x1000)	/* its setup, and 4 bytes further what it puts out */

/* The front camera has the same three supplies, so they are asked for in its name. By their own names ("l22") the kernel
 * answers with the copies of its SPMI driver, which nobody may switch */
static struct regulator_bulk_data rails[] = { { "avdd" }, { "dovdd" }, { "dvdd" } };

/* Two bytes of a register. Without one: only whether somebody answers */
static int ask(struct i2c_adapter *bus, u8 at, int reg)
{
	u8 r[] = { reg >> 8, reg }, v[2];
	struct i2c_msg m[] = { { .addr = at, .len = 2, .buf = r }, { .addr = at, .flags = I2C_M_RD, .len = 2, .buf = v } };
	int skip = reg < 0;

	return i2c_transfer(bus, m + skip, 2 - skip) == 2 - skip ? v[0] << 8 | v[1] : -1;
}

static int __init rolex_cam(void)
{
	struct of_phandle_args gcc = {
		.np = of_find_compatible_node(NULL, NULL, "qcom,gcc-msm8917"), .args_count = 1, .args = { GCC_CAMSS_MCLK0_CLK }
	};
	struct i2c_client *front = of_find_i2c_device_by_node(of_find_compatible_node(NULL, NULL, "ovti,ov5675"));
	struct i2c_adapter *bus = front ? front->adapter : NULL;
	struct clk *mclk = of_clk_get_from_provider(&gcc);
	void __iomem *tlmm = ioremap(0x1000000 + 26 * 0x1000, 11 * 0x1000);
	u32 was[] = { readl(PIN(26)), readl(PIN(35)), readl(PIN(36)) };
	int i, at;

	if (!bus || IS_ERR(mclk) || regulator_bulk_get(&front->dev, ARRAY_SIZE(rails), rails)) {
		pr_info("bus %d, clock %d: cannot ask\n", !!bus, PTR_ERR_OR_ZERO(mclk));
		return -ENODEV;
	}
	i = regulator_bulk_enable(ARRAY_SIZE(rails), rails);
	if (i) {
		pr_info("no power: %d\n", i);
		goto out;
	}
	for (i = 0; i < ARRAY_SIZE(rails); i++)
		pr_info("%s: %d uV\n", rails[i].supply, regulator_get_voltage(rails[i].consumer));
	msleep(10);
	writel(1 << 2, PIN(26));	/* the clock of the camera */
	clk_set_rate(mclk, 24000000);
	i = clk_prepare_enable(mclk);
	pr_info("clock: %d, %lu Hz\n", i, clk_get_rate(mclk));
	msleep(1);
	for (i = 35; i <= 36; i++) {	/* reset, then standby: both high */
		writel(1 << 1, PIN(i) + 4);
		writel(1 << 9, PIN(i));
		msleep(10);
	}

	for (at = 0x08; at < 0x78; at++)
		if (ask(bus, at, -1) >= 0)
			/* below 0x10 sits the motor of the focus: a question would move it */
			pr_info("0x%02x answers, 0x0000 = %04x, 0x300a = %04x\n", at,
				at < 0x10 ? 0 : ask(bus, at, 0), at < 0x10 ? 0 : ask(bus, at, 0x300a));
	pr_info("done\n");

	writel(0, PIN(36) + 4);
	writel(0, PIN(35) + 4);
	clk_disable_unprepare(mclk);
	writel(was[0], PIN(26));
	writel(was[1], PIN(35));
	writel(was[2], PIN(36));
	regulator_bulk_disable(ARRAY_SIZE(rails), rails);
out:
	regulator_bulk_free(ARRAY_SIZE(rails), rails);
	clk_put(mclk);
	put_device(&front->dev);
	iounmap(tlmm);
	return -ENODEV;
}
module_init(rolex_cam);

MODULE_DESCRIPTION("Asks the rear camera of the Redmi 4A who it is");
MODULE_LICENSE("GPL");

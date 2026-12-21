SHELL := /bin/bash
GHDL  := ghdl
STD   := --std=08
WDIR  := build/ghdl

# The peripherals use the blocks of Common-Components, included as a submodule in src/common. The Quartus
# shells of src/*/cyclone-v/ need Intel's megafunctions, which the toolchain image does not carry.
# The files of an altera/ folder wrap the megafunctions of Intel, which the toolchain image does not carry, and
# stand in the board build for the model of the sibling sim/ folder. The asic/ folders redeclare entities of the
# soc/ ones for the ASIC target, so they are analyzed apart.
VHDL      := $(shell find src tests/vhdl -name '*.vhd' -not -path 'src/common/*' -not -path '*/cyclone-v/*' -not -path '*/max10/*' -not -path '*/altera/*' -not -path '*/asic/*' -not -path 'tests/vhdl/vendor/*' | sort) $(sort $(wildcard src/common/src/*.vhd))

.PHONY: check check-shells test driver-test new-driver-test usb-driver-test paths formal clean

# GHDL syntax check of every source, in dependency order (riscv-tools vhdl-sort).
check:
	@mkdir -p $(WDIR)
	@$(GHDL) -a $(STD) --work=work --workdir=$(WDIR) $$(riscv-tools vhdl-sort $(VHDL))
	@mkdir -p $(WDIR)/asic
	@$(GHDL) -a $(STD) --work=work --workdir=$(WDIR)/asic src/GPIO/asic/sim/io_pad_bidir.vhd src/GPIO/asic/gpio_pads.vhd
	@$(MAKE) --no-print-directory check-shells
	@echo "VHDL syntax check passed"

# Shells and wrappers of the board vendor (Intel megafunctions), analyzed against the stub package of tests/vhdl/vendor.
check-shells:
	tests/quartus/check_vendor_shells.sh

# Per-entity cocotb tests; `make test TEST=GPIO` for one entry of tests/python/tests.json.
test: driver-test new-driver-test usb-driver-test
	uv run python tests/python/runner.py $(TEST)

# Every path the configuration lists exists.
paths:
	riscv-tools --root . check-paths --manifest paths.yaml
	riscv-tools --root . check-tree --kind peripherals

# Formal proofs (SymbiYosys and one engine of the CI image: FORMAL_ENGINE is yices, bitwuzla or
# abc-bmc3): the proofs of the timer (with its prescaler, overflow detector and comparator), the GPIO cell and
# the UART, with their mutants. The result of the run is build/formal/result-<engine>.tsv.
FORMAL_ENGINE ?= bitwuzla
formal:
	FORMAL_ENGINE=$(FORMAL_ENGINE) uv run --script formal/run.py

clean:
	rm -rf build
	find . -type f \( -name '*.vcd' -o -name '*.ghw' \) -print -delete

# RAM-backed MMIO tests; RTL tests separately validate device side effects. The USB driver has its own
# target below, against the C model of the bridge and the chip, so it stays out of this set.
USB_DRIVER_DIR := src/USB/soc/driver/c
DRIVER_DIRS := $(filter-out $(USB_DRIVER_DIR)/,$(sort $(dir $(wildcard src/*/driver/c/*.c src/*/*/driver/c/*.c))))
DRIVER_SOURCES := $(foreach directory,$(DRIVER_DIRS),$(wildcard $(directory)*.c))
DRIVER_INCLUDES := $(addprefix -I,$(DRIVER_DIRS))
DRIVER_CFLAGS := -std=gnu23 -Wall -Wextra -Werror -Wconversion -Wshadow

driver-test:
	@mkdir -p build/drivers
	bash tests/c/check-shared-mmio.sh
	$(CC) $(DRIVER_CFLAGS) $(DRIVER_INCLUDES) $(DRIVER_SOURCES) tests/c/gpio_driver.c -o build/drivers/gpio_driver
	@build/drivers/gpio_driver
	$(CC) $(DRIVER_CFLAGS) $(DRIVER_INCLUDES) $(DRIVER_SOURCES) tests/c/peripheral_drivers.c -o build/drivers/peripheral_drivers
	@build/drivers/peripheral_drivers

# USB driver on the host against the C model of the bridge and the chip (tests/c/usb_hpi.c).
usb-driver-test:
	@mkdir -p build/drivers
	bash tests/c/check-shared-mmio.sh
	$(CC) $(DRIVER_CFLAGS) -DRV32_USB_MMIO_HOOK -I$(USB_DRIVER_DIR) $(USB_DRIVER_DIR)/rv32_usb.c $(USB_DRIVER_DIR)/rv32_usb_unverified.c tests/c/usb_hpi.c -o build/drivers/usb_hpi
	@build/drivers/usb_hpi

# Bus-side models cover consuming reads, W1C, buffer boundaries and byte order.
new-driver-test:
	@mkdir -p build/drivers
	bash tests/c/check-shared-mmio.sh
	$(CC) $(DRIVER_CFLAGS) -DRV32_MMIO_TEST -Itests/c/new_config $(DRIVER_INCLUDES) $(DRIVER_SOURCES) tests/c/new_peripheral_drivers.c -o build/drivers/new_peripheral_drivers
	@build/drivers/new_peripheral_drivers

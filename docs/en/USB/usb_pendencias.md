# Pending items of the USB bridge driver

🌐 [Português](../../pt-br/USB/usb_pendencias.md) · [English](../../en/USB/usb_pendencias.md)

## 1. What the datasheet must confirm

Items of the [USB bridge C driver](usb_driver.md) that depend on the CY7C67200 datasheet and programming guide.

1. Mailbox bit in the HPI status and the polarity of each flag.
2. Whether a dummy read exists after setting ADDRESS, and the pointer value after the last access.
3. BIOS command, accept and reject codes, the parameter area and where results land.
4. Whether the code jump replies with accept before executing.
5. Widths of the reset pulse and the boot time, and the HPI boot mode.
6. Chip revision register (candidate for the first board test).
7. The host and device firmware, and their structures, for pendrive or keyboard enumeration (item T27).

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](../../../LICENSE).

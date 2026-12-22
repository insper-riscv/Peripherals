# Changelog

🌐 [Português](CHANGELOG.md) · [English](CHANGELOG.en.md)

This document lists the changes of each `Peripherals` version, newest first. The current version is in `pyproject.toml` and in `CITATION.cff`, and each published version gets a `vX.Y.Z` tag on the commit that closes it.

## 1. 0.21.0 (2026-12-21)

| Area | Change |
| :--- | :--- |
| Drivers | UART driver keeps the line configuration and clears the four errors; shared `build.rs` and `rv32_mmio.h` |
| RTL | GPIO and timer status as W1C without event loss |
| Organization rules | `gen_` labels, long lines, `ClearEvents` with a mask and generic asserts |
| Verification | `cargo --locked`, `cargo deny`, vendor shell analysis and random tests with a recorded seed |
| Governance | `SECURITY.md`, `CODEOWNERS` and `CHANGELOG.md` |

## 2. 0.20.0 (2026-12-19)

| Area | Change |
| :--- | :--- |
| Debug | Debug Module, DTM and JTAG |
| Trace | RAM destination, funnel, PIB and ATB bridge |
| Common-Components | `src/common` at version 0.10 |

## 3. 0.19.0 (2026-12-15)

| Area | Change |
| :--- | :--- |
| Naming | Generics, backend pins and the `timer` folder standardized |

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](LICENSE).

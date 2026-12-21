# Security Policy

🌐 [Português](SECURITY.md) · [English](SECURITY.en.md)

This document defines how to report a vulnerability in `Peripherals` and what to expect from the handling.

## 1. Supported Versions

| Version | Supported |
| :--- | :--- |
| Latest published version (`main`) | Yes |
| Earlier versions | No |

## 2. How to Report

1. Open a [private vulnerability report](https://github.com/insper-riscv/Peripherals/security/advisories/new) in the Security tab of the repository.
2. Describe the affected peripheral or driver, the commit, the steps to reproduce and the impact.
3. Do not open a public issue or pull request with the flaw before the fix.

## 3. Handling

| Step | Target time |
| :--- | :--- |
| Acknowledgement of receipt | 5 business days |
| Assessment and first response | 15 business days |
| Fix or mitigation plan | Agreed with the reporter |

The scope covers the VHDL RTL, the C and Rust drivers and the verification flows of the repository. Flaws in `src/common` are handled in the `Common-Components` repository.

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](LICENSE).

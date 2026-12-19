# Debug: Debug Module and JTAG

The debug block connects a debugger on the computer to the hart of the Core. The path is GDB, OpenOCD, JTAG, *Debug Transport Module* (DTM), *Debug Module* and the debug interface of the core, following the *RISC-V Debug Specification* 1.0.

```text
GDB  -->  OpenOCD  -->  JTAG  -->  DTM  -->  Debug Module  -->  core and memory
```

## 1. Tops

| Entity | `DBG_JTAG` | What it is |
| :--- | :--- | :--- |
| `jtag_debug` | `PINS` | Own TAP on the `TCK`, `TMS`, `TDI`, `TDO` and optional `TRST` pins |
| `virtual_jtag_debug` | `VIRTUAL` | The same DTM over the Intel Virtual JTAG, Intel FPGAs only |

Both have the `o_ndmreset` port, which the SoC takes to the reset of everything but this block. `i_rst` is the power-on reset.

## 2. DTM

| Instruction (5 bits) | Code | Register |
| :--- | :--- | :--- |
| `IDCODE` | `0x01` | 32 bits, from the `idcode` generic |
| `dtmcs` | `0x10` | `version` 1, `abits` 7, `idle` 1, `dmireset` and `dtmhardreset` |
| `dmi` | `0x11` | 7 bit address, 32 bit data and 2 bit operation |
| `BYPASS` | `0x1F` and others | 1 bit |

The request crosses from the test clock to the system clock with a handshake of one access at a time. Capturing or asking for an access while another is running answers "busy" until `dmireset`. The test clock may have any relation to the system clock.

## 3. Debug Module

There is one hart. The *Debug Module* has no ROM and no region in the memory map: with the hart halted, it hands it one instruction at a time, and the data goes through CSR `0x7B4`, which mirrors `data0`.

| Feature | Value |
| :--- | :--- |
| `dmstatus.version` | 3 (specification 1.0), `impebreak` 1 and `hasresethaltreq` 1 |
| `hartinfo` | `nscratch` 2, `dataaccess` 0, `dataaddr` `0x7B4` |
| Data | `data0` |
| Program buffer | 8 words, run up to an `ebreak` or the last one |
| Abstract command | 32 bit access to an integer register (`0x1000` to `0x101F`), with `postexec` |
| `abstractauto` | Available for `data0` and the program buffer |
| `haltsum0` | Bit 0 |
| System bus access | Absent (`sbcs` reads zero) |

The debugger accesses CSRs and memory through the program buffer, run by the hart. An address the core cannot write stays out of reach of the debugger, such as the boot memory and the instruction memory.

| `cmderr` | Cause |
| :--- | :--- |
| 1 | Access to a command register while a command is running |
| 2 | Unsupported command |
| 3 | An instruction of the command ended in an exception |
| 4 | Hart not halted |

## 4. Interface with the core

| Port | Direction | Meaning |
| :--- | :--- | :--- |
| `o_haltreq`, `o_resumereq`, `o_resethaltreq`, `o_ackhavereset` | output | Halt, resume and reset control |
| `i_halted`, `i_running`, `i_resumeack`, `i_havereset` | input | Hart state |
| `o_instr_valid`, `o_instr`, `i_instr_ready`, `i_instr_done`, `i_instr_err` | output and input | One instruction at a time |
| `o_data`, `i_data`, `i_data_we` | output and input | `data0` |

The ports connect one to one to the `dbg` ports of the `core` top of the Core repository, with `ISA_SDEXT` on.

## 5. Use with OpenOCD

```tcl
adapter driver remote_bitbang
remote_bitbang host 127.0.0.1
remote_bitbang port 9824
transport select jtag
jtag newtap riscv cpu -irlen 5 -expected-id 0x10000001
target create riscv.cpu riscv -chain-position riscv.cpu
init
halt
```

## 6. Tests

`tests/python/unittests/debug/jtag_debug.py` drives the JTAG pins against a Python hart model and checks the DTM, the hart control, the abstract commands, the program buffer and the errors.

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](../../../LICENSE).

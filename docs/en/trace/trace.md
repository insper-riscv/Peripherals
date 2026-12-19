# Trace components

🌐 [Português](../../pt-br/trace/trace.md) · [English](trace.md)

## 1. Role in the SoC

Trace records the path the program executed. The encoder, in the Core, produces E-Trace packets or N-Trace messages; the blocks of this folder merge, store and deliver that stream. The registers follow the *RISC-V Trace Control Interface* 1.0, and software and the Debug Module read and write them as any peripheral.

| Entity | Role | `trImpl` |
| :--- | :--- | :--- |
| `trace_ram_sink` | Stores the stream in a dedicated circular RAM | type 9 |
| `trace_funnel` | Merges the stream of several sources | type 8 |
| `trace_pib` | Takes the stream to the pins | type A |
| `trace_atb_bridge` | Takes the stream to the Arm trace bus | type E |

Three internal blocks are shared: `trace_gate` turns the stream on and off only between two packets, `trace_sync_insert` inserts the E-Trace synchronization sequences, and `trace_pib_fifo` with `trace_pib_serializer` form the pin path.

## 2. Stream between the blocks

The stream is the `trace_stream_t` of Common-Components: up to 4 bytes per transfer, the first one in the low bits, with `last` on the final transfer of each packet and a `ready` in the opposite direction. A disabled component consumes and drops whole packets, without holding the producer.

## 3. Registers

Each component takes a 4 KiB block of 32-bit registers. The ports are `i_address` (word index, 10 bits), `i_data_in`, `i_write` and `o_data_out`; the RAM sink also has `i_read`, because reading `trRamData` advances the pointer. With the activation bit at 0 only that bit can be written.

### 3.1. RAM sink

| Offset | Register | Behaviour |
| :--- | :--- | :--- |
| `0x000` | `trRamControl` | active (0), enabled (1), empty (3), stop on wrap (8), synchronization interval (14:12) |
| `0x004` | `trRamImpl` | version 1.0, dedicated SRAM only |
| `0x010` | `trRamStartLow` | always zero |
| `0x018` | `trRamLimitLow` | RAM size minus 4 |
| `0x020` | `trRamWPLow` | next word to write; bit 0 says the pointer wrapped |
| `0x028` | `trRamRPLow` | word visible in `trRamData` |
| `0x040` | `trRamData` | reads the word and advances the read pointer |

The size comes from `buffer_bytes`, by default `DBG_TRACE_RAM_KB`. When the sink is disabled, the incomplete word is filled with the idle byte of the protocol. In E-Trace the synchronization interval is $2^{8+n}$ bytes, with $n$ from 1 to 7, and zero is not accepted: the decoder needs the sequences after the pointer wraps.

### 3.2. Funnel

`trFunnelControl` (`0x000`) and `trFunnelDisInput` (`0x008`). Arbitration is round robin and changes source only at the end of a packet, so packets of different sources do not mix. The source is identified by the `srcID` of each packet, written by the encoder.

### 3.3. PIB

| Field of `trPibControl` | Bits | Meaning |
| :--- | :--- | :--- |
| `trPibMode` | 7:4 | 4 SWT Manchester, 5 SWT UART, 8 to 12 clock and 1, 2, 4, 8 or 16 pins |
| `trPibClkCenter` | 8 | `TRC_CLK` edge in the middle of the bit, at half the rate |
| `trPibCalibrate` | 9 | repeats the calibration pattern without consuming the stream |
| `trPibAsyncFreq` | 14:12 | interval of the synchronization sequences |
| `trPibDivider` | 31:16 | time base equal to the clock divided by this value plus one |

The `pib_width` generic (default `DBG_TRACE_PIB_WIDTH`) is the number of data pins of the platform. Modes that do not fit in it are refused. With `pib_width` zero only the serial pin exists.

A packet starts to leave only after it is whole in the 16-transfer queue, so the pins never pause in the middle of it. In the E-Trace parallel modes, a `null.alignment` precedes the packet that follows idle. With 16 pins, a packet of odd length is filled with an idle byte.

### 3.4. ATB bridge

`trAtbBridgeControl` holds the identifier in 14:8, which refuses the reserved values. `trAtbBridgeImpl` holds the synchronization interval in 14:12. `ATCLK` is the module clock.

## 4. Limits

There is no timestamp unit in the funnel, no system memory sink (`SMEM`) and no separate clock domain for the pins or for the ATB: all use the module clock.

## 5. Verification

The tests are cocotb tests in `tests/python/unittests/trace`.

| `tests.json` entry | What it covers |
| :--- | :--- |
| `TraceGate`, `TraceSyncInsert`, `TracePibFifo` | Packet boundary, sequence interval and whole packet in the queue |
| `TraceRamSink`, `TraceRamSinkNtrace` | Registers, contents, wrap, stop on wrap and filling |
| `TraceFunnel` | Two sources kept apart by their identifier, disabled input |
| `TraceAtbBridge` | Identifier, backpressure, synchronization and `AFREADY` |
| `TracePib`, `TracePibWide`, `TracePibNtrace` | Simulated probe on the pins in each mode, calibration and accepted modes |
| `TracePibSerializer` | Time base, off mode and busy flag |

The components have no formal proof.

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](../../../LICENSE).

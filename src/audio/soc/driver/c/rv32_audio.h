/* SPDX-License-Identifier: Apache-2.0 */
#ifndef RV32_AUDIO_H
#define RV32_AUDIO_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* Construct with Rv32AudioNew; fields are driver implementation state. */
typedef struct {
    uintptr_t base;
} Rv32Audio;

/* Instance is a zero-based platform instance, never an MMIO address.
 * Construction performs no MMIO and does not reset or enable hardware. */
Rv32Audio Rv32AudioNew(size_t instance);
bool Rv32AudioValid(Rv32Audio device);
size_t Rv32AudioInstanceCount(void);

/* Enable this audio function; codec setup and clock policy remain explicit. */
void Rv32AudioPlayback(Rv32Audio device, bool enabled);

/* Enable this audio function; codec setup and clock policy remain explicit. */
void Rv32AudioRecording(Rv32Audio device, bool enabled);

/* Enable this audio function; codec setup and clock policy remain explicit. */
void Rv32AudioTransmitInterrupt(Rv32Audio device, bool enabled);

/* Enable this audio function; codec setup and clock policy remain explicit. */
void Rv32AudioReceiveInterrupt(Rv32Audio device, bool enabled);

/* Enable this audio function; codec setup and clock policy remain explicit. */
void Rv32AudioErrorInterrupt(Rv32Audio device, bool enabled);

/* Enable this audio function; codec setup and clock policy remain explicit. */
void Rv32AudioClocks(Rv32Audio device, bool enabled);

/* Enable this audio function; codec setup and clock policy remain explicit. */
void Rv32AudioTone(Rv32Audio device, bool enabled);

/* Whether the playback queue can accept a sample. */
bool Rv32AudioTxReady(Rv32Audio device);

/* Whether the recording queue contains a sample. */
bool Rv32AudioRxReady(Rv32Audio device);

/* Queue one signed sample; left and right alternate. */
bool Rv32AudioTryWrite(Rv32Audio device, int32_t value);

/* Pop one sign-extended sample from the recording queue. */
bool Rv32AudioTryRead(Rv32Audio device, int32_t* value);

/* Clear only playback underflow, recording overflow and dropped write. */
void Rv32AudioClearErrors(Rv32Audio device);

/* Read hardware-reported playback capacity. */
uint16_t Rv32AudioPlaybackDepth(Rv32Audio device);

/* Read hardware-reported recording capacity. */
uint16_t Rv32AudioRecordingDepth(Rv32Audio device);

/* Configure the master-clock accumulator with clocks disabled. */
void Rv32AudioSetXckStep(Rv32Audio device, uint32_t value);

/* Configure the master-clock accumulator with clocks disabled. */
void Rv32AudioSetXckModulus(Rv32Audio device, uint32_t value);

/* Configure this audio parameter with playback/clocks stopped. */
void Rv32AudioSetBitDivider(Rv32Audio device, uint16_t value);

/* Configure this audio parameter with playback/clocks stopped. */
void Rv32AudioSetSlotBits(Rv32Audio device, uint16_t value);

/* Configure this audio parameter with playback/clocks stopped. */
void Rv32AudioSetToneHalfPeriod(Rv32Audio device, uint16_t value);

/* Configure this audio parameter with playback/clocks stopped. */
void Rv32AudioSetToneAmplitude(Rv32Audio device, uint16_t value);

/* Select a typed sample width; hardware state changes should be serialized. */
bool Rv32AudioSetSampleWidth(Rv32Audio device, uint8_t code);

#endif

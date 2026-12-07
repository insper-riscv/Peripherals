// SPDX-License-Identifier: Apache-2.0
// Configuração de plataforma de teste, com instâncias fictícias para o teste de
// contratos. Número de instâncias declaradas.
#define RV32_HDMI_INSTANCE_COUNT 1
// Endereço base de cada instância.
#define RV32_HDMI_BASES {(uintptr_t)0x10F00000u}
// Deslocamento do framebuffer na janela, em bytes, de cada instância.
#define RV32_HDMI_FRAMEBUFFER_OFFSET {2048}
// Tamanho da janela de MMIO, em bytes, de cada instância.
#define RV32_HDMI_WINDOW_BYTES {4096}

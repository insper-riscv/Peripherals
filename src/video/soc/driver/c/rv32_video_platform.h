// SPDX-License-Identifier: Apache-2.0
// Valores de reserva seguros. O SDK substitui este arquivo a partir do
// platform.yaml.
#ifndef RV32_VIDEO_PLATFORM_H
#define RV32_VIDEO_PLATFORM_H

// Quantidade de instâncias do framebuffer de vídeo; zero significa ausente.
#define RV32_VIDEO_INSTANCE_COUNT 0
// Endereços base das instâncias do framebuffer de vídeo.
#define RV32_VIDEO_BASES {0}
// Deslocamento do framebuffer dentro da janela, em bytes.
#define RV32_VIDEO_FRAMEBUFFER_OFFSET {131072}
// Tamanho da janela MMIO de cada instância, em bytes.
#define RV32_VIDEO_WINDOW_BYTES {262144}

#endif

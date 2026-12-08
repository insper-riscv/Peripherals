# Pendências do driver da ponte USB

🌐 [Português](../../pt-br/USB/usb_pendencias.md) · [English](../../en/USB/usb_pendencias.md)

## 1. O que o datasheet precisa confirmar

Itens do [driver C da ponte USB](usb_driver.md) que dependem do datasheet e do guia de programação do CY7C67200.

1. Bit do mailbox no status da HPI e a polaridade de cada flag.
2. Existência de leitura fantasma após posicionar ADDRESS e o ponteiro após o último acesso.
3. Códigos de comando, aceite e recusa do BIOS, a área de parâmetros e onde ficam os resultados.
4. Se o salto de código responde com aceite antes de executar.
5. Larguras do pulso de reset e do tempo de boot, e o modo de boot pela HPI.
6. Registrador de revisão do chip (candidato para o primeiro teste na placa).
7. O firmware de host e de dispositivo, e suas estruturas, para a enumeração de pendrive ou teclado (item T27).

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../LICENSE).

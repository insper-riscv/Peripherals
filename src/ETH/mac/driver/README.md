# Driver ETH

🌐 [Português](README.md) · [English](README.en.md)

## 1. Visão geral

A implementação em C fica em `c/`. O Rust usa bindgen em `rust/insper-riscv-eth-sys` e uma API segura `no_std` em `rust/insper-riscv-eth`. Execute `cargo doc --no-deps` no workspace para ver exemplos de cada operação pública.

## 2. Construção

Construa com `rv32_eth_new(instance)` ou `Ethernet::instance(instance)`; `Ethernet::new()` seleciona a instância zero. O índice seleciona uma instância da plataforma, não um endereço físico. A construção não realiza MMIO nem reset. Os cabeçalhos de espaço reservado não configurados informam, de propósito, que não há hardware disponível.

## 3. Integração com o SDK

O SDK descobre `c/driver.yaml`, associa `kind` (e `device` do PS/2) em `platform.yaml` e gera tabelas de endereços e variantes em `vendor/ETH`. Para Rust, adiciona apenas o crate seguro como dependência direta do Cargo; o crate sys compila e vincula a mesma implementação em C. Os arquivos gerados não devem ser editados no local, porque a regeneração recusa sobrescrever edições manuais.

## 4. Validação e concorrência

As operações em C validam o handle e os argumentos. O Rust valida handles e valores limitados na construção e usa campos privados e handles emprestados para pinos, canais e palavras de buffer. Acessos a registradores sem falha em tempo de execução são infalíveis; a prontidão da FIFO, dispositivos ocupados e a espera limitada continuam falíveis. A configuração deve ser serializada com outros handles e tratadores de interrupção, pois esses wrappers não oferecem trava global do sistema nem despachante de interrupções.

## 5. Exemplos

Os modelos `c/examples/main.c.in` e `main.rs.in` viram projetos independentes em `vendor/ETH/example/`, com `rv32.toml`, tarefas do editor e arquivos de Dev Container. Eles apenas inspecionam o estado de status e capacidade que não consome dados, portanto são exemplos de compilação e de API, não testes funcionais de dispositivo externo.

## 6. Operações em C

| Operação | Descrição |
| :--- | :--- |
| `rv32_eth_enable_receive` | Controla a habilitação de recepção; serialize as mudanças de configuração. |
| `rv32_eth_promiscuous` | Controla o modo promíscuo; serialize as mudanças de configuração. |
| `rv32_eth_broadcast` | Controla a aceitação de broadcast; serialize as mudanças de configuração. |
| `rv32_eth_multicast` | Controla a aceitação de multicast; serialize as mudanças de configuração. |
| `rv32_eth_accept_errors` | Controla a aceitação de quadros com erro; serialize as mudanças de configuração. |
| `rv32_eth_hold_phy_reset` | Controla a retenção do reset do PHY; serialize as mudanças de configuração. |
| `rv32_eth_reset` | Requisita um reset do MAC; o hardware limpa registradores e filas. |
| `rv32_eth_tx_busy` | Lê o estado de transmissão ocupada sem limpar eventos. |
| `rv32_eth_rx_ready` | Lê o estado de recepção pronta sem limpar eventos. |
| `rv32_eth_mdio_busy` | Lê o estado de MDIO ocupado sem limpar eventos. |
| `rv32_eth_phy_interrupt` | Lê o estado de interrupção do PHY sem limpar eventos. |
| `rv32_eth_mdio_no_ack` | Lê o estado de falta de reconhecimento do MDIO sem limpar eventos. |
| `rv32_eth_clear_events` | Reconhece eventos de RX, TX, erro e MDIO; o nível do PHY não é W1C. |
| `rv32_eth_receive_interrupt` | Habilita a fonte de interrupção de recepção. |
| `rv32_eth_transmit_interrupt` | Habilita a fonte de interrupção de transmissão. |
| `rv32_eth_error_interrupt` | Habilita a fonte de interrupção de erro. |
| `rv32_eth_mdio_interrupt` | Habilita a fonte de interrupção do MDIO. |
| `rv32_eth_phy_irq_enable` | Habilita a fonte de interrupção do PHY. |
| `rv32_eth_transmitted_frames` | Lê o contador de quadros transmitidos sem zerá-lo. |
| `rv32_eth_received_frames` | Lê o contador de quadros recebidos sem zerá-lo. |
| `rv32_eth_crc_errors` | Lê o contador de erros de CRC sem zerá-lo. |
| `rv32_eth_phy_errors` | Lê o contador de erros do PHY sem zerá-lo. |
| `rv32_eth_dropped_frames` | Lê o contador de quadros descartados sem zerá-lo. |
| `rv32_eth_filtered_frames` | Lê o contador de quadros filtrados sem zerá-lo. |
| `rv32_eth_receive_length` | Comprimento do quadro pronto, sem o FCS. |
| `rv32_eth_mdio_data` | Resultado da última leitura MDIO concluída. |
| `rv32_eth_set_mac` | Define os seis octetos na ordem do fio, sem conversões de endianness do host. |
| `rv32_eth_send` | Enfileira um quadro; o hardware fornece o preenchimento e o FCS e não espera a conclusão. |
| `rv32_eth_receive` | Copia e libera um quadro pronto; um destino curto o deixa pendente. |
| `rv32_eth_mdio_start` | Inicia uma transação MDIO Clause-22 sem fazer polling indefinidamente. |

Este é um driver de MAC e MDIO, não uma pilha TCP/IP nem uma inicialização de PHY específica da placa.

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../../LICENSE).

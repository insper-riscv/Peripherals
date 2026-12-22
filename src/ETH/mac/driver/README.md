# Driver ETH

🌐 [Português](README.md) · [English](README.en.md)

## 1. Visão geral

A implementação em C fica em `c/`. O Rust usa bindgen em `rust/insper-riscv-eth-sys` e uma API segura `no_std` em `rust/insper-riscv-eth`. Execute `cargo doc --no-deps` no workspace para ver exemplos de cada operação pública.

## 2. Construção

Construa com `Rv32EthNew(instance)` ou `Ethernet::instance(instance)`; `Ethernet::new()` seleciona a instância zero. O índice seleciona uma instância da plataforma, não um endereço físico. A construção não realiza MMIO nem reset. Os cabeçalhos de espaço reservado não configurados informam, de propósito, que não há hardware disponível.

## 3. Integração com o SDK

O SDK descobre `c/driver.yaml`, associa `kind` (e `device` do PS/2) em `platform.yaml` e gera tabelas de endereços e variantes em `vendor/ETH`. Para Rust, adiciona apenas o crate seguro como dependência direta do Cargo; o crate sys compila e vincula a mesma implementação em C. Os arquivos gerados não devem ser editados no local, porque a regeneração recusa sobrescrever edições manuais.

## 4. Validação e concorrência

As operações em C validam o handle e os argumentos. O Rust valida handles e valores limitados na construção e usa campos privados e handles emprestados para pinos, canais e palavras de buffer. Acessos a registradores sem falha em tempo de execução são infalíveis; a prontidão da FIFO, dispositivos ocupados e a espera limitada continuam falíveis. A configuração deve ser serializada com outros handles e tratadores de interrupção, pois esses wrappers não oferecem trava global do sistema nem despachante de interrupções.

## 5. Exemplos

Os modelos `c/examples/main.c.in` e `main.rs.in` viram projetos independentes em `vendor/ETH/example/`, com `rv32.toml`, tarefas do editor e arquivos de Dev Container. Eles apenas inspecionam o estado de status e capacidade que não consome dados, portanto são exemplos de compilação e de API, não testes funcionais de dispositivo externo.

## 6. Operações em C

| Operação | Descrição |
| :--- | :--- |
| `Rv32EthEnableReceive` | Controla a habilitação de recepção; serialize as mudanças de configuração. |
| `Rv32EthPromiscuous` | Controla o modo promíscuo; serialize as mudanças de configuração. |
| `Rv32EthBroadcast` | Controla a aceitação de broadcast; serialize as mudanças de configuração. |
| `Rv32EthMulticast` | Controla a aceitação de multicast; serialize as mudanças de configuração. |
| `Rv32EthAcceptErrors` | Controla a aceitação de quadros com erro; serialize as mudanças de configuração. |
| `Rv32EthHoldPhyReset` | Controla a retenção do reset do PHY; serialize as mudanças de configuração. |
| `Rv32EthReset` | Requisita um reset do MAC; o hardware limpa registradores e filas. |
| `Rv32EthTxBusy` | Lê o estado de transmissão ocupada sem limpar eventos. |
| `Rv32EthRxReady` | Lê o estado de recepção pronta sem limpar eventos. |
| `Rv32EthMdioBusy` | Lê o estado de MDIO ocupado sem limpar eventos. |
| `Rv32EthPhyInterrupt` | Lê o estado de interrupção do PHY sem limpar eventos. |
| `Rv32EthMdioNoAck` | Lê o estado de falta de reconhecimento do MDIO sem limpar eventos. |
| `Rv32EthClearEvents` | Reconhece somente os eventos de RX, TX, erro e MDIO escolhidos pela máscara `events`; o nível do PHY não é W1C. |
| `Rv32EthReceiveInterrupt` | Habilita a fonte de interrupção de recepção. |
| `Rv32EthTransmitInterrupt` | Habilita a fonte de interrupção de transmissão. |
| `Rv32EthErrorInterrupt` | Habilita a fonte de interrupção de erro. |
| `Rv32EthMdioInterrupt` | Habilita a fonte de interrupção do MDIO. |
| `Rv32EthPhyIrqEnable` | Habilita a fonte de interrupção do PHY. |
| `Rv32EthTransmittedFrames` | Lê o contador de quadros transmitidos sem zerá-lo. |
| `Rv32EthReceivedFrames` | Lê o contador de quadros recebidos sem zerá-lo. |
| `Rv32EthCrcErrors` | Lê o contador de erros de CRC sem zerá-lo. |
| `Rv32EthPhyErrors` | Lê o contador de erros do PHY sem zerá-lo. |
| `Rv32EthDroppedFrames` | Lê o contador de quadros descartados sem zerá-lo. |
| `Rv32EthFilteredFrames` | Lê o contador de quadros filtrados sem zerá-lo. |
| `Rv32EthReceiveLength` | Comprimento do quadro pronto, sem o FCS. |
| `Rv32EthMdioData` | Resultado da última leitura MDIO concluída. |
| `Rv32EthSetMac` | Define os seis octetos na ordem do fio, sem conversões de endianness do host. |
| `Rv32EthSend` | Enfileira um quadro; o hardware fornece o preenchimento e o FCS e não espera a conclusão. |
| `Rv32EthReceive` | Copia e libera um quadro pronto; um destino curto o deixa pendente. |
| `Rv32EthMdioStart` | Inicia uma transação MDIO Clause-22 sem fazer polling indefinidamente. |

Este é um driver de MAC e MDIO, não uma pilha TCP/IP nem uma inicialização de PHY específica da placa.

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../../LICENSE).

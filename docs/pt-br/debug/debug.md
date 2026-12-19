# Depuração: Debug Module e JTAG

O bloco de depuração liga um depurador no computador ao hart do Core. O caminho é GDB, OpenOCD, JTAG, *Debug Transport Module* (DTM), *Debug Module* e a interface de depuração do núcleo, conforme a *RISC-V Debug Specification* 1.0.

```text
GDB  -->  OpenOCD  -->  JTAG  -->  DTM  -->  Debug Module  -->  núcleo e memória
```

## 1. Topos

| Entidade | `DBG_JTAG` | O que é |
| :--- | :--- | :--- |
| `jtag_debug` | `PINS` | TAP próprio nos pinos `TCK`, `TMS`, `TDI`, `TDO` e, se houver, `TRST` |
| `virtual_jtag_debug` | `VIRTUAL` | O mesmo DTM sobre o Virtual JTAG da Intel, só em FPGA Intel |

Os dois têm a porta `o_ndmreset`, que o SoC leva ao reset de tudo menos deste bloco. O `i_rst` é o reset de energização.

## 2. DTM

| Instrução (5 bits) | Código | Registrador |
| :--- | :--- | :--- |
| `IDCODE` | `0x01` | 32 bits, do generic `idcode` |
| `dtmcs` | `0x10` | `version` 1, `abits` 7, `idle` 1, `dmireset` e `dtmhardreset` |
| `dmi` | `0x11` | Endereço de 7 bits, dado de 32 e operação de 2 |
| `BYPASS` | `0x1F` e demais | 1 bit |

O pedido atravessa do clock de teste para o clock do sistema por um handshake de um acesso por vez. Capturar ou pedir um acesso com outro em andamento responde "ocupado" até o `dmireset`. O clock de teste pode ter qualquer relação com o do sistema.

## 3. Debug Module

Há um hart. O *Debug Module* não tem ROM nem região no mapa de memória: com o hart parado, ele entrega uma instrução por vez, e o dado passa pelo CSR `0x7B4`, que espelha `data0`.

| Recurso | Valor |
| :--- | :--- |
| `dmstatus.version` | 3 (especificação 1.0), `impebreak` 1 e `hasresethaltreq` 1 |
| `hartinfo` | `nscratch` 2, `dataaccess` 0, `dataaddr` `0x7B4` |
| Dados | `data0` |
| Buffer de programa | 8 palavras, percorridas até um `ebreak` ou a última |
| Comando abstrato | Acesso de 32 bits a registrador inteiro (`0x1000` a `0x101F`), com `postexec` |
| `abstractauto` | Disponível para `data0` e o buffer de programa |
| `haltsum0` | Bit 0 |
| Acesso ao barramento do sistema | Ausente (`sbcs` lê zero) |

CSRs e memória são acessados pelo depurador com o buffer de programa, executado pelo hart. Um endereço que o núcleo não pode escrever continua fora do alcance do depurador, como a memória de boot e a memória de instruções.

| `cmderr` | Causa |
| :--- | :--- |
| 1 | Acesso a um registrador do comando com um comando em andamento |
| 2 | Comando não suportado |
| 3 | Uma instrução do comando terminou em exceção |
| 4 | Hart não parado |

## 4. Interface com o núcleo

| Porta | Direção | Significado |
| :--- | :--- | :--- |
| `o_haltreq`, `o_resumereq`, `o_resethaltreq`, `o_ackhavereset` | saída | Controle de parada, retomada e reset |
| `i_halted`, `i_running`, `i_resumeack`, `i_havereset` | entrada | Estado do hart |
| `o_instr_valid`, `o_instr`, `i_instr_ready`, `i_instr_done`, `i_instr_err` | saída e entrada | Uma instrução por vez |
| `o_data`, `i_data`, `i_data_we` | saída e entrada | `data0` |

As portas ligam uma a uma às portas `dbg` do topo `core` do repositório Core, com `ISA_SDEXT` ligada.

## 5. Uso com o OpenOCD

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

## 6. Testes

`tests/python/unittests/debug/jtag_debug.py` conduz os pinos JTAG contra um modelo de hart em Python e confere o DTM, o controle do hart, os comandos abstratos, o buffer de programa e os erros.

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../LICENSE).

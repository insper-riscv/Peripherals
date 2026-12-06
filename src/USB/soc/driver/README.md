# Driver USB HPI em C e Rust

🌐 [Português](README.md) · [English](README.en.md)

## 1. API Rust

O crate Rust seguro `insper-riscv-usb` encapsula a ponte HPI em C. `Usb::new()` e `Usb::instance(index)` selecionam as instâncias geradas pela plataforma. `ChipWord::new(index)` aceita um índice lógico de palavra de 16 bits e faz a conversão para endereço de byte. As operações com slices rejeitam estouro do espaço de endereços, e toda espera tem um orçamento de polling diferente de zero. Veja `cargo doc --no-deps` para exemplos de funções. A configuração deve ser serializada.

## 2. API C

A fábrica de instâncias em C é `rv32_usb_instance_new(index)`. `rv32_usb_profile_new()` inicializa todos os campos sem supor um BIOS de chip específico. O crate seguro não usa valores padrão de registradores do BIOS não verificados e não implementa a enumeração de host USB.

## 3. Exemplos

`c/examples/main.c.in` e `main.rs.in` inspecionam apenas o status da ponte, portanto não ocorrem reset do chip, consumo da RAM do chip nem operação de dispositivo conectado. O SDK 0.10.0 os transforma em projetos de exemplo completos de vendor, com arquivos de Dev Container e de editor.

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../../LICENSE).

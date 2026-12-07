// SPDX-License-Identifier: Apache-2.0
use std::env;
use std::path::PathBuf;

fn main() {
    let manifest = PathBuf::from(
        env::var_os("CARGO_MANIFEST_DIR")
            .expect("o Cargo sempre define CARGO_MANIFEST_DIR ao executar o build.rs"),
    );
    let original = manifest.join("../../c");
    let c_dir = if original.join("rv32_keyboard.c").is_file() {
        original
    } else {
        manifest.join("../..")
    }
    .canonicalize()
    .expect("KEYBOARD C driver missing");
    let config = Some(
        env::var_os("RV32_KEYBOARD_CONFIG_DIR")
            .map(PathBuf::from)
            .unwrap_or_else(|| c_dir.clone()),
    );
    println!("cargo:rerun-if-env-changed=RV32_KEYBOARD_CONFIG_DIR");
    let source = c_dir.join("rv32_keyboard.c");
    let header = c_dir.join("rv32_keyboard.h");
    let wrapper = manifest.join("wrapper.h");
    let target = env::var("TARGET").expect("o Cargo sempre define TARGET ao executar o build.rs");
    let host = env::var("HOST").expect("o Cargo sempre define HOST ao executar o build.rs");
    let isa = target_isa(&target, &host);

    println!("cargo:rerun-if-changed={}", source.display());
    println!("cargo:rerun-if-changed={}", header.display());
    println!(
        "cargo:rerun-if-changed={}",
        c_dir.join("rv32_keyboard_platform.h").display()
    );
    println!("cargo:rerun-if-changed={}", wrapper.display());
    println!("cargo:rerun-if-env-changed=LIBCLANG_PATH");
    println!("cargo:rerun-if-env-changed=CLANG_PATH");

    let mut bindings = bindgen::Builder::default()
        .header(wrapper.to_string_lossy())
        .clang_arg(format!("-I{}", c_dir.display()))
        .clang_arg("-std=gnu23")
        .clang_arg("-ffreestanding")
        .clang_arg("-fparse-all-comments")
        .allowlist_type("Rv32Keyboard.*")
        .allowlist_function("Rv32Keyboard.*")
        .allowlist_var("(RV32_KEYBOARD_|kRv32Keyboard).*")
        .prepend_enum_name(false)
        .use_core()
        .size_t_is_usize(true)
        .rust_target(
            bindgen::RustTarget::stable(85, 0)
                .expect("a versão 1.85.0 do Rust é um alvo válido do bindgen"),
        )
        .rust_edition(bindgen::RustEdition::Edition2024)
        .parse_callbacks(Box::new(bindgen::CargoCallbacks::new()));

    if let Some(ref directory) = config {
        assert!(
            directory.join("rv32_keyboard_platform.h").is_file(),
            "RV32_KEYBOARD_CONFIG_DIR must contain rv32_keyboard_platform.h"
        );
        let platform = directory.join("../rv32_platform.h");
        if platform.is_file() {
            println!("cargo:rerun-if-changed={}", platform.display());
        }
        bindings = bindings.clang_arg(format!("-I{}", directory.display()));
        println!(
            "cargo:rerun-if-changed={}",
            directory.join("rv32_keyboard_platform.h").display()
        );
    }

    // Os triplos riscv32i/riscv32im do Rust não são nomes de alvo do Clang.
    // Os dois analisadores devem usar a ABI do alvo, nunca o tamanho de
    // ponteiro da máquina que compila.
    if let Some(isa) = isa {
        bindings = bindings.clang_args([
            "--target=riscv32-unknown-none-elf",
            &format!("-march={isa}"),
            "-mabi=ilp32",
        ]);
    }

    let output = PathBuf::from(
        env::var_os("OUT_DIR").expect("o Cargo sempre define OUT_DIR ao executar o build.rs"),
    );

    bindings
        .generate()
        .expect("KEYBOARD bindgen failed: install host libclang and check LIBCLANG_PATH")
        .write_to_file(output.join("bindings.rs"))
        .expect("Cannot write generated KEYBOARD bindings");

    let mut c_build = cc::Build::new();

    if let Some(ref directory) = config {
        c_build.include(directory);
    }
    c_build
        .file(source)
        .include(c_dir)
        .std("gnu23")
        .flag("-ffreestanding")
        .warnings(true)
        .extra_warnings(true);

    // Sem esta escolha, o cc-rs assume RV32IMAC para RV32 sem sistema
    // operacional. O perfil do processador é fixado explicitamente porque os
    // núcleos RV32I/IM não implementam as extensões A e C.
    if let Some(isa) = isa {
        c_build.flag(format!("-march={isa}")).flag("-mabi=ilp32");
    }

    // O Clang compila tanto para a máquina local quanto para RV32 sem sistema
    // operacional, sem precisar de um sysroot. Se quem chama escolher outro
    // compilador por variável de ambiente, essa escolha é respeitada.
    let underscored_target = target.replace('-', "_");
    let compiler_overridden = [
        format!("CC_{target}"),
        format!("CC_{underscored_target}"),
        if target == host {
            "HOST_CC"
        } else {
            "TARGET_CC"
        }
        .to_owned(),
        "CC".to_owned(),
    ]
    .iter()
    .any(|name| env::var_os(name).is_some());

    if !compiler_overridden {
        c_build.compiler(env::var_os("CLANG_PATH").unwrap_or_else(|| "clang".into()));
    }

    // O cc-rs emite as diretivas de busca e de ligação do Cargo para esta
    // biblioteca estática.
    c_build.compile("rv32_keyboard");
}

/// Devolve a ISA do Clang para o alvo, ou `None` quando o alvo é a máquina local.
///
/// # Panics
///
/// Entra em pânico se o alvo é um cruzado diferente de RV32I e RV32IM.
fn target_isa(target: &str, host: &str) -> Option<&'static str> {
    match target {
        "riscv32i-unknown-none-elf" => Some("rv32i"),
        "riscv32im-unknown-none-elf" => Some("rv32im"),
        _ if target == host => None,
        _ => panic!("Unsupported cross target {target}; use RV32I, RV32IM or native host tests"),
    }
}

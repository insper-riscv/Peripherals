// SPDX-License-Identifier: Apache-2.0
use std::env;
use std::path::PathBuf;

fn main() {
    let manifest = PathBuf::from(
        env::var_os("CARGO_MANIFEST_DIR").expect("o Cargo sempre define CARGO_MANIFEST_DIR"),
    );
    let original = manifest.join("../../c");
    let c_dir = if original.join("rv32_timer.c").is_file() {
        original
    } else {
        manifest.join("../..")
    }
    .canonicalize()
    .expect("TIMER C driver missing");
    let config = Some(
        env::var_os("RV32_TIMER_CONFIG_DIR")
            .map(PathBuf::from)
            .unwrap_or_else(|| c_dir.clone()),
    );
    println!("cargo:rerun-if-env-changed=RV32_TIMER_CONFIG_DIR");
    let source = c_dir.join("rv32_timer.c");
    let header = c_dir.join("rv32_timer.h");
    let wrapper = manifest.join("wrapper.h");
    let target = env::var("TARGET").expect("o Cargo sempre define TARGET para build scripts");
    let host = env::var("HOST").expect("o Cargo sempre define HOST para build scripts");
    let isa = target_isa(&target, &host);

    println!("cargo:rerun-if-changed={}", source.display());
    println!("cargo:rerun-if-changed={}", header.display());
    println!(
        "cargo:rerun-if-changed={}",
        c_dir.join("rv32_timer_platform.h").display()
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
        .allowlist_type("Rv32Timer.*")
        .allowlist_function("Rv32Timer.*")
        .allowlist_var("(RV32_TIMER_|kRv32Timer).*")
        .prepend_enum_name(false)
        .use_core()
        .size_t_is_usize(true)
        .rust_target(
            bindgen::RustTarget::stable(85, 0)
                .expect("Rust 1.85 é uma versão estável válida para o bindgen"),
        )
        .rust_edition(bindgen::RustEdition::Edition2024)
        .parse_callbacks(Box::new(bindgen::CargoCallbacks::new()));

    if let Some(ref directory) = config {
        assert!(
            directory.join("rv32_timer_platform.h").is_file(),
            "RV32_TIMER_CONFIG_DIR must contain rv32_timer_platform.h"
        );
        let platform = directory.join("../rv32_platform.h");
        if platform.is_file() {
            println!("cargo:rerun-if-changed={}", platform.display());
        }
        bindings = bindings.clang_arg(format!("-I{}", directory.display()));
        println!(
            "cargo:rerun-if-changed={}",
            directory.join("rv32_timer_platform.h").display()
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

    let output = PathBuf::from(env::var_os("OUT_DIR").expect("o Cargo sempre define OUT_DIR"));

    bindings
        .generate()
        .expect("TIMER bindgen failed: install host libclang and check LIBCLANG_PATH")
        .write_to_file(output.join("bindings.rs"))
        .expect("Cannot write generated TIMER bindings");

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

    // Sem isso o cc-rs usa RV32IMAC por padrão em RV32 bare-metal. O perfil
    // do processador é escolhido de forma explícita: os núcleos RV32I/IM não
    // implementam as extensões A/C.
    if let Some(isa) = isa {
        c_build.flag(format!("-march={isa}")).flag("-mabi=ilp32");
    }

    // O Clang atende tanto o host quanto o RV32 bare-metal sem sysroot de SDK.
    // Os overrides do cc-rs são respeitados quando quem chama escolhe
    // explicitamente outro compilador.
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

    // O cc-rs emite as diretivas link-search/link-lib do Cargo para este
    // arquivo estático.
    c_build.compile("rv32_timer");
}

/// Converte o triplo do alvo Rust na ISA passada ao Clang, ou `None` para o host.
fn target_isa(target: &str, host: &str) -> Option<&'static str> {
    match target {
        "riscv32i-unknown-none-elf" => Some("rv32i"),
        "riscv32im-unknown-none-elf" => Some("rv32im"),
        _ if target == host => None,
        _ => panic!("Unsupported cross target {target}; use RV32I, RV32IM or native host tests"),
    }
}

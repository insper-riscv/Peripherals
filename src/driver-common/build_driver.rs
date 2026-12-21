// SPDX-License-Identifier: Apache-2.0
//! Roteiro de build compartilhado das crates `*-sys` dos drivers C: gera os
//! bindings com o bindgen e compila o driver com o Clang. Cada crate tem um
//! `build.rs` mínimo que inclui este arquivo por `#[path]` e chama [`run`].
use bindgen::callbacks::{EnumVariantValue, ItemInfo, ItemKind, ParseCallbacks};
use std::env;
use std::path::PathBuf;
use std::sync::{Arc, Mutex};

/// Gera os bindings e compila o driver C de um periférico.
///
/// # Argumentos
///
/// * `lower` - nome do driver em minúsculas, como em `rv32_<lower>.c`.
/// * `camel` - nome do driver em `UpperCamelCase`, como em `Rv32<camel>`.
/// * `extra_sources` - fontes C além de `rv32_<lower>.c`, na mesma pasta.
///
/// # Panics
///
/// Entra em pânico se o driver C, o libclang ou o alvo não estão disponíveis.
pub fn run(lower: &str, camel: &str, extra_sources: &[&str]) {
    let upper = lower.to_ascii_uppercase();
    let manifest = PathBuf::from(
        env::var_os("CARGO_MANIFEST_DIR")
            .expect("o Cargo sempre define CARGO_MANIFEST_DIR ao executar o build.rs"),
    );
    let original = manifest.join("../../c");
    let c_dir = if original.join(format!("rv32_{lower}.c")).is_file() {
        original
    } else {
        manifest.join("../..")
    }
    .canonicalize()
    .expect("C driver missing");
    let config = Some(
        env::var_os(format!("RV32_{upper}_CONFIG_DIR"))
            .map(PathBuf::from)
            .unwrap_or_else(|| c_dir.clone()),
    );
    println!("cargo:rerun-if-env-changed=RV32_{upper}_CONFIG_DIR");
    let source = c_dir.join(format!("rv32_{lower}.c"));
    let header = c_dir.join(format!("rv32_{lower}.h"));
    let wrapper = manifest.join("wrapper.h");
    let target = env::var("TARGET").expect("o Cargo sempre define TARGET ao executar o build.rs");
    let host = env::var("HOST").expect("o Cargo sempre define HOST ao executar o build.rs");
    let isa = target_isa(&target, &host);

    println!("cargo:rerun-if-changed={}", source.display());
    println!("cargo:rerun-if-changed={}", header.display());
    println!(
        "cargo:rerun-if-changed={}",
        c_dir.join(format!("rv32_{lower}_platform.h")).display()
    );
    println!("cargo:rerun-if-changed={}", wrapper.display());
    println!("cargo:rerun-if-env-changed=LIBCLANG_PATH");
    println!("cargo:rerun-if-env-changed=CLANG_PATH");

    let names = Arc::new(Mutex::new(Vec::new()));
    let mut bindings = bindgen::Builder::default()
        .header(wrapper.to_string_lossy())
        .clang_arg(format!("-I{}", c_dir.display()))
        .clang_arg("-std=gnu23")
        .clang_arg("-ffreestanding")
        .clang_arg("-fparse-all-comments")
        .allowlist_type(format!("Rv32{camel}.*"))
        .allowlist_function(format!("Rv32{camel}.*"))
        .allowlist_var(format!("(RV32_{upper}_|kRv32{camel}).*"))
        .prepend_enum_name(false)
        .use_core()
        .size_t_is_usize(true)
        .rust_target(
            bindgen::RustTarget::stable(85, 0)
                .expect("a versão 1.85.0 do Rust é um alvo válido do bindgen"),
        )
        .rust_edition(bindgen::RustEdition::Edition2024)
        .parse_callbacks(Box::new(bindgen::CargoCallbacks::new()))
        .parse_callbacks(Box::new(RustNames {
            seen: Arc::clone(&names),
        }));

    if let Some(ref directory) = config {
        assert!(
            directory.join(format!("rv32_{lower}_platform.h")).is_file(),
            "RV32_{upper}_CONFIG_DIR must contain rv32_{lower}_platform.h"
        );
        let platform = directory.join("../rv32_platform.h");
        if platform.is_file() {
            println!("cargo:rerun-if-changed={}", platform.display());
        }
        bindings = bindings.clang_arg(format!("-I{}", directory.display()));
        println!(
            "cargo:rerun-if-changed={}",
            directory.join(format!("rv32_{lower}_platform.h")).display()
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
        .expect("bindgen failed: install host libclang and check LIBCLANG_PATH")
        .write_to_file(output.join("bindings.rs"))
        .expect("Cannot write the generated bindings");

    // Mapa nome em C -> nome em Rust, lido pelo gerador da documentação.
    let mut map: Vec<(String, String)> = names
        .lock()
        .expect("o mutex de nomes nunca é envenenado")
        .clone();
    map.sort();
    let table: String = map.iter().map(|(c, r)| format!("{c}\t{r}\n")).collect();
    std::fs::write(output.join("rust_names.tsv"), table)
        .expect("Cannot write the C to Rust name map");

    let mut c_build = cc::Build::new();

    if let Some(ref directory) = config {
        c_build.include(directory);
    }
    for extra in extra_sources {
        let file = c_dir.join(extra);
        println!("cargo:rerun-if-changed={}", file.display());
        c_build.file(file);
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
    c_build.compile(&format!("rv32_{lower}"));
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

/// Converte os nomes do C (estilo Google) em nomes idiomáticos de Rust e registra
/// cada par (nome em C, nome em Rust) para o mapa publicado na documentação.
#[derive(Debug)]
struct RustNames {
    /// Pares vistos durante a geração, compartilhados com o `main`.
    seen: Arc<Mutex<Vec<(String, String)>>>,
}

impl ParseCallbacks for RustNames {
    fn item_name(&self, info: ItemInfo<'_>) -> Option<String> {
        let renamed = match info.kind {
            ItemKind::Function if info.name.starts_with(|c: char| c.is_ascii_uppercase()) => {
                to_snake_case(info.name)
            }
            ItemKind::Var if is_k_constant(info.name) => {
                to_snake_case(&info.name[1..]).to_ascii_uppercase()
            }
            _ => return None,
        };
        self.seen
            .lock()
            .expect("o mutex de nomes nunca é envenenado")
            .push((info.name.to_owned(), renamed.clone()));
        Some(renamed)
    }

    fn enum_variant_name(
        &self,
        _enum_name: Option<&str>,
        original_variant_name: &str,
        _variant_value: EnumVariantValue,
    ) -> Option<String> {
        if !is_k_constant(original_variant_name) {
            return None;
        }
        let renamed = to_snake_case(&original_variant_name[1..]).to_ascii_uppercase();
        self.seen
            .lock()
            .expect("o mutex de nomes nunca é envenenado")
            .push((original_variant_name.to_owned(), renamed.clone()));
        Some(renamed)
    }
}

/// Diz se o nome C é uma constante no estilo `kNomeConstante`.
fn is_k_constant(name: &str) -> bool {
    let mut chars = name.chars();
    chars.next() == Some('k') && chars.next().is_some_and(|c| c.is_ascii_uppercase())
}

/// Converte `UpperCamelCase` em `snake_case`, mantendo dígitos junto da palavra
/// anterior (`Rv32Adxl345Busy` vira `rv32_adxl345_busy`).
fn to_snake_case(name: &str) -> String {
    let chars: Vec<char> = name.chars().collect();
    let mut out = String::with_capacity(name.len() + 8);
    for (i, &c) in chars.iter().enumerate() {
        if c.is_ascii_uppercase() && i > 0 {
            let prev = chars[i - 1];
            let next_is_lower = chars.get(i + 1).is_some_and(|n| n.is_ascii_lowercase());
            if prev.is_ascii_lowercase()
                || prev.is_ascii_digit()
                || (prev.is_ascii_uppercase() && next_is_lower)
            {
                out.push('_');
            }
        }
        out.push(c.to_ascii_lowercase());
    }
    out
}

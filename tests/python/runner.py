"""Executa os testes cocotb dos periféricos listados em tests.json."""

import argparse
import json
import os
import subprocess
import sys
from dataclasses import InitVar, dataclass, field
from pathlib import Path
from typing import Any, cast

# O cocotb 2.0 separou a API do test runner em Python do pacote
# principal para o cocotb-tools, importado como cocotb_tools.runner.
from cocotb_tools.check_results import get_results
from cocotb_tools.runner import get_runner

NO_REASON = "no reason given"

Parameters = dict[str, bool | int | str]


@dataclass(frozen=True)
class Config:
    """Uma entrada de tests.json.

    Attributes
    ----------
    toplevel : str
        Nome da entidade de topo.
    sources : list[str]
        Fontes VHDL, relativas à raiz do repositório.
    test_module : str
        Nome pontuado do módulo de teste cocotb.
    parameters : Parameters
        Generics da entidade de topo.
    build_args : list[str]
        Argumentos extras da etapa de build.
    test_args : list[str]
        Argumentos extras da etapa de teste.
    skip : bool
        Deixa o teste fora da varredura de todos os testes.
    skip_reason : str
        Motivo de o teste ser pulado.
    c_driver : dict
        Fontes e teste C associados ao contrato do periférico.
    """

    toplevel: str
    sources: list[str]
    test_module: str
    parameters: Parameters = field(default_factory=Parameters)
    build_args: list[str] = field(default_factory=list[str])
    test_args: list[str] = field(default_factory=list[str])
    skip: bool = False
    skip_reason: str = NO_REASON
    c_driver: InitVar[dict[str, str | list[str]] | None] = None


def _resolve_path_parameter(value: str, repo_root: Path) -> str:
    """Retorna o caminho absoluto que um parâmetro nomeia, ou o valor.

    Parameters
    ----------
    value : str
        Valor do parâmetro, que pode ser um caminho.
    repo_root : Path
        Raiz do repositório, tentada quando o caminho não é relativo ao
        diretório atual.

    Returns
    -------
    str
        O caminho resolvido se existir, senão o valor original.
    """
    for candidate in (Path(value), repo_root / value):
        if candidate.exists():
            return str(candidate.resolve())
    return value


def _to_vhdl_parameter(value: bool | int | str, repo_root: Path) -> str:
    """Transforma um generic no texto que o simulador espera.

    Parameters
    ----------
    value : bool | int | str
        Valor do generic.
    repo_root : Path
        Raiz do repositório, usada para resolver valores de caminho.

    Returns
    -------
    str
        O valor como texto.
    """
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    return _resolve_path_parameter(value, repo_root)


def _build_dir(tests_root: Path, test_module: str, toplevel: str) -> Path:
    """Retorna o diretório de build da simulação de um teste.

    Parameters
    ----------
    tests_root : Path
        O diretório de testes do repositório.
    test_module : str
        Nome pontuado do módulo de teste cocotb.
    toplevel : str
        Nome da entidade de topo.

    Returns
    -------
    Path
        O diretório, já criado.
    """
    if ".entities." in test_module:
        group, name = "entities", toplevel
    elif ".instructions." in test_module:
        group, name = "instructions", test_module.rsplit(".", maxsplit=1)[-1]
    else:
        group, name = "misc", toplevel
    build_dir = tests_root / "python/sim_build" / group / name
    build_dir.mkdir(parents=True, exist_ok=True)
    return build_dir


def run_cocotb_test(config: Config) -> None:
    """Compila uma entidade de topo no simulador e roda seus testes.

    Parameters
    ----------
    config : Config
        A entrada de tests.json a executar.

    Raises
    ------
    RuntimeError
        Se algum teste cocotb falhar.
    """
    tests_root = Path(__file__).resolve().parents[1]
    repo_root = Path(__file__).resolve().parents[2]
    sys.path.append(str(repo_root))

    runner = get_runner(os.getenv("SIM", "ghdl"))
    build_dir = _build_dir(tests_root, config.test_module, config.toplevel)
    vhdl_params = {
        key: _to_vhdl_parameter(value, repo_root)
        for key, value in config.parameters.items()
    }

    runner.build(
        vhdl_sources=[repo_root / source for source in config.sources],
        hdl_toplevel=config.toplevel,
        always=True,
        build_dir=build_dir,
        parameters=vhdl_params,
        build_args=config.build_args,
    )

    wave_file = build_dir / "waves.ghw"
    results_xml = runner.test(
        hdl_toplevel=config.toplevel,
        hdl_toplevel_lang="vhdl",
        test_module=config.test_module,
        build_dir=build_dir,
        plusargs=[f"--wave={wave_file}"],
        test_args=config.test_args,
    )
    print(f"Waves: {wave_file} (generated)")

    # O runner.test() retorna normalmente quando um teste cocotb falha;
    # as falhas aparecem só no results.xml.
    total, failed = get_results(results_xml)
    if failed:
        message = f"{failed} of {total} cocotb tests failed"
        raise RuntimeError(message)


def _load_configs(json_path: Path) -> dict[str, Config]:
    """Lê o tests.json, saindo com uma mensagem se não puder ser usado.

    Parameters
    ----------
    json_path : Path
        Caminho do tests.json.

    Returns
    -------
    dict[str, Config]
        As configurações de teste pelo nome.
    """
    try:
        with json_path.open(encoding="utf-8") as file:
            raw = cast(dict[str, dict[str, Any]], json.load(file))
        return {name: Config(**entry) for name, entry in raw.items()}
    except FileNotFoundError:
        print(f"Error: configuration file '{json_path}' not found.")
    except json.JSONDecodeError:
        print(f"Error: the JSON file '{json_path}' is malformed.")
    sys.exit(1)


def _run_all(configs: dict[str, Config]) -> None:
    """Roda todo teste que não esteja marcado como skip.

    As chaves skip e skip_reason são uma exclusão no nível da
    configuração para um teste sabidamente quebrado por motivo alheio.
    Valem só para esta varredura; rodar um teste pelo nome ainda o
    tenta.

    Parameters
    ----------
    configs : dict[str, Config]
        As configurações de teste pelo nome.
    """
    print("Running ALL tests defined in tests.json...")
    failures: list[str] = []
    for name, config in configs.items():
        if config.skip:
            reason = config.skip_reason
            print(f"\n{'=' * 20} SKIPPING TEST: {name.upper()} {'=' * 20}")
            print(f"[SKIP] {reason}")
            continue
        print(f"\n{'=' * 20} STARTING TEST: {name.upper()} {'=' * 20}")
        try:
            run_cocotb_test(config)
        except (RuntimeError, OSError, subprocess.SubprocessError) as error:
            failures.append(name)
            print(f"[FAIL] test '{name}' failed: {error}")
        else:
            print(f"{'-' * 20} TEST {name.upper()} FINISHED {'-' * 20}")
    print("\nAll tests were executed.")
    if failures:
        print(f"[FAIL] {len(failures)} test(s) failed: {', '.join(failures)}")
        sys.exit(1)


def _run_one(name: str, config: Config) -> None:
    """Roda um único teste pelo nome, mesmo que marcado como skip.

    Parameters
    ----------
    name : str
        Nome do teste em tests.json.
    config : Config
        A entrada de tests.json.
    """
    print(f"Running specific test: {name}")
    if config.skip:
        reason = config.skip_reason
        print(
            f"[WARN] '{name}' is marked as skip ({reason}) "
            "-- running anyway, as it was explicitly requested."
        )
    run_cocotb_test(config)
    print(f"\nTest {name} finished.")


def main() -> None:
    """Interpreta a linha de comando e roda os testes pedidos."""
    tests_root = Path(__file__).resolve().parents[1]
    configs = _load_configs(tests_root / "python/tests.json")
    options = [*configs, "all"]

    parser = argparse.ArgumentParser(
        description="Cocotb test runner for the RV32I project"
    )
    parser.add_argument(
        "test_name",
        nargs="?",
        default="all",
        help=f"Name of the test to run. Options: {options}",
    )
    test_name = cast("str", parser.parse_args().test_name)

    if test_name == "all":
        _run_all(configs)
    elif test_name in configs:
        _run_one(test_name, configs[test_name])
    else:
        print(f"Error: test '{test_name}' not found in tests.json.")
        print(f"Available options: {options}")
        sys.exit(1)


if __name__ == "__main__":
    main()

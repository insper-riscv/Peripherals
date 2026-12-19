"""Controlador de FLASH com o endereço físico de 24 e de 14 bits.

O config_pkg padrão é copiado com o ADDR_BITS de cada largura e o
testbench em VHDL é simulado com o GHDL, porque a largura é uma
constante do pacote.
"""

import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import cocotb

from tests.python.utils.check import check
from tests.python.utils.dut import FlashControllerDut

ROOT = Path(__file__).resolve().parents[4]
CONFIG = ROOT / "src/common/src/config_pkg.vhd"
SOURCES = (
    "src/flash-controller/soc/flash_controller.vhd",
    "tests/vhdl/flash_controller_addr_tb.vhd",
)
# Mapa que cabe em cada largura, para o config_pkg que confere os
# literais.
COMPACT = {
    24: ("001000", "008000", "008000", "800000"),
    14: ("0400", "1000", "1000", "4000"),
}
REGIONS = ("INSTR_BASE", "INSTR_END", "DATA_BASE", "DATA_END")


def _config(width: int) -> str:
    """Devolva o config_pkg com o endereço de width bits."""
    text, count = re.subn(
        r"(constant ADDR_BITS\s*:\s*natural\s*:= )[^;]+;",
        rf"\g<1>{width};",
        CONFIG.read_text(encoding="utf-8"),
    )
    check(count == 1, "ADDR_BITS not found")
    for name, value in zip(REGIONS, COMPACT[width], strict=True):
        text, count = re.subn(
            rf"(constant {name}\s*:\s*map_addr_st := \w+\(unsigned'\(x\")"
            r"[0-9A-F]+",
            rf"\g<1>{value}",
            text,
        )
        check(count == 1, f"{name} not found")
    return text


def _simulate(width: int) -> None:
    """Rode o testbench com o config_pkg de width bits."""
    ghdl = shutil.which("ghdl")
    check(ghdl is not None, "ghdl not found")
    with tempfile.TemporaryDirectory() as work:
        config = Path(work) / "config_pkg.vhd"
        config.write_text(_config(width), encoding="utf-8")
        flags = ["--std=08", f"--workdir={work}"]
        files = [
            str(ROOT / "src/common/src/utils_pkg.vhd"),
            str(config),
            *(str(ROOT / source) for source in SOURCES),
        ]
        top = "flash_controller_addr_tb"
        for command in (
            [str(ghdl), "-a", *flags, *files],
            [str(ghdl), "--elab-run", *flags, top],
        ):
            done = subprocess.run(
                command, capture_output=True, text=True, check=False
            )
            check(done.returncode == 0, done.stdout + done.stderr)


@cocotb.test()
async def test_command_above_the_address_width(
    dut: FlashControllerDut,
) -> None:
    """Cheque que o endereço acima da largura é recusado."""
    del dut
    for width in COMPACT:
        _simulate(width)

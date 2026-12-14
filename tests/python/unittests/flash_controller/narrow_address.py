"""Controlador de FLASH com o endereço físico de 24 bits.

O config_pkg padrão é copiado com ADDR_BITS igual a 24 e o testbench em
VHDL é simulado com o GHDL, porque a largura é uma constante do pacote.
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
# Mapa que cabe nos 24 bits, para o config_pkg que confere os literais.
COMPACT = (
    ("INSTR_BASE", "001000"),
    ("INSTR_END", "008000"),
    ("DATA_BASE", "008000"),
    ("DATA_END", "800000"),
)


@cocotb.test()
async def test_command_above_the_address_width(
    dut: FlashControllerDut,
) -> None:
    """Cheque que o endereço acima de 24 bits é recusado, não cortado."""
    del dut
    ghdl = shutil.which("ghdl")
    check(ghdl is not None, "ghdl not found")
    text, count = re.subn(
        r"(constant ADDR_BITS\s*:\s*natural\s*:= )[^;]+;",
        r"\g<1>24;",
        CONFIG.read_text(encoding="utf-8"),
    )
    check(count == 1, "ADDR_BITS not found")
    for name, value in COMPACT:
        text, count = re.subn(
            rf"(constant {name}\s*:\s*map_addr_st := \w+\(unsigned'\(x\")"
            r"[0-9A-F]+",
            rf"\g<1>{value}",
            text,
        )
        check(count == 1, f"{name} not found")
    with tempfile.TemporaryDirectory() as work:
        config = Path(work) / "config_pkg.vhd"
        config.write_text(text, encoding="utf-8")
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

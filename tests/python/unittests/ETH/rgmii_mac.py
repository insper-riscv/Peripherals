"""MAC com RGMII a 10, 100 e 1000 Mbit/s."""

import struct

import cocotb
from cocotb.triggers import Timer

from tests.python.unittests.checks import check_equal, check_true
from tests.python.unittests.dut import Dut
from tests.python.unittests.ETH import driver, rgmii_driver
from tests.python.unittests.ETH import registers as reg
from tests.python.unittests.ETH.frames_rx import make_frame
from tests.python.unittests.ETH.model import MIN_PAYLOAD, fcs
from tests.python.unittests.ETH.phy_mdio import MdioPhy
from tests.python.unittests.ETH.rgmii_phy import (
    GAP_BYTES,
    GAP_NIBBLES,
    RgmiiPhy,
    wire_bytes,
)
from tests.python.utils import bus
from tests.python.utils.rng import seeded

PHY_ADDRESS = 16
SPEEDS = (1000, 100, 10)
LENGTHS = {1000: (60, 61, 300, 1514), 100: (60, 77, 300), 10: (60, 90)}
POLL_WAIT_NS = 250_000
READ_ATTEMPTS = 5
HOST_MAC = bytes((0x02, 0xAA, 0xBB, 0xCC, 0xDD, 0xEE))
HOST_IP = bytes((192, 168, 1, 10))
BOARD_IP = bytes((192, 168, 1, 50))
ICMP_ECHO_REQUEST = 8
ICMP_ECHO_REPLY = 0
ETHERTYPE_IPV4 = bytes((0x08, 0x00))
IPV4_HEADER = 20
ICMP_HEADER = 8
CHECKSUM_FOLD = 0xFFFF
TTL = 64
PROTOCOL_ICMP = 1
ADDRESS_BYTES = 6
TYPE_END = 14
ICMP_START = TYPE_END + IPV4_HEADER
SRC_START = ADDRESS_BYTES
TYPE_START = 2 * ADDRESS_BYTES


def padded(frame: bytes) -> bytes:
    """Completa um quadro com zeros até o tamanho mínimo, como o MAC.

    Parameters
    ----------
    frame : bytes
        Quadro sem FCS.

    Returns
    -------
    bytes
        O quadro de ao menos 60 bytes.
    """
    return frame + bytes(max(0, MIN_PAYLOAD - len(frame)))


def internet_checksum(data: bytes) -> int:
    """Calcula a soma de verificação da RFC 1071.

    Parameters
    ----------
    data : bytes
        Bytes a somar; quantidade ímpar recebe um zero no fim.

    Returns
    -------
    int
        O complemento de um da soma das palavras de 16 bits.
    """
    if len(data) % 2:
        data += b"\x00"
    total = sum(struct.unpack(f">{len(data) // 2}H", data))
    while total >> 16:
        total = (total & CHECKSUM_FOLD) + (total >> 16)
    return ~total & CHECKSUM_FOLD


async def transmit_all(dut: Dut, phy: RgmiiPhy, speed: int) -> None:
    """Envia quadros de vários tamanhos e os compara nos pinos.

    Parameters
    ----------
    dut : Dut
        Dispositivo sob teste.
    phy : RgmiiPhy
        O modelo de PHY.
    speed : int
        Velocidade do enlace em Mbit/s.
    """
    for index, length in enumerate(LENGTHS[speed]):
        frame = seeded(length + speed).randbytes(length)
        await driver.send_frame(dut, frame)
        await driver.wait_status(dut, reg.STATUS_TX_BUSY, 0)
        check_equal(len(phy.tx.frames), index + 1)
        want = padded(frame)
        check_equal(phy.decode(index), want + fcs(want))
    minimum = GAP_BYTES if speed == 1000 else GAP_NIBBLES
    check_true(
        all(gap >= minimum for gap in phy.tx.gaps), f"gaps {phy.tx.gaps}"
    )
    check_equal(await bus.read(dut, reg.CNT_TX), len(LENGTHS[speed]))


async def receive_all(dut: Dut, phy: RgmiiPhy, speed: int) -> None:
    """Envia quadros do PHY e os lê de volta.

    Parameters
    ----------
    dut : Dut
        Dispositivo sob teste.
    phy : RgmiiPhy
        O modelo de PHY.
    speed : int
        Velocidade do enlace em Mbit/s.
    """
    for index, length in enumerate(LENGTHS[speed]):
        frame = make_frame(driver.MAC_ADDRESS, length, index + speed)
        phy.send(wire_bytes(frame))
        await driver.wait_status(dut, reg.STATUS_RX_READY, reg.STATUS_RX_READY)
        check_equal(await bus.read(dut, reg.RX_LEN), length)
        check_equal(await driver.read_frame(dut), frame)
        await bus.cycles(dut, 4)
    check_equal(await bus.read(dut, reg.CNT_RX), len(LENGTHS[speed]))


@cocotb.test()
async def test_reset_values(dut: Dut) -> None:
    """Após o reset SPEED é automático e informa 1000 Mbit/s."""
    await rgmii_driver.start(dut)
    word = await bus.read(dut, reg.SPEED)
    check_equal(word & reg.SPEED_MODE_MASK, reg.SPEED_MODE_AUTO)
    check_equal(await rgmii_driver.active_speed_code(dut), 2)
    for mode in (reg.SPEED_MODE_10, reg.SPEED_MODE_100, reg.SPEED_MODE_1000):
        await bus.write(dut, reg.SPEED, mode)
        check_equal(await bus.read(dut, reg.SPEED) & reg.SPEED_MODE_MASK, mode)
        check_equal(await rgmii_driver.active_speed_code(dut), mode - 1)


async def speed_case(dut: Dut, speed: int, *, mac_delays_txc: bool) -> None:
    """Executa transmissão e recepção em uma velocidade forçada.

    Parameters
    ----------
    dut : Dut
        Dispositivo sob teste.
    speed : int
        Velocidade do enlace em Mbit/s.
    mac_delays_txc : bool
        O MAC desloca o relógio TXC de 90 graus.
    """
    phy = await rgmii_driver.start(dut, speed, mac_delays_txc=mac_delays_txc)
    await driver.configure(dut)
    await rgmii_driver.force_speed(dut, speed)
    await transmit_all(dut, phy, speed)
    await receive_all(dut, phy, speed)


@cocotb.test()
async def test_speed_1000(dut: Dut) -> None:
    """Quadros nos dois sentidos a 1000 Mbit/s."""
    await speed_case(dut, 1000, mac_delays_txc=True)


@cocotb.test()
async def test_speed_100(dut: Dut) -> None:
    """Quadros nos dois sentidos a 100 Mbit/s."""
    await speed_case(dut, 100, mac_delays_txc=True)


@cocotb.test()
async def test_speed_10(dut: Dut) -> None:
    """Quadros nos dois sentidos a 10 Mbit/s."""
    await speed_case(dut, 10, mac_delays_txc=True)


async def errors_case(dut: Dut, speed: int) -> None:
    """Recebe um quadro com FCS ruim e um quadro com RX_ER.

    Parameters
    ----------
    dut : Dut
        Dispositivo sob teste.
    speed : int
        Velocidade do enlace em Mbit/s.
    """
    phy = await rgmii_driver.start(dut, speed)
    await driver.configure(dut)
    await rgmii_driver.force_speed(dut, speed)
    frame = make_frame(driver.MAC_ADDRESS, 90, speed)
    phy.fall_noise = speed != 1000
    phy.send(wire_bytes(frame, bad_fcs=True))
    phy.send(wire_bytes(frame), error_at=40)
    await phy.drain()
    await Timer(2000, unit="ns")
    check_equal(await bus.read(dut, reg.CNT_CRC), 1)
    check_equal(await bus.read(dut, reg.CNT_PHY), 1)
    check_equal(await bus.read(dut, reg.CNT_RX), 0)


@cocotb.test()
async def test_errors_1000(dut: Dut) -> None:
    """Um FCS ruim e RX_ER são contados a 1000 Mbit/s."""
    await errors_case(dut, 1000)


@cocotb.test()
async def test_errors_100(dut: Dut) -> None:
    """Um FCS ruim e RX_ER são contados a 100 Mbit/s."""
    await errors_case(dut, 100)


def phy_status(speed_code: int, *, link: bool, resolved: bool = True) -> int:
    """Monta o valor do registrador de status do PHY.

    Parameters
    ----------
    speed_code : int
        0 para 10, 1 para 100 e 2 para 1000 Mbit/s.
    link : bool
        O enlace está ativo.
    resolved : bool
        Velocidade e duplex estão resolvidos.

    Returns
    -------
    int
        O valor do registrador, com full duplex ligado.
    """
    value = (speed_code << reg.PHY_STATUS_SPEED_SHIFT) | reg.PHY_STATUS_DUPLEX
    if link:
        value |= reg.PHY_STATUS_LINK
    if resolved:
        value |= reg.PHY_STATUS_RESOLVED
    return value


@cocotb.test()
async def test_automatic_speed(dut: Dut) -> None:
    """A velocidade segue o status do PHY lido por MDIO."""
    await rgmii_driver.start(dut)
    regs = {reg.PHY_STATUS_REG: phy_status(1, link=True), 2: 0x0141}
    mdio = MdioPhy(dut, PHY_ADDRESS, regs)
    await Timer(POLL_WAIT_NS, unit="ns")
    check_equal(await rgmii_driver.active_speed_code(dut), 1)
    word = await bus.read(dut, reg.SPEED)
    check_equal(
        word & (reg.SPEED_LINK | reg.SPEED_FULL_DUPLEX | reg.SPEED_RESOLVED),
        reg.SPEED_LINK | reg.SPEED_FULL_DUPLEX | reg.SPEED_RESOLVED,
    )
    check_true(
        all(
            frame == (2, PHY_ADDRESS, reg.PHY_STATUS_REG)
            for frame in mdio.frames
        ),
        f"frames {mdio.frames}",
    )
    regs[reg.PHY_STATUS_REG] = phy_status(0, link=True)
    await Timer(POLL_WAIT_NS, unit="ns")
    check_equal(await rgmii_driver.active_speed_code(dut), 0)
    regs[reg.PHY_STATUS_REG] = phy_status(2, link=False)
    await Timer(POLL_WAIT_NS, unit="ns")
    check_equal(await rgmii_driver.active_speed_code(dut), 0)
    check_equal(await bus.read(dut, reg.SPEED) & reg.SPEED_LINK, 0)
    regs[reg.PHY_STATUS_REG] = phy_status(2, link=True)
    await Timer(POLL_WAIT_NS, unit="ns")
    check_equal(await rgmii_driver.active_speed_code(dut), 2)
    await bus.write(dut, reg.SPEED, reg.SPEED_MODE_100)
    check_equal(await rgmii_driver.active_speed_code(dut), 1)


@cocotb.test()
async def test_mdio_next_to_the_poll(dut: Dut) -> None:
    """A leitura do programa é correta entre as de velocidade."""
    await rgmii_driver.start(dut)
    regs = {reg.PHY_STATUS_REG: phy_status(2, link=True), 2: 0x0141, 3: 0x0C2D}
    MdioPhy(dut, PHY_ADDRESS, regs)
    await Timer(POLL_WAIT_NS, unit="ns")
    check_equal(await bus.read(dut, reg.IRQ_STATUS) & reg.IRQ_MDIO_DONE, 0)
    for register in (2, 3, 2, 3):
        check_equal(await read_phy(dut, register), regs[register])
        check_equal(await bus.read(dut, reg.STATUS) & reg.STATUS_MDIO_NOACK, 0)
        await Timer(30_000, unit="ns")
    check_equal(await rgmii_driver.active_speed_code(dut), 2)


async def read_phy(dut: Dut, register: int) -> int:
    """Lê um registrador do PHY por MDIO com novas tentativas.

    Um comando escrito enquanto a consulta de velocidade ocupa o mestre
    é ignorado, como um escrito com o mestre ocupado; assim o programa
    confere a interrupção de fim e repete o comando.

    Parameters
    ----------
    dut : Dut
        Dispositivo sob teste.
    register : int
        Registrador do PHY.

    Returns
    -------
    int
        O valor lido.

    Raises
    ------
    TimeoutError
        Se a leitura nunca terminar.
    """
    for _ in range(READ_ATTEMPTS):
        await driver.wait_status(dut, reg.STATUS_MDIO_BUSY, 0)
        await bus.write(dut, reg.IRQ_STATUS, reg.IRQ_MDIO_DONE)
        await bus.write(dut, reg.MDIO_CMD, (PHY_ADDRESS << 5) | register)
        await bus.cycles(dut, 4)
        await driver.wait_status(dut, reg.STATUS_MDIO_BUSY, 0)
        if await bus.read(dut, reg.IRQ_STATUS) & reg.IRQ_MDIO_DONE:
            return await bus.read(dut, reg.MDIO_DATA)
    message = f"MDIO read of register {register} never completed"
    raise TimeoutError(message)


def echo_request() -> bytes:
    """Monta um pedido de eco ICMP para a placa.

    Returns
    -------
    bytes
        O quadro Ethernet, sem FCS.
    """
    icmp = struct.pack(">BBHHH", ICMP_ECHO_REQUEST, 0, 0, 0x1234, 1)
    icmp += bytes(range(32))
    icmp = icmp[:2] + struct.pack(">H", internet_checksum(icmp)) + icmp[4:]
    total = IPV4_HEADER + len(icmp)
    ip = struct.pack(
        ">BBHHHBBH4s4s",
        0x45,
        0,
        total,
        0x4242,
        0,
        TTL,
        PROTOCOL_ICMP,
        0,
        HOST_IP,
        BOARD_IP,
    )
    ip = ip[:10] + struct.pack(">H", internet_checksum(ip)) + ip[12:]
    head = driver.MAC_ADDRESS + HOST_MAC + ETHERTYPE_IPV4
    return head + ip + icmp


def echo_reply(request: bytes) -> bytes:
    """Responde a um pedido de eco como uma pilha de rede faz.

    Parameters
    ----------
    request : bytes
        O quadro do pedido, sem FCS.

    Returns
    -------
    bytes
        O quadro da resposta, sem FCS.
    """
    dst, src, kind = (
        request[:ADDRESS_BYTES],
        request[SRC_START:TYPE_START],
        request[TYPE_START:TYPE_END],
    )
    head = src + dst + kind
    ip = bytearray(request[TYPE_END:ICMP_START])
    ip[12:16], ip[16:20] = request[30:34], request[26:30]
    ip[10:12] = b"\x00\x00"
    ip[10:12] = struct.pack(">H", internet_checksum(bytes(ip)))
    icmp = bytearray(request[ICMP_START:])
    icmp[0] = ICMP_ECHO_REPLY
    icmp[2:4] = b"\x00\x00"
    icmp[2:4] = struct.pack(">H", internet_checksum(bytes(icmp)))
    return head + bytes(ip) + bytes(icmp)


@cocotb.test()
async def test_ping(dut: Dut) -> None:
    """Um programa responde a um pedido de eco a 1000 Mbit/s."""
    phy = await rgmii_driver.start(dut, 1000)
    await driver.configure(dut)
    await rgmii_driver.force_speed(dut, 1000)
    request = echo_request()
    phy.send(wire_bytes(request))
    await driver.wait_status(dut, reg.STATUS_RX_READY, reg.STATUS_RX_READY)
    received = await driver.read_frame(dut)
    check_equal(received, request)
    reply = echo_reply(received)
    await driver.send_frame(dut, reply)
    await driver.wait_status(dut, reg.STATUS_TX_BUSY, 0)
    check_equal(len(phy.tx.frames), 1)
    wire = phy.decode(0)
    check_equal(wire, padded(reply) + fcs(padded(reply)))
    check_equal(internet_checksum(wire[TYPE_END:ICMP_START]), 0)
    check_equal(internet_checksum(wire[ICMP_START:-4]), 0)
    check_equal(wire[TYPE_END + IPV4_HEADER], ICMP_ECHO_REPLY)
    check_equal(wire[:ADDRESS_BYTES], HOST_MAC)

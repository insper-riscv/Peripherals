"""Pacotes dos dois protocolos e a leitura deles de um fluxo."""

NULL_ALIGN = 0x80
LENGTH_MASK = 0x1F
IDLE_NTRACE = 0xFF
MSEO_END = 0b11
SYNC_NULLS = 31  # Sem tempo e sem srcID


def etrace_packet(body: bytes, source: int | None = None) -> bytes:
    """Envelope um pacote da E-Trace, com srcID de um byte ou sem."""
    header = bytes([len(body)])
    identity = b"" if source is None else bytes([source])
    return header + identity + body


def ntrace_message(length: int, seed: int) -> bytes:
    """Monte uma mensagem da N-Trace de length bytes."""
    body = bytes(((seed + i) & 0x3F) << 2 for i in range(length - 1))
    return body + bytes([((seed & 0x3F) << 2) | MSEO_END])


def payload(length: int, seed: int) -> bytes:
    """Carga de length bytes, nenhum com os 5 bits baixos em zero."""
    return bytes(((seed + i) % 31) + 1 for i in range(length))


def split_etrace(
    data: bytes, source_bytes: int = 0
) -> list[tuple[int, bytes]]:
    """Devolva os pacotes (tamanho, bytes) sem os nulos."""
    found: list[tuple[int, bytes]] = []
    index = 0
    while index < len(data):
        length = data[index] & LENGTH_MASK
        if not length:
            index += 1
            continue
        size = 1 + source_bytes + length
        if index + size <= len(data):
            end = index + size
            found.append((index, data[index:end]))
        index += size
    return found


def etrace_packets(data: bytes, source_bytes: int = 0) -> list[bytes]:
    """Devolva os pacotes de um fluxo, sem os nulos."""
    return [packet for _, packet in split_etrace(data, source_bytes)]


def has_sync(data: bytes, before: int) -> bool:
    """Diz se há uma sequência de sincronização antes do índice."""
    expected = bytes(SYNC_NULLS) + bytes([NULL_ALIGN])
    return data[:before].endswith(expected)

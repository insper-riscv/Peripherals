"""Endereços dos registradores do controlador de FLASH nos testes."""

CMD, ADDR, STATUS, BUF_PTR, BUF_DATA, IRQ_ENABLE, IRQ_STATUS = range(7)
RESERVED = (7,)
IRQ_DONE, IRQ_REFUSED = 1, 2

# Códigos de comando do chip, escritos em CMD.
WREN, ERASE, PROGRAM, PROTECT, UNPROTECT = 1, 2, 3, 4, 5

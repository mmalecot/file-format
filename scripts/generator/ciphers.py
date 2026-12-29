"""Ciphers that the standard library lacks. They are only meant for the fixtures."""


def multiply(first: int, second: int) -> int:
    """Multiplies two elements of the field of AES."""
    product = 0
    while second:
        product ^= first * (second & 1)
        first = first << 1 ^ (first >> 7) * 0x11B
        second >>= 1
    return product


def substitution() -> bytes:
    """Returns the substitution box of AES."""
    box = bytearray()
    for value in range(256):
        inverse = next((other for other in range(256) if multiply(value, other) == 1), 0)
        mixed = 0x63
        for shift in range(5):
            mixed ^= (inverse << shift | inverse >> (8 - shift)) & 0xFF
        box.append(mixed)
    return bytes(box)


BOX = substitution()


def aes_encrypt(key: bytes, block: bytes) -> bytes:
    """Encrypts a block of 16 bytes with AES, for keys of 16, 24 or 32 bytes."""
    words = [key[at : at + 4] for at in range(0, len(key), 4)]
    length, rounds, constant = len(words), len(words) + 6, 1
    for index in range(length, 4 * (rounds + 1)):
        word = words[-1]
        if index % length == 0:
            word = bytes(BOX[byte] for byte in word[1:] + word[:1])
            word = bytes([word[0] ^ constant]) + word[1:]
            constant = multiply(constant, 2)
        elif length > 6 and index % length == 4:
            word = bytes(BOX[byte] for byte in word)
        words.append(bytes(a ^ b for a, b in zip(words[-length], word, strict=True)))

    def add_key(state: bytes, index: int) -> bytes:
        round_key = b"".join(words[4 * index : 4 * index + 4])
        return bytes(a ^ b for a, b in zip(state, round_key, strict=True))

    state = add_key(block, 0)
    for index in range(1, rounds + 1):
        # Substitutes the bytes and shifts the rows
        state = bytes(BOX[state[(at + 4 * (at % 4)) % 16]] for at in range(16))
        if index < rounds:
            mixed = b""
            for column in (state[at : at + 4] for at in range(0, 16, 4)):
                for row in range(4):
                    a, b, c, d = (column[(row + offset) % 4] for offset in range(4))
                    mixed += bytes([multiply(a, 2) ^ multiply(b, 3) ^ c ^ d])
            state = mixed
        state = add_key(state, index)
    return state

"""LZ-tömörítés a TVC-s kicsomagolóhoz (unlz)"""
# 0nnnnnnn: n+1 nyers bájt ; 1LLLLooo oooooooo [ext]: másolás (távolság o+1 <= 2048),
# hossz LLLL+3 (3..17), LLLL=15: 18+ext (18..273)
def lz_encode(data, maxoff=2048):
    from collections import defaultdict
    n = len(data); i = 0; out = bytearray(); lit = bytearray()
    chains = defaultdict(list)
    def flush():
        nonlocal lit
        while lit:
            ch = lit[:128]; lit = lit[128:]
            out.append(len(ch) - 1); out.extend(ch)
    def add(p):
        if p + 3 <= n:
            chains[bytes(data[p:p + 3])].append(p)
    def best_at(i):
        best = (0, 0)
        if i + 3 > n:
            return best
        for p in reversed(chains.get(bytes(data[i:i + 3]), [])):
            if i - p > maxoff:
                break
            l = 0
            while i + l < n and data[p + l] == data[i + l] and l < 273:
                l += 1
            if l > best[0]:
                best = (l, i - p)
                if l == 273:
                    break
        return best
    while i < n:
        l, off = best_at(i)
        if l >= 3:
            l2, _ = best_at(i + 1) if l < 20 else (0, 0)
            if l2 > l + 1:
                lit.append(data[i]); add(i); i += 1
                continue
            flush()
            o = off - 1
            if l <= 17:
                out += bytes([0x80 | ((l - 3) << 3) | (o >> 8), o & 0xFF])
            else:
                out += bytes([0x80 | (15 << 3) | (o >> 8), o & 0xFF, l - 18])
            for k in range(l):
                add(i + k)
            i += l
        else:
            lit.append(data[i]); add(i); i += 1
    flush()
    return out

def lz_decode(src, n):
    out = bytearray(); i = 0
    while len(out) < n:
        t = src[i]; i += 1
        if t < 128:
            out += src[i:i + t + 1]; i += t + 1
        else:
            o = ((t & 7) << 8 | src[i]) + 1; i += 1
            l = (t >> 3) & 15
            if l == 15:
                l = 18 + src[i]; i += 1
            else:
                l += 3
            for k in range(l):
                out.append(out[-o])
    return out


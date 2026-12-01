# SPDX-License-Identifier: Apache-2.0
# cocotb tests for the GPS-style C/A code generator (tt_um_adarsh_gnss_ca).
#
# PHASE and REF_OCTAL come from the GPS interface specification
# (IS-GPS-200, code phase assignments table).

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, FallingEdge

# G2 phase-select stage pairs for PRN 1..32
PHASE = {1: (2, 6), 2: (3, 7), 3: (4, 8), 4: (5, 9), 5: (1, 9), 6: (2, 10), 7: (1, 8), 8: (2, 9), 9: (3, 10), 10: (2, 3), 11: (3, 4), 12: (5, 6), 13: (6, 7), 14: (7, 8), 15: (8, 9), 16: (9, 10), 17: (1, 4), 18: (2, 5), 19: (3, 6), 20: (4, 7), 21: (5, 8), 22: (6, 9), 23: (1, 3), 24: (4, 6), 25: (5, 7), 26: (6, 8), 27: (7, 9), 28: (8, 10), 29: (1, 6), 30: (2, 7), 31: (3, 8), 32: (4, 9)}

# First 10 chips of each PRN, octal (first digit = first chip)
REF_OCTAL = {1: '1440', 2: '1620', 3: '1710', 4: '1744', 5: '1133', 6: '1455', 7: '1131', 8: '1454', 9: '1626', 10: '1504', 11: '1642', 12: '1750', 13: '1764', 14: '1772', 15: '1775', 16: '1776', 17: '1156', 18: '1467', 19: '1633', 20: '1715', 21: '1746', 22: '1763', 23: '1063', 24: '1706', 25: '1743', 26: '1761', 27: '1770', 28: '1774', 29: '1127', 30: '1453', 31: '1625', 32: '1712'}


def ca_code(prn, n=1023):
    """Golden model: GPS C/A code, chip by chip."""
    g1 = [1] * 10
    g2 = [1] * 10
    a, b = PHASE[prn]
    out = []
    for _ in range(n):
        out.append(g1[9] ^ g2[a - 1] ^ g2[b - 1])
        f1 = g1[2] ^ g1[9]
        f2 = g2[1] ^ g2[2] ^ g2[5] ^ g2[7] ^ g2[8] ^ g2[9]
        g1 = [f1] + g1[:9]
        g2 = [f2] + g2[:9]
    return out


def pack(prn, data=0, rate=0):
    """Build ui_in: PRN-1 in [4:0], DATA in [5], RATE in [7:6]."""
    return ((rate & 3) << 6) | ((data & 1) << 5) | ((prn - 1) & 31)


async def start(dut):
    cocotb.start_soon(Clock(dut.clk, 100, unit="ns").start())


async def reset(dut, prn=1, data=0, rate=0):
    """Reset with the given settings. On return the outputs show chip 0."""
    dut.ena.value = 1
    dut.uio_in.value = 0
    dut.ui_in.value = pack(prn, data, rate)
    dut.rst_n.value = 0
    await ClockCycles(dut.clk, 5)
    await FallingEdge(dut.clk)
    dut.rst_n.value = 1


async def grab(dut, n):
    """Sample uo_out now and at each following falling edge, n samples."""
    out = []
    for _ in range(n):
        out.append(int(dut.uo_out.value))
        await FallingEdge(dut.clk)
    return out


def bit(v, i):
    return (v >> i) & 1


@cocotb.test()
async def test_reset_and_idle_pins(dut):
    dut._log.info("After reset: chip 0 of PRN 1, unused pins quiet")
    await start(dut)
    await reset(dut, prn=1)
    s = await grab(dut, 50)
    code = ca_code(1, 50)
    for j, v in enumerate(s):
        assert bit(v, 0) == code[j], f"chip {j}"
        assert bit(v, 7) == 0, "uo[7] must be 0"
        assert int(dut.uio_oe.value) == 0, "uio_oe must be 0"
        assert int(dut.uio_out.value) == 0, "uio_out must be 0"
    assert bit(s[0], 3) == 1, "EPOCH must be high on chip 0"
    assert bit(s[1], 3) == 0, "EPOCH must be low on chip 1"


@cocotb.test()
async def test_known_first_10_chips(dut):
    dut._log.info("First 10 chips of all 32 PRNs vs the published table")
    await start(dut)
    for prn in range(1, 33):
        await reset(dut, prn=prn)
        s = await grab(dut, 10)
        chips = "".join(str(bit(v, 0)) for v in s)
        octal = format(int(chips, 2), "o").zfill(4)
        assert octal == REF_OCTAL[prn], f"PRN {prn}: got {octal}, expected {REF_OCTAL[prn]}"


@cocotb.test()
async def test_full_code_all_prns(dut):
    dut._log.info("Full 1023-chip code of all 32 PRNs vs the golden model")
    await start(dut)
    for prn in range(1, 33):
        await reset(dut, prn=prn)
        s = await grab(dut, 1023)
        code = ca_code(prn)
        got = [bit(v, 0) for v in s]
        assert got == code, f"PRN {prn}: code mismatch"
        assert sum(got) == sum(code), f"PRN {prn}: ones count"
        for v in s:
            assert bit(v, 4) ^ bit(v, 5) == bit(v, 0), "CODE must equal G1_OUT xor G2_OUT"


@cocotb.test()
async def test_epoch_and_repeat(dut):
    dut._log.info("EPOCH pulses every 1023 chips, EPOCH_TOGGLE flips, code repeats")
    await start(dut)
    for prn in (1, 19, 32):
        await reset(dut, prn=prn)
        s = await grab(dut, 3 * 1023 + 5)
        code = ca_code(prn)
        for j, v in enumerate(s):
            assert bit(v, 3) == (1 if j % 1023 == 0 else 0), f"PRN {prn} EPOCH at {j}"
            assert bit(v, 6) == (j // 1023) % 2, f"PRN {prn} EPOCH_TOGGLE at {j}"
            assert bit(v, 0) == code[j % 1023], f"PRN {prn} repeat at {j}"


@cocotb.test()
async def test_prn_change_waits_for_epoch(dut):
    dut._log.info("A PRN change mid-code only takes effect at the next epoch")
    await start(dut)
    await reset(dut, prn=1)
    first = await grab(dut, 100)
    dut.ui_in.value = pack(2)
    rest = await grab(dut, 2 * 1023 - 100)
    s = first + rest
    c1, c2 = ca_code(1), ca_code(2)
    for j, v in enumerate(s):
        expect = c1[j] if j < 1023 else c2[j - 1023]
        assert bit(v, 0) == expect, f"chip {j}"


@cocotb.test()
async def test_data_spreading(dut):
    dut._log.info("SPREAD = CODE xor DATA, DATA sampled at the epoch boundary")
    await start(dut)
    await reset(dut, prn=7, data=0)
    first = await grab(dut, 50)
    dut.ui_in.value = pack(7, data=1)
    rest = await grab(dut, 2 * 1023 - 50)
    s = first + rest
    code = ca_code(7)
    for j, v in enumerate(s):
        data = 0 if j < 1023 else 1
        assert bit(v, 0) == code[j % 1023], f"CODE at {j}"
        assert bit(v, 1) == code[j % 1023] ^ data, f"SPREAD at {j}"


@cocotb.test()
async def test_chip_rates(dut):
    dut._log.info("CHIP_TICK spacing and code timing for the four rates")
    await start(dut)
    for rate, div in enumerate((1, 10, 100, 1000)):
        await reset(dut, prn=3, rate=rate)
        nchips = 6
        s = await grab(dut, nchips * div)
        code = ca_code(3, nchips)
        for j, v in enumerate(s):
            assert bit(v, 2) == (1 if j % div == div - 1 else 0), f"rate {rate}: CHIP_TICK at {j}"
            assert bit(v, 0) == code[j // div], f"rate {rate}: CODE at {j}"
            assert bit(v, 3) == (1 if j < div else 0), f"rate {rate}: EPOCH at {j}"


@cocotb.test()
async def test_reset_restarts_code(dut):
    dut._log.info("A reset in the middle of the code restarts at chip 0")
    await start(dut)
    await reset(dut, prn=11)
    await grab(dut, 300)
    await reset(dut, prn=11)
    s = await grab(dut, 40)
    code = ca_code(11, 40)
    assert [bit(v, 0) for v in s] == code
    assert bit(s[0], 3) == 1

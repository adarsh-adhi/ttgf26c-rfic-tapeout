## How it works

This design is a digital generator for the GPS-style C/A (Gold) spreading code. Every GPS satellite transmits its own 1023-chip code, called its PRN code, and a receiver identifies a satellite by knowing that code.

The code comes from two 10-bit shift registers, G1 and G2, each with XOR feedback (G1 taps 3 and 10, G2 taps 2, 3, 6, 8, 9 and 10). The satellite number selects two stages of G2 to XOR together, and that result is XORed with the output of G1 to give one chip of the code. Both registers start from all ones, so the code repeats every 1023 chips.

A rate divider sets the chip rate from the input clock (1, 10, 100 or 1000 clock cycles per chip), and a chip counter marks the start of each 1023-chip code (the epoch). The settings (satellite number, data bit and rate) are copied from the input pins at reset and at the start of every epoch, so changing them never disturbs a code in progress. The data bit is XORed with the code to produce a spread-spectrum (DSSS) output.

With a 10.23 MHz clock and RATE = 01, the chip rate is 1.023 Mchip/s, as in GPS, and one epoch lasts 1 ms.

| Pin     | Name         | Function                                               |
|---------|--------------|--------------------------------------------------------|
| ui[4:0] | PRN_SEL      | Satellite number minus 1 (0 to 31 selects PRN 1 to 32) |
| ui[5]   | DATA         | Data bit to spread (sampled at each epoch)             |
| ui[7:6] | RATE         | Clocks per chip: 00 = 1, 01 = 10, 10 = 100, 11 = 1000  |
| uo[0]   | CODE         | C/A code chip                                          |
| uo[1]   | SPREAD       | CODE XOR DATA                                          |
| uo[2]   | CHIP_TICK    | One clock-wide pulse at the end of every chip          |
| uo[3]   | EPOCH        | High during the first chip of every code               |
| uo[4]   | G1_OUT       | Raw G1 output (debug)                                  |
| uo[5]   | G2_OUT       | Selected G2 output (debug)                             |
| uo[6]   | EPOCH_TOGGLE | Flips at every epoch                                   |

## How to test

Simulation: the cocotb tests in `test/test.py` check all 32 PRNs over their full 1023 chips against a Python model of the code, check the first 10 chips of each PRN against the published GPS table, and check the epoch pulse, the data spreading, the four chip rates, and reset behaviour. Run them with `make` in the `test` folder.

Hardware test plan (not yet run on silicon):

1. Setup: power the board, apply a clock of 10.23 MHz (any slower clock also works; all timing scales with it), and connect a logic analyzer to uo[0] to uo[3] and uo[6]. Use DIP switches or jumpers on ui[7:0].
2. Reset: hold rst_n low for a few clock cycles with the switches set to PRN 1 (ui[4:0] = 00000), DATA = 0, RATE = 00. Then release reset.
3. Capture: record at least 2050 samples of the pins.
4. Check the code: the first 10 CODE chips of PRN 1 read 1100100000, which is octal 1440 in the GPS table. For PRN 2 (ui[4:0] = 00001) they read octal 1620, and for PRN 3 octal 1710.
5. Check the epoch: EPOCH goes high once every 1023 chips, and EPOCH_TOGGLE flips each time. With RATE = 01 and a 10.23 MHz clock, EPOCH_TOGGLE is a 500 Hz square wave.
6. Check the rate: with RATE = 01, 10 and 11, CHIP_TICK pulses every 10, 100 and 1000 clock cycles.
7. Check the data: set DATA = 1 during an epoch. SPREAD becomes the inverse of CODE from the start of the next epoch.

Expected results: the captured CODE stream matches the Python model of the C/A code for the chosen PRN, repeats every 1023 chips, and has 512 ones per code period.

## External hardware

A logic analyzer (or an oscilloscope for uo[6]) and a clock source. Optional: DIP switches to select the PRN, and an LED on uo[6] to see the epoch toggle at slow chip rates.

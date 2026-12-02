# GPS C/A code generator (Tiny Tapeout GF180MCU, TTGF26c)

A digital generator for the GPS C/A (Gold) spreading code, built for the IEEE RF IC Design Micro-Specialization tape-out track.

Pick any of the 32 satellite numbers (PRN 1 to 32) on five input pins. The chip outputs that satellite's 1023-chip code, an epoch marker, and the code spread with a data bit (direct-sequence spread spectrum). The chip rate is selectable, and at a 10.23 MHz clock with RATE = 01 it is the real GPS rate of 1.023 Mchip/s.

- Design details, pin map and test plan: [docs/info.md](docs/info.md)
- Tests: `cd test && make` (cocotb + Icarus; checks all 32 PRNs against a Python model and the published GPS table)
- Top module: `tt_um_adarsh_gnss_ca`, 1x1 tile, GF180MCU

## Credits

- Design, RTL and verification: Adarsh S
- Independent test run on own laptop (Windows/WSL) and documentation: Naveen S Babu, Amrutha M
- Team members: Adarsh S, Naveen S Babu, Amrutha M
- Mentor: Mumthaz Pookuzhy Ali
- AI assistance: Claude (Anthropic) was used to help write and review the RTL and test bench. The design was checked by simulation against the published GPS C/A code table.

Built from the [Tiny Tapeout GF180MCU template](https://github.com/TinyTapeout/ttgf-verilog-template).

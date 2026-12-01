/*
 * GPS-style C/A (Gold) code generator
 * Copyright (c) 2026 Adarsh S
 * SPDX-License-Identifier: Apache-2.0
 *
 * Inputs : ui_in[4:0] PRN_SEL (PRN number - 1), ui_in[5] DATA, ui_in[7:6] RATE
 * Outputs: uo_out[0] CODE, [1] SPREAD, [2] CHIP_TICK, [3] EPOCH,
 *          [4] G1_OUT, [5] G2_OUT, [6] EPOCH_TOGGLE, [7] 0
 *
 * PRN_SEL, DATA and RATE are sampled at reset and at the start of every epoch
 * (every 1023 chips), so changing them mid-code never glitches the output.
 */

`default_nettype none

module tt_um_adarsh_gnss_ca (
    input  wire [7:0] ui_in,    // Dedicated inputs
    output wire [7:0] uo_out,   // Dedicated outputs
    input  wire [7:0] uio_in,   // IOs: Input path
    output wire [7:0] uio_out,  // IOs: Output path
    output wire [7:0] uio_oe,   // IOs: Enable path (active high: 0=input, 1=output)
    input  wire       ena,      // always 1 when the design is powered, so you can ignore it
    input  wire       clk,      // clock
    input  wire       rst_n     // active low reset
);

  // ---------------------------------------------------------------- settings
  // Sampled at reset and at each epoch boundary.
  reg [4:0] prn_l;    // satellite select (PRN - 1)
  reg data_l;         // data bit to spread
  reg [1:0] rate_l;   // chip rate select

  // ------------------------------------------------------------ chip rate
  // RATE 00: 1 clock per chip, 01: 10, 10: 100, 11: 1000.
  reg [9:0] div_cnt;
  wire [9:0] div_limit = (rate_l == 2'b00) ? 10'd0   :
                         (rate_l == 2'b01) ? 10'd9   :
                         (rate_l == 2'b10) ? 10'd99  : 10'd999;
  wire tick = (div_cnt == div_limit);   // this clock edge ends the current chip

  // ----------------------------------------------------------- code counter
  reg [9:0] chip_cnt;                   // 0 .. 1022
  wire last_chip = (chip_cnt == 10'd1022);

  // ----------------------------------------------------------- the two LFSRs
  // g1[0] is stage 1 ... g1[9] is stage 10 (same for g2).
  reg [9:0] g1;
  reg [9:0] g2;
  wire g1_fb = g1[2] ^ g1[9];                                    // stages 3, 10
  wire g2_fb = g2[1] ^ g2[2] ^ g2[5] ^ g2[7] ^ g2[8] ^ g2[9];    // 2,3,6,8,9,10

  // G2 phase select: which two G2 stages are XORed for this PRN
  // (IS-GPS-200, code phase assignments).
  reg [9:0] g2_mask;
  always @(*) begin
    case (prn_l)
            5'd0 : g2_mask = 10'b0000100010;  // PRN 1  : G2 stages 2 and 6
            5'd1 : g2_mask = 10'b0001000100;  // PRN 2  : G2 stages 3 and 7
            5'd2 : g2_mask = 10'b0010001000;  // PRN 3  : G2 stages 4 and 8
            5'd3 : g2_mask = 10'b0100010000;  // PRN 4  : G2 stages 5 and 9
            5'd4 : g2_mask = 10'b0100000001;  // PRN 5  : G2 stages 1 and 9
            5'd5 : g2_mask = 10'b1000000010;  // PRN 6  : G2 stages 2 and 10
            5'd6 : g2_mask = 10'b0010000001;  // PRN 7  : G2 stages 1 and 8
            5'd7 : g2_mask = 10'b0100000010;  // PRN 8  : G2 stages 2 and 9
            5'd8 : g2_mask = 10'b1000000100;  // PRN 9  : G2 stages 3 and 10
            5'd9 : g2_mask = 10'b0000000110;  // PRN 10 : G2 stages 2 and 3
            5'd10: g2_mask = 10'b0000001100;  // PRN 11 : G2 stages 3 and 4
            5'd11: g2_mask = 10'b0000110000;  // PRN 12 : G2 stages 5 and 6
            5'd12: g2_mask = 10'b0001100000;  // PRN 13 : G2 stages 6 and 7
            5'd13: g2_mask = 10'b0011000000;  // PRN 14 : G2 stages 7 and 8
            5'd14: g2_mask = 10'b0110000000;  // PRN 15 : G2 stages 8 and 9
            5'd15: g2_mask = 10'b1100000000;  // PRN 16 : G2 stages 9 and 10
            5'd16: g2_mask = 10'b0000001001;  // PRN 17 : G2 stages 1 and 4
            5'd17: g2_mask = 10'b0000010010;  // PRN 18 : G2 stages 2 and 5
            5'd18: g2_mask = 10'b0000100100;  // PRN 19 : G2 stages 3 and 6
            5'd19: g2_mask = 10'b0001001000;  // PRN 20 : G2 stages 4 and 7
            5'd20: g2_mask = 10'b0010010000;  // PRN 21 : G2 stages 5 and 8
            5'd21: g2_mask = 10'b0100100000;  // PRN 22 : G2 stages 6 and 9
            5'd22: g2_mask = 10'b0000000101;  // PRN 23 : G2 stages 1 and 3
            5'd23: g2_mask = 10'b0000101000;  // PRN 24 : G2 stages 4 and 6
            5'd24: g2_mask = 10'b0001010000;  // PRN 25 : G2 stages 5 and 7
            5'd25: g2_mask = 10'b0010100000;  // PRN 26 : G2 stages 6 and 8
            5'd26: g2_mask = 10'b0101000000;  // PRN 27 : G2 stages 7 and 9
            5'd27: g2_mask = 10'b1010000000;  // PRN 28 : G2 stages 8 and 10
            5'd28: g2_mask = 10'b0000100001;  // PRN 29 : G2 stages 1 and 6
            5'd29: g2_mask = 10'b0001000010;  // PRN 30 : G2 stages 2 and 7
            5'd30: g2_mask = 10'b0010000100;  // PRN 31 : G2 stages 3 and 8
            5'd31: g2_mask = 10'b0100001000;  // PRN 32 : G2 stages 4 and 9
      default: g2_mask = 10'b0000100010;
    endcase
  end

  wire g2_sel = ^(g2 & g2_mask);       // XOR of the two selected stages
  wire code   = g1[9] ^ g2_sel;        // current chip of the C/A code

  reg epoch_toggle;

  always @(posedge clk) begin
    if (!rst_n) begin
      prn_l        <= ui_in[4:0];
      data_l       <= ui_in[5];
      rate_l       <= ui_in[7:6];
      div_cnt      <= 10'd0;
      chip_cnt     <= 10'd0;
      g1           <= 10'b1111111111;
      g2           <= 10'b1111111111;
      epoch_toggle <= 1'b0;
    end else if (tick) begin
      div_cnt <= 10'd0;
      g1      <= {g1[8:0], g1_fb};
      g2      <= {g2[8:0], g2_fb};
      if (last_chip) begin
        chip_cnt     <= 10'd0;
        epoch_toggle <= ~epoch_toggle;
        prn_l        <= ui_in[4:0];     // new settings take effect with chip 0
        data_l       <= ui_in[5];
        rate_l       <= ui_in[7:6];
      end else begin
        chip_cnt <= chip_cnt + 10'd1;
      end
    end else begin
      div_cnt <= div_cnt + 10'd1;
    end
  end

  // ----------------------------------------------------------------- outputs
  assign uo_out[0] = code;                    // CODE
  assign uo_out[1] = code ^ data_l;           // SPREAD
  assign uo_out[2] = tick;                    // CHIP_TICK
  assign uo_out[3] = (chip_cnt == 10'd0);     // EPOCH (first chip of each code)
  assign uo_out[4] = g1[9];                   // G1_OUT
  assign uo_out[5] = g2_sel;                  // G2_OUT
  assign uo_out[6] = epoch_toggle;            // EPOCH_TOGGLE
  assign uo_out[7] = 1'b0;

  assign uio_out = 8'h00;
  assign uio_oe  = 8'h00;

  wire _unused = &{ena, uio_in, 1'b0};

endmodule

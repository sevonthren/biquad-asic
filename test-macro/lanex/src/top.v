// Tiny mixed-signal top: one flop (digital) drives the analog macro's ctrl pin.
module top (
    input  wire clk,
    input  wire rst_n,
    input  wire d,
    inout  wire ain,
    inout  wire aout
);
    reg ctrl_r;
    always @(posedge clk or negedge rst_n)
        if (!rst_n) ctrl_r <= 1'b0;
        else        ctrl_r <= d;

    dummy_macro u_macro (
        .ain  (ain),
        .aout (aout),
        .ctrl (ctrl_r)
    );
endmodule

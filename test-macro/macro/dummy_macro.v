// Black-box declaration of the hard macro (no contents).
// Power pins only appear when USE_POWER_PINS is defined; in the usual
// OpenLane/LibreLane flow the PDN connects them, not the RTL.
(* blackbox *)
module dummy_macro (
`ifdef USE_POWER_PINS
    inout VDDA,
    inout VSSA,
`endif
    inout ain,
    inout aout,
    input ctrl
);
endmodule

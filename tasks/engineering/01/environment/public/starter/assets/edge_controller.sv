module edge_controller(input logic clk, input logic rst_n, input logic [7:0] load_i, output logic enable_o);
  always_ff @(posedge clk) begin
    if (!rst_n) enable_o <= 1'b0;
    else enable_o <= (load_i < 8'd220);
  end
endmodule

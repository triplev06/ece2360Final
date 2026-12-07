// Ready/valid interface: accept a byte on clk when ready && valid.
module uart_tx #(parameter integer CLKS_PER_BIT = 234)(
    input wire clk, rst,
    input wire [7:0] data,
    input wire valid,
    output wire ready,
    output wire tx
);
    reg [9:0] shift;
    reg [15:0] count;
    reg [3:0] bit_index;
    reg active;
    assign ready = !active;
    assign tx = active ? shift[0] : 1'b1;
    always @(posedge clk) begin
        if (rst) begin shift<=10'h3ff; count<=0; bit_index<=0; active<=0; end
        else if (!active) begin
            if (valid) begin
                shift<={1'b1,data,1'b0}; count<=CLKS_PER_BIT-1;
                bit_index<=0; active<=1;
            end
        end else if (count!=0) count<=count-1'b1;
        else if (bit_index==9) active<=0;
        else begin
            shift<={1'b1,shift[9:1]}; count<=CLKS_PER_BIT-1;
            bit_index<=bit_index+1'b1;
        end
    end
endmodule

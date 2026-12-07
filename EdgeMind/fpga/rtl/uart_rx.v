// 8N1 UART receiver, idle high. Input synchronizer + midpoint sampling.
module uart_rx #(parameter integer CLKS_PER_BIT = 234)(
    input wire clk, rst, rx,
    output reg [7:0] data,
    output reg valid, framing_error
);
    reg rx_meta, rx_sync;
    reg [1:0] state;
    reg [15:0] count;
    reg [2:0] bit_index;
    reg [7:0] shift;
    localparam IDLE=0, START=1, DATA=2, STOP=3;
    always @(posedge clk) begin
        if (rst) begin rx_meta<=1; rx_sync<=1; end
        else begin rx_meta<=rx; rx_sync<=rx_meta; end
    end
    always @(posedge clk) begin
        if (rst) begin
            state<=IDLE; count<=0; bit_index<=0; shift<=0;
            data<=0; valid<=0; framing_error<=0;
        end else begin
            valid<=0; framing_error<=0;
            case (state)
                IDLE: if (!rx_sync) begin count<=CLKS_PER_BIT/2-1; state<=START; end
                START: if (count!=0) count<=count-1'b1;
                    else if (!rx_sync) begin count<=CLKS_PER_BIT-1; bit_index<=0; state<=DATA; end
                    else state<=IDLE;
                DATA: if (count!=0) count<=count-1'b1;
                    else begin
                        shift[bit_index]<=rx_sync; count<=CLKS_PER_BIT-1;
                        if (bit_index==7) state<=STOP;
                        else bit_index<=bit_index+1'b1;
                    end
                STOP: if (count!=0) count<=count-1'b1;
                    else begin
                        if (rx_sync) begin data<=shift; valid<=1; end
                        else framing_error<=1;
                        state<=IDLE;
                    end
                default: state<=IDLE;
            endcase
        end
    end
endmodule

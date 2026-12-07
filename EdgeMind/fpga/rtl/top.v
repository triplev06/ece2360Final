// EdgeMind serial coprocessor. Board pin/reset constraints are a later step.
// Request: A5 5A seq features[0..15] crc8. Response: 5A A5 seq logits[0..31] crc8.
// CRC-8 poly 0x07, init 0, MSB first, no final XOR; covers seq + payload only.
module top #(
    parameter integer CLK_HZ = 27000000,
    parameter integer BAUD = 115200,
    parameter integer CLKS_PER_BIT = (CLK_HZ+BAUD/2)/BAUD,
    parameter integer GAP_CYCLES = CLK_HZ/50 // 20 ms receive timeout
)(
    input wire clk, rst, uart_rx,
    output wire uart_tx
);
    function [7:0] crc8;
        input [7:0] old_crc, byte_in;
        reg [7:0] c;
        integer k;
        begin
            c=old_crc^byte_in;
            for (k=0;k<8;k=k+1) c=c[7] ? ((c<<1)^8'h07) : (c<<1);
            crc8=c;
        end
    endfunction
    wire [7:0] rx_byte;
    wire rx_valid, rx_error;
    wire tx_ready;
    reg [7:0] tx_byte;
    wire tx_valid;
    reg [127:0] features;
    reg core_start;
    wire core_busy, core_done;
    wire [255:0] logits;
    reg [255:0] result;
    reg [7:0] seq, crc;
    reg [4:0] rx_index;
    reg [5:0] tx_index;
    reg [31:0] gap_count;
    reg [3:0] state;
    localparam SYNC1=0, SYNC2=1, SEQ=2, PAYLOAD=3, CHECK=4,
               WAIT_CORE=5, SEND=6, DRAIN=7;
    uart_rx #(.CLKS_PER_BIT(CLKS_PER_BIT)) receiver(
        .clk(clk),.rst(rst),.rx(uart_rx),.data(rx_byte),.valid(rx_valid),.framing_error(rx_error));
    uart_tx #(.CLKS_PER_BIT(CLKS_PER_BIT)) transmitter(
        .clk(clk),.rst(rst),.data(tx_byte),.valid(tx_valid),.ready(tx_ready),.tx(uart_tx));
    inference core(.clk(clk),.rst(rst),.start(core_start),.features(features),
        .busy(core_busy),.done(core_done),.logits(logits));
    assign tx_valid=(state==SEND);
    always @* begin
        tx_byte=0;
        if (tx_index==0) tx_byte=8'h5a;
        else if (tx_index==1) tx_byte=8'ha5;
        else if (tx_index==2) tx_byte=seq;
        else if (tx_index>=3 && tx_index<=34) tx_byte=result[8*(tx_index-3) +: 8];
        else if (tx_index==35) tx_byte=crc;
    end
    always @(posedge clk) begin
        if (rst) begin
            state<=SYNC1; features<=0; core_start<=0; result<=0;
            seq<=0; crc<=0; rx_index<=0; tx_index<=0; gap_count<=0;
        end else begin
            core_start<=0;
            // Discard damaged or incomplete requests; host retries after timeout.
            if (state>=SYNC2 && state<=CHECK &&
                (rx_error || (!rx_valid && gap_count>=GAP_CYCLES-1))) begin
                state<=SYNC1; gap_count<=0;
            end else begin
                if (state>=SYNC2 && state<=CHECK && !rx_valid) gap_count<=gap_count+1'b1;
                else gap_count<=0;
                case (state)
                    SYNC1: if (rx_valid && rx_byte==8'ha5) state<=SYNC2;
                    SYNC2: if (rx_valid) begin
                        if (rx_byte==8'h5a) state<=SEQ;
                        else if (rx_byte!=8'ha5) state<=SYNC1;
                    end
                    SEQ: if (rx_valid) begin
                        seq<=rx_byte; crc<=crc8(0,rx_byte); rx_index<=0; state<=PAYLOAD;
                    end
                    PAYLOAD: if (rx_valid) begin
                        features[8*rx_index +: 8]<=rx_byte; crc<=crc8(crc,rx_byte);
                        if (rx_index==15) state<=CHECK;
                        else rx_index<=rx_index+1'b1;
                    end
                    CHECK: if (rx_valid) begin
                        if (rx_byte==crc && !core_busy) begin core_start<=1; state<=WAIT_CORE; end
                        else state<=SYNC1;
                    end
                    WAIT_CORE: if (core_done) begin result<=logits; crc<=0; tx_index<=0; state<=SEND; end
                    SEND: if (tx_ready) begin
                        if (tx_index>=2 && tx_index<=34) crc<=crc8(crc,tx_byte);
                        if (tx_index==35) state<=DRAIN;
                        else tx_index<=tx_index+1'b1;
                    end
                    DRAIN: if (tx_ready) state<=SYNC1;
                    default: state<=SYNC1;
                endcase
            end
        end
    end
endmodule

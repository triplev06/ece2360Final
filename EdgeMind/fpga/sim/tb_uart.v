`timescale 1ns/1ps
module tb_uart;
    parameter integer NUM_VECTORS=228;
    parameter integer TEST_COUNT=8; // set to 228 for full serial regression
    localparam integer CLKS=234;
    localparam integer BIT_NS=37*CLKS;
    reg clk=0, rst=1, host_tx=1;
    wire host_rx;
    always #18.5 clk=~clk;
    top dut(.clk(clk),.rst(rst),.uart_rx(host_tx),.uart_tx(host_rx));
    reg [127:0] inputs [0:NUM_VECTORS-1];
    reg [31:0] expected [0:NUM_VECTORS*8-1];
    reg [7:0] data, crc, seq;
    reg [255:0] received;
    integer v,j,index;
    function [7:0] crc8;
        input [7:0] old_crc, byte_in;
        reg [7:0] c; integer k;
        begin
            c=old_crc^byte_in;
            for(k=0;k<8;k=k+1) c=c[7]?((c<<1)^8'h07):(c<<1);
            crc8=c;
        end
    endfunction
    task send_byte;
        input [7:0] b; integer k;
        begin
            host_tx=0; #(BIT_NS);
            for(k=0;k<8;k=k+1) begin host_tx=b[k]; #(BIT_NS); end
            host_tx=1; #(BIT_NS);
        end
    endtask
    task receive_byte;
        output [7:0] b; integer k;
        begin
            @(negedge host_rx);
            #(BIT_NS/2);
            if(host_rx!==0) $fatal(1,"Bad start bit");
            for(k=0;k<8;k=k+1) begin #(BIT_NS); b[k]=host_rx; end
            #(BIT_NS);
            if(host_rx!==1) $fatal(1,"Bad stop bit");
        end
    endtask
    task request;
        input [127:0] x; input [7:0] id; input corrupt;
        reg [7:0] c; integer k;
        begin
            send_byte(8'ha5); send_byte(8'h5a); send_byte(id); c=crc8(0,id);
            for(k=0;k<16;k=k+1) begin send_byte(x[8*k +:8]); c=crc8(c,x[8*k +:8]); end
            send_byte(c ^ (corrupt?8'h01:8'h00));
        end
    endtask
    task expect_silence;
        input integer ns;
        begin
            // Monitor throughout the interval, not just at the end.
            fork : silence_check
                begin #(ns); end
                begin @(negedge host_rx); $fatal(1,"Unexpected response to invalid request"); end
            join_any
            disable silence_check;
        end
    endtask
    initial begin
        if(TEST_COUNT<2 || TEST_COUNT>NUM_VECTORS) $fatal(1,"TEST_COUNT out of range");
        $readmemh("vectors/inputs.hex",inputs);
        $readmemh("vectors/expected_logits.hex",expected);
        repeat(5) @(negedge clk); rst=0;
        repeat(5) @(negedge clk);
        if(crc8(0,8'h01)!==8'h07) $fatal(1,"CRC check failed");
        request(inputs[0],8'hf0,1'b1);
        expect_silence(6000000);
        $display("PASS corrupted request rejected");
        send_byte(8'ha5); send_byte(8'h5a); send_byte(8'hf1);
        expect_silence(22000000);
        $display("PASS incomplete request timed out");
        for(v=0;v<TEST_COUNT;v=v+1) begin
            index=v*(NUM_VECTORS-1)/(TEST_COUNT-1);
            if((^inputs[index])===1'bx) $fatal(1,"Missing vector %0d",index);
            seq=v;
            request(inputs[index],seq,1'b0);
            receive_byte(data); if(data!==8'h5a) $fatal(1,"Wrong response header 1");
            receive_byte(data); if(data!==8'ha5) $fatal(1,"Wrong response header 2");
            receive_byte(data); if(data!==seq) $fatal(1,"Wrong sequence ID");
            crc=crc8(0,data);
            for(j=0;j<32;j=j+1) begin
                receive_byte(data); received[8*j +:8]=data; crc=crc8(crc,data);
            end
            receive_byte(data); if(data!==crc) $fatal(1,"Wrong response CRC");
            for(j=0;j<8;j=j+1) begin
                if((^expected[index*8+j])===1'bx || received[32*j +:32]!==expected[index*8+j])
                    $fatal(1,"Vector %0d logit %0d: got %0d expected %0d",index,j,$signed(received[32*j +:32]),$signed(expected[index*8+j]));
            end
            $display("PASS UART %0d/%0d (vector %0d)",v+1,TEST_COUNT,index);
            #(2*BIT_NS); // allow the final stop bit and drain to complete
        end
        $display("SUCCESS: %0d/%0d UART transactions matched exactly.",TEST_COUNT,TEST_COUNT);
        $finish;
    end
    initial begin
        #(40000000+TEST_COUNT*7000000);
        $fatal(1,"UART test watchdog expired");
    end
endmodule

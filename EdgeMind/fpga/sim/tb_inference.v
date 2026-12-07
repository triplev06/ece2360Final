`timescale 1ns/1ps
module tb_inference;
    parameter NUM_VECTORS = 228;
    reg clk = 0;
    // Approximate 27 MHz clock; 37 ns period.
    always #18.5 clk = ~clk;
    reg rst = 1;
    reg start = 0;
    reg [127:0] features = 0;
    wire busy, done;
    wire [255:0] logits;
    inference dut(.clk(clk), .rst(rst), .start(start),
                  .features(features), .busy(busy), .done(done), .logits(logits));

    reg [127:0] inputs [0:NUM_VECTORS-1];
    reg [15:0] expected_hidden [0:NUM_VECTORS*16-1];
    reg [31:0] expected_logits [0:NUM_VECTORS*8-1];
    integer v, j, cycles, errors, passed;

    initial begin
        $readmemh("vectors/inputs.hex", inputs);
        $readmemh("vectors/expected_hidden.hex", expected_hidden);
        $readmemh("vectors/expected_logits.hex", expected_logits);
        errors = 0;
        passed = 0;
        repeat (3) @(negedge clk);
        rst = 0;
        for (v=0; v<NUM_VECTORS; v=v+1) begin
            if ((^inputs[v]) === 1'bx) $fatal(1,"Missing input vector %0d",v);
            if (busy !== 1'b0) $fatal(1,"Core not idle before vector %0d",v);
            features = inputs[v];
            start = 1;
            @(posedge clk); #1;
            if (busy !== 1'b1) $fatal(1,"Core did not accept start");
            @(negedge clk); start = 0;
            cycles = 0;
            while (done !== 1'b1 && cycles < 10000) begin
                @(posedge clk); #1;
                cycles = cycles + 1;
            end
            if (done !== 1'b1) $fatal(1,"Timeout on vector %0d",v);
            if (busy !== 1'b0) $fatal(1,"Busy did not clear");
            errors = 0;
            for (j=0; j<16; j=j+1) begin
                if ((^expected_hidden[v*16+j]) === 1'bx ||
                    dut.hidden[j] !== expected_hidden[v*16+j]) begin
                    $display("FAIL vector %0d hidden[%0d]: got %0d expected %0d",
                        v,j,$signed(dut.hidden[j]),$signed(expected_hidden[v*16+j]));
                    errors = errors+1;
                end
            end
            for (j=0; j<8; j=j+1) begin
                if ((^expected_logits[v*8+j]) === 1'bx ||
                    logits[32*j +: 32] !== expected_logits[v*8+j]) begin
                    $display("FAIL vector %0d logit[%0d]: got %0d expected %0d",
                        v,j,$signed(logits[32*j +: 32]),$signed(expected_logits[v*8+j]));
                    errors = errors+1;
                end
            end
            if (errors != 0) $fatal(1,"Vector %0d failed with %0d mismatches",v,errors);
            passed = passed+1;
            if (v == 0 || (v+1)%25 == 0 || v == NUM_VECTORS-1)
                $display("PASS %0d/%0d | %0d cycles",passed,NUM_VECTORS,cycles);
            @(negedge clk);
            // Verify done pulses for only one clock before the next request.
            @(posedge clk); #1;
            if (done !== 1'b0) $fatal(1,"done not a one-clock pulse");
            @(negedge clk);
        end
        $display("SUCCESS: %0d/%0d vectors matched exactly (hidden and logits).",passed,NUM_VECTORS);
        $finish;
    end
endmodule

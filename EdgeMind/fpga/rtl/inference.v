// EdgeMind 128 -> 16 -> 8 integer neural inference core.
// Run simulation from FPGA/ so weights/*.hex resolve correctly.
// start: one-clock pulse while busy=0; done: one-clock pulse on completion.
// Feature 0 = features[0]; output i = logits[32*i +: 32] (signed).
module inference (
    input wire clk,
    input wire rst,
    input wire start,
    input wire [127:0] features,
    output wire busy,
    output reg done,
    output reg [255:0] logits
);
    localparam IDLE=4'd0, L1_BIAS=4'd1, L1_READ=4'd2,
               L1_ADD=4'd3, L1_STORE=4'd4, L2_BIAS=4'd5,
               L2_READ=4'd6, L2_MAC=4'd7, L2_STORE=4'd8;
    reg [3:0] state;
    reg [127:0] x;
    reg [3:0] h;
    reg [6:0] i;
    reg [2:0] o;
    reg signed [31:0] acc;

    reg signed [7:0] w1 [0:2047];
    reg signed [31:0] b1 [0:15];
    reg signed [7:0] w2 [0:127];
    reg signed [31:0] b2 [0:7];
    reg signed [15:0] hidden [0:15];
    reg signed [7:0] w1_q, w2_q;

    initial begin
        $readmemh("weights/w1.hex", w1);
        $readmemh("weights/b1.hex", b1);
        $readmemh("weights/w2.hex", w2);
        $readmemh("weights/b2.hex", b2);
    end

    // Synchronous ROM reads: one clock to read, another to accumulate.
    // Concatenation forms the row-major addresses h*128+i and o*16+h.
    always @(posedge clk) begin
        if (state == L1_READ) w1_q <= w1[{h,i}];
        if (state == L2_READ) w2_q <= w2[{o,h}];
    end

    wire signed [31:0] w1_ext = {{24{w1_q[7]}},w1_q};
    wire signed [23:0] product = $signed(w2_q) * $signed(hidden[h]);
    wire signed [31:0] product_ext = {{8{product[23]}},product};
    assign busy = (state != IDLE);

    always @(posedge clk) begin
        if (rst) begin
            state <= IDLE;
            x <= 0;
            h <= 0;
            i <= 0;
            o <= 0;
            acc <= 0;
            logits <= 0;
            done <= 0;
        end else begin
            done <= 0;
            case (state)
                IDLE: if (start) begin
                    x <= features;
                    h <= 0;
                    i <= 0;
                    o <= 0;
                    state <= L1_BIAS;
                end
                L1_BIAS: begin
                    acc <= b1[h];
                    i <= 0;
                    state <= L1_READ;
                end
                L1_READ: state <= L1_ADD;
                L1_ADD: begin
                    // A binary feature needs only a conditional add.
                    if (x[i]) acc <= acc + w1_ext;
                    if (i == 7'd127) state <= L1_STORE;
                    else begin
                        i <= i + 1'b1;
                        state <= L1_READ;
                    end
                end
                L1_STORE: begin
                    // Exporter guarantees positive values fit INT16.
                    hidden[h] <= acc[31] ? 16'sd0 : acc[15:0];
                    if (h == 4'd15) begin
                        h <= 0;
                        o <= 0;
                        state <= L2_BIAS;
                    end else begin
                        h <= h + 1'b1;
                        state <= L1_BIAS;
                    end
                end
                L2_BIAS: begin
                    acc <= b2[o];
                    h <= 0;
                    state <= L2_READ;
                end
                L2_READ: state <= L2_MAC;
                L2_MAC: begin
                    acc <= acc + product_ext;
                    if (h == 4'd15) state <= L2_STORE;
                    else begin
                        h <= h + 1'b1;
                        state <= L2_READ;
                    end
                end
                L2_STORE: begin
                    logits[32*o +: 32] <= acc;
                    if (o == 3'd7) begin
                        done <= 1;
                        state <= IDLE;
                    end else begin
                        o <= o + 1'b1;
                        state <= L2_BIAS;
                    end
                end
                default: state <= IDLE;
            endcase
        end
    end
endmodule

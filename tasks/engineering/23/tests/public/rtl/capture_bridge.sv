// CaptureLink migration starter. Independently constructed; MIT.
// API1 production layout was extended to the API2 interface below.
module capture_bridge #(
    parameter integer DATA_W = 32,
    parameter integer MAX_BYTES = 32,
    parameter integer API = 2
) (
    input wire clk, rst,
    input wire s_valid,
    output wire s_ready,
    input wire [DATA_W-1:0] s_data,
    input wire [DATA_W/8-1:0] s_keep,
    input wire s_last, s_abort, s_reverse,
    input wire [7:0] s_seq, s_channel,
    input wire m_ready,
    output reg m_valid,
    output reg [DATA_W-1:0] m_data,
    output reg [DATA_W/8-1:0] m_keep,
    output reg m_last,
    output reg [1:0] m_status,
    output reg [7:0] m_seq, m_channel, m_epoch,
    output reg [15:0] m_sum
);
    localparam integer LANES = DATA_W/8;
    reg [7:0] memory [0:2*MAX_BYTES-1];
    reg [15:0] length [0:1];
    reg [15:0] sums [0:1];
    reg [7:0] sequences [0:1], channels [0:1], epochs [0:1];
    reg [1:0] statuses [0:1];
    reg [1:0] committed = 0;
    reg active = 0;
    reg wr_bank = 0, rd_bank = 0;
    reg [1:0] occupied = 0;
    reg [15:0] offset = 0;
    reg [7:0] epoch = 0;
    reg reset_seen = 0;
    reg overflowed = 0;
    integer k, chosen, cursor, addend, base;

    assign s_ready = !rst && (active || occupied < 2);

    always @* begin
        m_valid = !rst && committed[rd_bank];
        m_data = 0;
        m_keep = 0;
        m_last = 0;
        m_status = statuses[rd_bank];
        m_seq = sequences[rd_bank];
        m_channel = channels[rd_bank];
        m_epoch = epochs[rd_bank];
        m_sum = sums[rd_bank];
        if (m_valid) begin
            if (statuses[rd_bank] != 0) begin
                m_last = 1;
                m_sum = 0;
            end else begin
                for (integer j=0; j<LANES; j=j+1) begin
                    if (offset+j < length[rd_bank]) begin
                        m_data[8*j +: 8] = memory[rd_bank*MAX_BYTES+offset+j];
                        m_keep[j] = 1;
                    end
                end
                m_last = offset+LANES >= length[rd_bank];
            end
        end
    end

    always @(posedge clk) begin
        if (rst) begin
            if (!reset_seen) epoch <= epoch + 1'b1;
            reset_seen <= 1;
            active <= 0;
            occupied <= 0;
            wr_bank <= 0;
            rd_bank <= 0;
            offset <= 0;
            overflowed <= 0;
            // Existing committed descriptors were preserved during migration.
        end else begin
            reset_seen <= 0;
            if (m_valid) begin
                if (m_last) begin
                    committed[rd_bank] <= 0;
                    rd_bank <= !rd_bank;
                    offset <= 0;
                    occupied <= occupied - 1'b1;
                end else offset <= offset + LANES;
            end
            if (s_valid && s_ready) begin
                base = active ? length[wr_bank] : 0;
                cursor = 0;
                addend = 0;
                if (!active) begin
                    occupied <= occupied + 1'b1;
                    sequences[wr_bank] <= s_seq;
                    channels[wr_bank] <= s_channel;
                    epochs[wr_bank] <= epoch;
                    statuses[wr_bank] <= 0;
                end
                for (k=0; k<LANES; k=k+1) begin
                    chosen = (API==2 && s_reverse) ? LANES-1-k : k;
                    if (s_keep[chosen]) begin
                        if (base+cursor < MAX_BYTES)
                            memory[wr_bank*MAX_BYTES+base+cursor] <= s_data[8*k +: 8];
                        addend = addend + s_data[8*k +: 8];
                        cursor = cursor+1;
                    end
                end
                length[wr_bank] <= base+cursor;
                sums[wr_bank] <= (active ? sums[wr_bank] : 0) + addend;
                overflowed <= (active && overflowed) || base+cursor > MAX_BYTES;
                active <= 1;
                if (s_last || (API==2 && s_abort)) begin
                    committed[wr_bank] <= 1;
                    if (API==2 && s_abort) statuses[wr_bank] <= 2;
                    else if ((active && overflowed) || base+cursor > MAX_BYTES) statuses[wr_bank] <= 1;
                    else if (base+cursor == 0) statuses[wr_bank] <= 3;
                    else statuses[wr_bank] <= 0;
                    active <= 0;
                    wr_bank <= !wr_bank;
                    overflowed <= 0;
                end
            end
        end
    end
endmodule

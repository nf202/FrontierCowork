// Independent public-contract implementation: packed two-slot ring.
module capture_bridge #(
    parameter integer DATA_W = 32,
    parameter integer MAX_BYTES = 32,
    parameter integer API = 2
) (
    input clk, rst,
    input s_valid,
    output s_ready,
    input [DATA_W-1:0] s_data,
    input [DATA_W/8-1:0] s_keep,
    input s_last, s_abort, s_reverse,
    input [7:0] s_seq, s_channel,
    input m_ready,
    output m_valid,
    output reg [DATA_W-1:0] m_data,
    output reg [DATA_W/8-1:0] m_keep,
    output reg m_last,
    output [1:0] m_status,
    output [7:0] m_seq, m_channel, m_epoch,
    output [15:0] m_sum
);
    localparam integer LANES = DATA_W / 8;
    localparam integer LEN_W = $clog2(MAX_BYTES + 2);
    reg [MAX_BYTES*8-1:0] bytes [0:1];
    reg [LEN_W-1:0] used [0:1];
    reg [15:0] checksum [0:1];
    reg [7:0] seq_tag [0:1];
    reg [7:0] channel [0:1];
    reg [7:0] epoch_tag [0:1];
    reg [1:0] result [0:1];
    reg [1:0] busy, committed;
    reg rd, wr, receiving, reverse_order, too_long;
    reg [7:0] epoch;
    reg reset_held;
    reg [LEN_W-1:0] out_position;

    integer init_slot;
    initial begin
        busy = 0;
        committed = 0;
        rd = 0;
        wr = 0;
        receiving = 0;
        reverse_order = 0;
        too_long = 0;
        epoch = 0;
        reset_held = 0;
        out_position = 0;
        for (init_slot = 0; init_slot < 2; init_slot = init_slot + 1) begin
            bytes[init_slot] = 0;
            used[init_slot] = 0;
            checksum[init_slot] = 0;
            seq_tag[init_slot] = 0;
            channel[init_slot] = 0;
            epoch_tag[init_slot] = 0;
            result[init_slot] = 0;
        end
    end

    assign s_ready = !rst && (receiving || !busy[wr]);
    assign m_valid = !rst && committed[rd];
    assign m_status = result[rd];
    assign m_seq = seq_tag[rd];
    assign m_channel = channel[rd];
    assign m_epoch = epoch_tag[rd];
    assign m_sum = (result[rd] == 0) ? checksum[rd] : 16'b0;

    integer output_lane;
    always @* begin
        m_data = 0;
        m_keep = 0;
        m_last = 1;
        if (result[rd] == 0) begin
            m_last = (used[rd] <= out_position + LANES);
            for (output_lane = 0; output_lane < LANES; output_lane = output_lane + 1) begin
                if (out_position + output_lane < used[rd]) begin
                    m_keep[output_lane] = 1;
                    m_data[output_lane*8 +: 8] = bytes[rd] >> ((out_position + output_lane) * 8);
                end
            end
        end
    end

    reg [MAX_BYTES*8-1:0] append_bytes;
    reg [15:0] append_sum;
    integer append_used;
    integer lane_step, selected_lane;
    reg append_reverse, append_overflow;
    always @* begin
        append_bytes = receiving ? bytes[wr] : 0;
        append_sum = receiving ? checksum[wr] : 0;
        append_used = receiving ? used[wr] : 0;
        append_reverse = (API == 2) && (receiving ? reverse_order : s_reverse);
        append_overflow = receiving && too_long;
        selected_lane = 0;
        for (lane_step = 0; lane_step < LANES; lane_step = lane_step + 1) begin
            selected_lane = append_reverse ? LANES - 1 - lane_step : lane_step;
            if (s_keep[selected_lane]) begin
                if (append_used < MAX_BYTES)
                    append_bytes[append_used*8 +: 8] = s_data[selected_lane*8 +: 8];
                if (append_used <= MAX_BYTES)
                    append_used = append_used + 1;
                if (append_used > MAX_BYTES)
                    append_overflow = 1;
                append_sum = append_sum + s_data[selected_lane*8 +: 8];
            end
        end
    end

    always @(posedge clk) begin
        if (rst) begin
            if (!reset_held)
                epoch <= epoch + 1'b1;
            reset_held <= 1;
            busy <= 0;
            committed <= 0;
            rd <= 0;
            wr <= 0;
            receiving <= 0;
            reverse_order <= 0;
            too_long <= 0;
            out_position <= 0;
        end else begin
            reset_held <= 0;
            if (m_valid && m_ready) begin
                if (m_last) begin
                    busy[rd] <= 0;
                    committed[rd] <= 0;
                    rd <= !rd;
                    out_position <= 0;
                end else
                    out_position <= out_position + LANES;
            end
            if (s_valid && s_ready) begin
                bytes[wr] <= append_bytes;
                checksum[wr] <= append_sum;
                used[wr] <= append_used;
                busy[wr] <= 1;
                receiving <= 1;
                too_long <= append_overflow;
                if (!receiving) begin
                    seq_tag[wr] <= s_seq;
                    channel[wr] <= s_channel;
                    epoch_tag[wr] <= epoch;
                    reverse_order <= (API == 2) && s_reverse;
                end
                if (s_last || ((API == 2) && s_abort)) begin
                    committed[wr] <= 1;
                    result[wr] <= ((API == 2) && s_abort) ? 2 :
                                  append_overflow ? 1 :
                                  (append_used == 0) ? 3 : 0;
                    wr <= !wr;
                    receiving <= 0;
                    too_long <= 0;
                end
            end
        end
    end
endmodule

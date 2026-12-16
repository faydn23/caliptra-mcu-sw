# SPDX-License-Identifier: Apache-2.0
# Entries are {native-clock-domain instance label width VHDL expression}.
set htg_ep_schema {
    {pie usb_pie_1 reset_n 1 reset_n}
    {pie usb_pie_1 device 2 {std_logic_vector(to_unsigned(pie_dev_selected_int, 2))}}
    {pie usb_pie_1 address 7 usbaddress_r}
    {pie usb_pie_1 endpoint 4 epinfo_epnr_r}
    {pie usb_pie_1 direction 1 epinfo_epdir_r}
    {pie usb_pie_1 setup 1 epinfo_setup_r}
    {pie usb_pie_1 pid 4 pid_r}
    {pie usb_pie_1 new_pid 1 new_pid_vld}
    {pie usb_pie_1 ignore_data 1 ignore_data_r}
    {pie usb_pie_1 state 6 {std_logic_vector(to_unsigned(t_packet_handling_state'pos(packet_handling_state_r), 6))}}
    {pie usb_pie_1 next_state 6 {std_logic_vector(to_unsigned(t_packet_handling_state'pos(packet_handling_state_nxt), 6))}}
    {pie usb_pie_1 rxdata 8 rxdata}
    {pie usb_pie_1 rx_flags 3 {rxerror & rxactive & rxvalid}}
    {pie usb_pie_1 txdata 8 txdata_nxt}
    {pie usb_pie_1 tx_flags 2 {txready & txvalid_nxt}}
    {pie usb_pie_1 ep_flags 7 {epinfo_valid & epinfo_active & epinfo_disabled & epinfo_toggle & epinfo_stall & epinfo_iso & epinfo_txdata_valid}}
    {pie usb_pie_1 ep_nbytes 15 epinfo_nbytes}
    {pie usb_pie_1 ep_maxpacket 2 epinfo_maxpacket}
    {pie usb_pie_1 ep_req 1 epinfo_req_r}
    {pie usb_pie_1 rx_nbytes 12 pie_rx_nbytes}
    {pie usb_pie_1 data_events 2 {pie_rxdatavalid & pie_txdata_fetched}}
    {pie usb_pie_1 completion 4 {pie_endtransfer & pie_success & pie_error & pie_sentNAK}}
    {pie usb_pie_1 error_type 4 pie_errortype}
    {core u_hub_compound reset_n 1 hresetn}
    {core u_hub_compound device 2 sync_pie_dev_selected_slv}
    {core u_hub_compound skip_owner 2 {dma_skip_ongoing & std_logic_vector(to_unsigned(dma_skipdev_selected, 1))}}
    {core u_hub_compound ahb_selected 1 dma_ahb_selected}
    {core u_hub_compound dev0_toggle 30 dev0_usbreg_epinfo_toggle}
    {core u_hub_compound dev1_toggle 30 dev1_usbreg_epinfo_toggle}
    {core u_hub_compound dev0_bufinuse 30 dev0_usbreg_ep_bufinuse}
    {core u_hub_compound dev1_bufinuse 30 dev1_usbreg_ep_bufinuse}
    {core u_hub_compound dev0_skip 30 dev0_usbreg_ep_skip}
    {core u_hub_compound dev1_skip 30 dev1_usbreg_ep_skip}
    {core u_hub_compound dev0_events 4 {dev0_dma_clear_toggle & dev0_dma_set_toggle & dev0_dma_set_int & dev0_usb_irq}}
    {core u_hub_compound dev1_events 4 {dev1_dma_clear_toggle & dev1_dma_set_toggle & dev1_dma_set_int & dev1_usb_irq}}
    {core u_hub_compound dev0_csr_addr 4 dev0_ahbs_haddr}
    {core u_hub_compound dev0_csr_ctrl 8 {dev0_ahbs_hsel & dev0_ahbs_hwrite & dev0_ahbs_htrans & dev0_ahbs_hreadyin & dev0_ahbs_hreadyout & dev0_ahbs_hresp}}
    {core u_hub_compound dev0_csr_wdata 32 dev0_ahbs_hwdata}
    {core u_hub_compound dev0_csr_rdata 32 dev0_ahbs_hrdata}
    {core u_hub_compound dev1_csr_addr 4 dev1_ahbs_haddr}
    {core u_hub_compound dev1_csr_ctrl 8 {dev1_ahbs_hsel & dev1_ahbs_hwrite & dev1_ahbs_htrans & dev1_ahbs_hreadyin & dev1_ahbs_hreadyout & dev1_ahbs_hresp}}
    {core u_hub_compound dev1_csr_wdata 32 dev1_ahbs_hwdata}
    {core u_hub_compound dev1_csr_rdata 32 dev1_ahbs_hrdata}
    {core usb_dma_1 state 4 {std_logic_vector(to_unsigned(t_dma_state_enum'pos(dma_state), 4))}}
    {core usb_dma_1 req 1 sync_sieint_epinfo_req}
    {core usb_dma_1 endpoint 4 sync_sieint_epinfo_epnr}
    {core usb_dma_1 direction 1 sync_sieint_epinfo_epdir}
    {core usb_dma_1 physical_ep 5 {std_logic_vector(to_unsigned(endpoint_nr_dir, 5))}}
    {core usb_dma_1 config_addr 32 epinfo_addr}
    {core usb_dma_1 word_number 4 {std_logic_vector(to_unsigned(word_number, 4))}}
    {core usb_dma_1 mem_addr 32 dma_addr}
    {core usb_dma_1 mem_ctrl 3 {dma_req & dma_gnt & dma_write}}
    {core usb_dma_1 mem_rdata 64 dma_rdata}
    {core usb_dma_1 mem_wdata 64 dma_wdata}
    {core usb_dma_1 mem_word_enable 2 dma_word_enable}
    {core usb_dma_1 ep_flags 8 {epinfo_valid & epinfo_active & epinfo_disabled & epinfo_stall & epinfo_periodic & epinfo_rf_tv & epinfo_ratefeedbackmode & epinfo_sync_toggle}}
    {core usb_dma_1 ep_nbytes 15 epinfo_nbytes}
    {core usb_dma_1 completion 4 {sync_sieint_endtransfer & sync_sieint_success & sync_sieint_sentNAK & dma_set_int}}
    {core usb_dma_1 toggle_actions 2 {dma_clear_toggle & dma_set_toggle}}
    {core usb_dma_1 rx_nbytes 12 sync_sieint_rx_nbytes}
    {core usb_dma_1 data_events 2 {sync_sieint_rxdatavalid & sync_sieint_txdatafetched}}
}

proc htg_ep_instrument {text instance} {
    global htg_ep_schema
    if {[string first htg_ep_ $text] >= 0} {error "Endpoint source already instrumented"}
    switch -- $instance {
        usb_pie_1 {
            set anchor pie_success_int
            set bodyPattern {end function test_paket_decod;[\r\n \t]*begin}
        }
        u_hub_compound {
            set anchor zero8
            set bodyPattern {constant AHB_ADDR_INDEX[^\n]*\n[\r\n \t]*begin}
        }
        usb_dma_1 {
            set anchor skip_dev
            set bodyPattern {signal skip_dev[^\n]*\n[\r\n \t]*begin}
        }
        default {error "Unknown endpoint instance: $instance"}
    }
    set declarations "\n-- HTG_EP_DECL_BEGIN\nattribute mark_debug : string;\nattribute keep : string;\n"
    set assignments "\n-- HTG_EP_ASSIGN_BEGIN\n"
    foreach spec $htg_ep_schema {
        lassign $spec domain owner label width expression
        if {$owner ne $instance} {continue}
        set type std_logic
        if {$width > 1} {set type "std_logic_vector([expr {$width - 1}] downto 0)"}
        append declarations "signal htg_ep_$label : $type;\n"
        append declarations "attribute mark_debug of htg_ep_$label : signal is \"true\";\n"
        append declarations "attribute keep of htg_ep_$label : signal is \"true\";\n"
        append assignments "htg_ep_$label <= $expression;\n"
    }
    append declarations "-- HTG_EP_DECL_END\n"
    append assignments "-- HTG_EP_ASSIGN_END\n"
    if {[regexp -all $bodyPattern $text] != 1} {
        error "Missing unique endpoint architecture body: $instance"
    }
    regexp $bodyPattern $text body
    set text [string map [list $body "$body$assignments"] $text]
    set pattern [format {\n[ \t]*signal %s[^\n]*\n} $anchor]
    if {[regexp -all $pattern $text] != 1} {
        error "Missing unique endpoint declaration anchor: $instance"
    }
    regexp $pattern $text declaration
    return [string map [list $declaration "$declaration$declarations"] $text]
}

# Entries are {capture-domain instance label width VHDL expression}.
set htg_lpm_schema {
    {pie usb_pie_1 usbreg_lpm_nyet 1 usbreg_lpm_nyet}
    {pie usb_pie_1 usbreg_lpm_hird_sw 4 usbreg_lpm_hird_sw}
    {pie usb_pie_1 lpm_hird_hw_r 4 lpm_hird_hw_r}
    {pie usb_pie_1 usbreg_lpm_sup 1 usbreg_lpm_sup}
    {pie usb_pie_1 linkstate_r 4 linkstate_r}
    {pie usb_pie_1 packet_handling_state_r 6 {std_logic_vector(to_unsigned(t_packet_handling_state'pos(packet_handling_state_r), 6))}}
    {pie usb_pie_1 packet_handling_state_nxt 6 {std_logic_vector(to_unsigned(t_packet_handling_state'pos(packet_handling_state_nxt), 6))}}
    {pie usb_pie_1 set_lpm_init_valid 1 set_lpm_init_valid}
    {pie usb_pie_1 rxactive 1 rxactive}
    {pie usb_pie_1 dbg_lpm_token 1 {'1' when packet_handling_state_r = USB_PROT_EXT_TOKEN_WF_EOP else '0'}}
    {pie usb_pie_1 dbg_lpm_nyet 1 {'1' when packet_handling_state_r = USB_PROT_EXT_TOKEN_WF_EOP and rxactive = '0' and ((usbreg_lpm_hird_sw > lpm_hird_hw_r) or usbreg_lpm_nyet = '1') else '0'}}
    {core u_hub_compound hub_lpm_nyet 1 hub_lpm_nyet}
    {core u_hub_compound hub_epin_enable_buffer 1 hub_epin_enable_buffer}
    {core u_hub_compound hub_enable_q 1 hub_enable_q}
    {core u_hub_compound sync_usbreg_lpm_nyet 1 sync_usbreg_lpm_nyet}
    {core u_hub_compound dev0_lpm_nyet 1 dev0_lpm_nyet}
    {core usb_app_hw_hub_1 hub_port_status_change 2 hub_port_status_change}
    {core usb_app_hw_hub_1 hub_port_l1_change 2 hub_port_l1_change}
    {core usb_app_hw_hub_1 hub_port_reset_change 2 hub_port_reset_change}
    {core usb_app_hw_hub_1 hub_port_suspend_change 2 hub_port_suspend_change}
    {core usb_app_hw_hub_1 hub_port_connect_change 2 hub_port_connect_change}
    {core usb_app_hw_hub_1 hub_epin_enable_buffer 1 hub_epin_enable_buffer}
    {core u_hub_compound set_clock_on_ulpi 1 set_clock_on_ulpi}
    {core u_hub_compound sys_donotwakeup_n 1 sys_donotwakeup_n}
    {core u_hub_compound usbreg_pll_on 1 usbreg_pll_on}
    {core u_hub_compound dp_s 1 dp_s}
    {core u_hub_compound dp 1 dp}
    {core u_hub_compound dm_s 1 dm_s}
    {core u_hub_compound dm 1 dm}
    {core u_hub_compound sync_usbreg_dev_connect 1 sync_usbreg_dev_connect}
    {core u_hub_compound usb_dev_connect 1 usb_dev_connect}
    {core u_hub_compound usbreg_phy_mode 1 usbreg_phy_mode}
    {core u_hub_compound phy_mode 1 phy_mode}
    {core u_hub_compound sys_dev_wakeup_n 1 sys_dev_wakeup_n}
    {core u_hub_compound ulpi_int_lp 1 ulpi_int_lp}
    {core u_hub_compound usbreg_phy_start 1 usbreg_phy_start}
    {core u_hub_compound reset_n 1 reset_n}
    {core u_hub_compound hresetn 1 hresetn}
    {core u_hub_compound hub_pll_on 1 hub_pll_on}
    {core u_hub_compound dev0_usbreg_pll_on 1 dev0_usbreg_pll_on}
    {core u_hub_compound dev1_usbreg_pll_on 1 dev1_usbreg_pll_on}
}

proc htg_lpm_instrument {text instance} {
    global htg_lpm_schema
    if {[string first htg_lpm_ $text] >= 0} {error "LPM source already instrumented"}
    set declarations "\n-- HTG_LPM_DECL_BEGIN\nattribute mark_debug : string;\nattribute keep : string;\n"
    set assignments "\n-- HTG_LPM_ASSIGN_BEGIN\n"
    set count 0
    foreach spec $htg_lpm_schema {
        lassign $spec domain owner label width expression
        if {$owner ne $instance} {continue}
        set type std_logic
        if {$width > 1} {set type "std_logic_vector([expr {$width - 1}] downto 0)"}
        append declarations "signal htg_lpm_$label : $type;\n"
        append declarations "attribute mark_debug of htg_lpm_$label : signal is \"true\";\n"
        append declarations "attribute keep of htg_lpm_$label : signal is \"true\";\n"
        append assignments "htg_lpm_$label <= $expression;\n"
        incr count
    }
    if {$count == 0} {error "Unknown LPM instance: $instance"}
    append declarations "-- HTG_LPM_DECL_END\n"
    append assignments "-- HTG_LPM_ASSIGN_END\n"
    switch -- $instance {
        usb_pie_1 {
            set anchor pie_success_int
            set bodyPattern {end function test_paket_decod;[\r\n \t]*begin}
        }
        u_hub_compound {
            set anchor zero8
            set bodyPattern {constant AHB_ADDR_INDEX[^\n]*\n[\r\n \t]*begin}
        }
        usb_app_hw_hub_1 {
            set anchor hub_port_enable_int
            set bodyPattern {signal hub_port_lpm_hird_hw_array[^\n]*\n(signal hub_epin_enable_buffer_lvl[^\n]*\n)?[\r\n \t]*begin}
        }
    }
    if {[regexp -all $bodyPattern $text] != 1} {error "Missing unique LPM architecture body: $instance"}
    regexp $bodyPattern $text body
    set text [string map [list $body "$body$assignments"] $text]
    set pattern [format {\n[ \t]*signal %s[^\n]*\n} $anchor]
    if {[regexp -all $pattern $text] != 1} {error "Missing unique LPM declaration anchor: $instance"}
    regexp $pattern $text declaration
    return [string map [list $declaration "$declaration$declarations"] $text]
}

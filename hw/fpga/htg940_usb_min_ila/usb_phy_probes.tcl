# Entries are {instance label width VHDL expression}; order is the probe order.
set htg_usb_phy_schema {
    {u_hub_compound ulpi_rxdata 8 ulpi_rxdata}
    {u_hub_compound ulpi_txdata 8 ulpi_txdata}
    {u_hub_compound ulpi_dir 1 ulpi_dir}
    {u_hub_compound ulpi_nxt 1 ulpi_nxt}
    {u_hub_compound ulpi_stp 1 ulpi_stp}
    {u_hub_compound ulpi_txenable 1 ulpi_txenable}
    {usb_pie_1 utmi_rxdata_selected 8 rxdata}
    {usb_pie_1 utmi_rxvalid_selected 1 rxvalid}
    {usb_pie_1 utmi_rxactive_selected 1 rxactive}
    {usb_pie_1 utmi_rxerror_selected 1 rxerror}
    {usb_pie_1 utmi_txdata_internal 8 txdata_nxt}
    {usb_pie_1 utmi_txvalid_internal 1 txvalid_nxt}
    {usb_pie_1 utmi_txready_selected 1 txready}
    {usb_pie_1 utmi_linestate_selected 2 linestate}
    {usb_pie_1 ulpi_dir_sampled 1 ulpi_dir_r}
    {usb_pie_1 ulpi_nxt_sampled 1 ulpi_nxt_r}
    {usb_pie_1 ulpi_turnaround 1 ulpi_turnaround}
    {usb_pie_1 ulpi_state 5 {std_logic_vector(to_unsigned(t_ulpi_oper_state'pos(ulpi_oper_state_r), 5))}}
    {u_hub_compound modes 2 {usbreg_phy_mode & phy_mode}}
    {u_hub_compound access_start 2 {usbreg_phy_start & phy_start}}
    {u_hub_compound access_addr 8 usbreg_phy_addr}
    {u_hub_compound access_data 16 {usbreg_phy_wdata & sync_phy_rdata}}
    {u_hub_compound access_write 2 {usbreg_phy_write & phy_write}}
    {u_hub_compound access_done 2 {phy_endtoggle & sync_phy_endtoggle}}
    {u_hub_compound resets 4 {hresetn & reset_n & sync_s_reset_n & sync_ss_reset_n}}
    {u_hub_compound clock_levels_async 4 {hclk & utmi_clk & ulpi_clk & pie_clk}}
    {u_hub_compound clock_activity_async 4 {htg_hclk_count(3) & htg_utmi_count(3) & htg_ulpi_count(3) & htg_pie_count(3)}}
    {u_hub_compound power 5 {clock_on & set_clock_on & set_clock_on_ulpi & ulpi_awake & pie_lowpower_n}}
    {u_hub_compound vbus 1 VBusDebounced}
}
if {[llength $htg_usb_phy_schema] + 1 > 30} {
    error "USB PHY ILA exceeds 30 probes including daughter-card resets"
}

proc htg_usb_phy_instrument {text instance} {
    global htg_usb_phy_schema
    set declarations "\nattribute mark_debug : string;\nattribute keep : string;\n"
    set assignments "\n"
    foreach spec $htg_usb_phy_schema {
        lassign $spec owner label width expression
        if {$owner ne $instance} {continue}
        set type std_logic
        if {$width > 1} {set type "std_logic_vector([expr {$width - 1}] downto 0)"}
        append declarations "signal htg_usb_$label : $type;\n"
        append declarations "attribute mark_debug of htg_usb_$label : signal is \"true\";\n"
        append declarations "attribute keep of htg_usb_$label : signal is \"true\";\n"
        append assignments "htg_usb_$label <= $expression;\n"
    }
    if {$instance eq "u_hub_compound"} {
        foreach {label sourceClock} {hclk hclk utmi utmi_clk ulpi ulpi_clk pie pie_clk} {
            append declarations "signal htg_${label}_count : unsigned(3 downto 0) := (others => '0');\n"
            append assignments "process($sourceClock, hresetn)\nbegin\n"
            append assignments "  if hresetn = '0' then htg_${label}_count <= (others => '0');\n"
            append assignments "  elsif rising_edge($sourceClock) then htg_${label}_count <= htg_${label}_count + 1;\n"
            append assignments "  end if;\nend process;\n"
        }
        set anchorSignal zero8
        set declaration [string first {signal zero8} $text]
        if {$declaration < 0} {error "Compound final declaration missing"}
        set bodyIndex [string first "\nbegin" $text $declaration]
    } else {
        set anchorSignal pie_success_int
        if {![regexp {end function test_paket_decod;[\r\n \t]*begin} $text body]} {
            error "PIE architecture body missing"
        }
        set bodyIndex [string first $body $text]
    }
    if {$bodyIndex < 0} {error "Architecture body missing: $instance"}
    if {$instance eq "u_hub_compound"} {
        set text [string replace $text $bodyIndex [expr {$bodyIndex + 5}] "\nbegin$assignments"]
    } else {
        set text [string map [list $body "$body$assignments"] $text]
    }
    set pattern [format {\n[ \t]*signal %s[^\n]*\n} $anchorSignal]
    set anchors [regexp -all -inline $pattern $text]
    if {[llength $anchors] != 1} {error "Missing unique declaration anchor: $instance"}
    set anchor [lindex $anchors 0]
    return [string map [list $anchor "$anchor$declarations"] $text]
}

# Entries are {instance label expression width}; labels are build-local nets.
set htg_boot_schema {
    {caliptra_top_dut iccm_clken el2_mem_export.iccm_clken 4}
    {caliptra_top_dut iccm_wren_bank el2_mem_export.iccm_wren_bank 4}
    {caliptra_top_dut iccm_addr_bank el2_mem_export.iccm_addr_bank 56}
    {caliptra_top_dut trace_pc trace_rv_i_address_ip 32}
    {caliptra_top_dut trace_valid trace_rv_i_valid_ip 1}
    {caliptra_top_dut trace_exception trace_rv_i_exception_ip 1}
    {caliptra_top_dut trace_ecause trace_rv_i_ecause_ip 5}
    {caliptra_top_dut uc_rst_b cptra_uc_rst_b 1}
    {caliptra_top_dut noncore_rst_b cptra_noncore_rst_b 1}
    {caliptra_top_dut fw_update_rst_window fw_update_rst_window 1}
    {caliptra_top_dut security_state cptra_security_state_Latched 6}
    {caliptra_top_dut scan_mode cptra_scan_mode_Latched 1}
    {key_vault1 kv_multi_write_err kv_multi_write_err 1}
    {key_vault1 kv_reg_read_error kv_reg_read_error 1}
    {key_vault1 kv_reg_write_error kv_reg_write_error 1}
    {key_vault1 kv_flush flush_keyvault 1}
    {caliptra_top_dut/rvtop/veer/dec/tlu bpred_disable dec_tlu_bpred_disable 1}
    {caliptra_top_dut/soc_ifc_top1 trigger_event {(cptra_hw_fatal_errors.kv_error || (|htg_boot_fw_error_fatal) || (|htg_boot_hw_error_fatal) || unmasked_hw_error_fatal_write || (htg_boot_fw_fatal_write && (|htg_boot_fw_fatal_wdata)))} 1}
    {caliptra_top_dut/soc_ifc_top1 fw_error_fatal soc_ifc_reg_hwif_out.CPTRA_FW_ERROR_FATAL.error_code.value 32}
    {caliptra_top_dut/soc_ifc_top1 hw_error_fatal { {soc_ifc_reg_hwif_out.CPTRA_HW_ERROR_FATAL.dccm_wr_readback_err.value, soc_ifc_reg_hwif_out.CPTRA_HW_ERROR_FATAL.rv_dcls_err.value, soc_ifc_reg_hwif_out.CPTRA_HW_ERROR_FATAL.fsm_error.value, soc_ifc_reg_hwif_out.CPTRA_HW_ERROR_FATAL.shadow_storage_err.value, soc_ifc_reg_hwif_out.CPTRA_HW_ERROR_FATAL.kv_error.value, soc_ifc_reg_hwif_out.CPTRA_HW_ERROR_FATAL.crypto_err.value, soc_ifc_reg_hwif_out.CPTRA_HW_ERROR_FATAL.nmi_pin.value, soc_ifc_reg_hwif_out.CPTRA_HW_ERROR_FATAL.dccm_ecc_unc.value, soc_ifc_reg_hwif_out.CPTRA_HW_ERROR_FATAL.iccm_ecc_unc.value} } 9}
    {caliptra_top_dut/soc_ifc_top1 boot_status soc_ifc_reg_hwif_out.CPTRA_BOOT_STATUS.status.value 32}
    {caliptra_top_dut/soc_ifc_top1 fw_extended_error0 soc_ifc_reg_hwif_out.CPTRA_FW_EXTENDED_ERROR_INFO[0].error_info.value 32}
    {caliptra_top_dut/soc_ifc_top1 fw_extended_error1 soc_ifc_reg_hwif_out.CPTRA_FW_EXTENDED_ERROR_INFO[1].error_info.value 32}
    {caliptra_top_dut/soc_ifc_top1 fw_extended_error2 soc_ifc_reg_hwif_out.CPTRA_FW_EXTENDED_ERROR_INFO[2].error_info.value 32}
    {caliptra_top_dut/soc_ifc_top1 fw_extended_error3 soc_ifc_reg_hwif_out.CPTRA_FW_EXTENDED_ERROR_INFO[3].error_info.value 32}
    {caliptra_top_dut/soc_ifc_top1 fw_extended_error4 soc_ifc_reg_hwif_out.CPTRA_FW_EXTENDED_ERROR_INFO[4].error_info.value 32}
    {caliptra_top_dut/soc_ifc_top1 fw_extended_error5 soc_ifc_reg_hwif_out.CPTRA_FW_EXTENDED_ERROR_INFO[5].error_info.value 32}
    {caliptra_top_dut/soc_ifc_top1 fw_extended_error6 soc_ifc_reg_hwif_out.CPTRA_FW_EXTENDED_ERROR_INFO[6].error_info.value 32}
    {caliptra_top_dut/soc_ifc_top1 fw_extended_error7 soc_ifc_reg_hwif_out.CPTRA_FW_EXTENDED_ERROR_INFO[7].error_info.value 32}
    {caliptra_top_dut/soc_ifc_top1 fw_fatal_write {(soc_ifc_reg_req_dv && soc_ifc_reg_hwif_out.CPTRA_FW_ERROR_FATAL.error_code.swmod)} 1}
    {caliptra_top_dut/soc_ifc_top1 fw_fatal_wdata {(htg_boot_fw_fatal_write ? soc_ifc_reg_req_data.wdata : 32'b0)} 32}
    {caliptra_top_dut/soc_ifc_top1 hw_fatal_sources { {soc_ifc_reg_hwif_in.CPTRA_HW_ERROR_FATAL.dccm_wr_readback_err.we, soc_ifc_reg_hwif_in.CPTRA_HW_ERROR_FATAL.rv_dcls_err.we, soc_ifc_reg_hwif_in.CPTRA_HW_ERROR_FATAL.fsm_error.we, soc_ifc_reg_hwif_in.CPTRA_HW_ERROR_FATAL.shadow_storage_err.we, soc_ifc_reg_hwif_in.CPTRA_HW_ERROR_FATAL.kv_error.we, soc_ifc_reg_hwif_in.CPTRA_HW_ERROR_FATAL.crypto_err.we, soc_ifc_reg_hwif_in.CPTRA_HW_ERROR_FATAL.nmi_pin.we, soc_ifc_reg_hwif_in.CPTRA_HW_ERROR_FATAL.dccm_ecc_unc.we, soc_ifc_reg_hwif_in.CPTRA_HW_ERROR_FATAL.iccm_ecc_unc.we} } 9}
    {caliptra_top_dut/soc_ifc_top1 hw_fatal_unmasked_write unmasked_hw_error_fatal_write 1}
    {caliptra_top_dut/soc_ifc_top1 core_wdt_t1_timeout t1_timeout 1}
    {caliptra_top_dut/soc_ifc_top1 core_wdt_t2_timeout t2_timeout 1}
    {caliptra_top_dut/soc_ifc_top1 core_nmi nmi_intr 1}
    {caliptra_top_dut/soc_ifc_top1/i_soc_ifc_reg flow_status { {field_storage.CPTRA_FLOW_STATUS.mailbox_flow_done.value, hwif_in.CPTRA_FLOW_STATUS.ready_for_fuses.next, field_storage.CPTRA_FLOW_STATUS.ready_for_runtime.value, field_storage.CPTRA_FLOW_STATUS.ready_for_mb_processing.value, hwif_in.CPTRA_FLOW_STATUS.boot_fsm_ps.next, field_storage.CPTRA_FLOW_STATUS.idevid_csr_ready.value, field_storage.CPTRA_FLOW_STATUS.status.value} } 32}
    {caliptra_top_dut/rvtop/veer/dec/tlu core_mcause mcause 32}
    {caliptra_top_dut/rvtop/veer/dec/tlu core_mepc {{mepc, 1'b0}} 32}
    {caliptra_top_dut/rvtop/veer/dec/tlu core_mtval mtval 32}
    {rvtop_wrapper mcu_trace_pc trace_rv_i_address_ip 32}
    {rvtop_wrapper mcu_trace_valid trace_rv_i_valid_ip 1}
    {rvtop_wrapper mcu_trace_exception trace_rv_i_exception_ip 1}
    {rvtop_wrapper mcu_trace_ecause trace_rv_i_ecause_ip 5}
    {rvtop_wrapper mcu_rst_b rst_l 1}
    {rvtop_wrapper/rvtop/veer/dec/tlu mcu_mcause mcause 32}
    {rvtop_wrapper/rvtop/veer/dec/tlu mcu_mepc {{mepc, 1'b0}} 32}
    {rvtop_wrapper/rvtop/veer/dec/tlu mcu_mtval mtval 32}
    {rvtop_wrapper/rvtop/veer/dec/tlu mcu_fw_halted fw_halted 1}
    {rvtop_wrapper/rvtop/veer/dec/tlu mcu_cpu_halt_status o_cpu_halt_status 1}
    {rvtop_wrapper/rvtop/veer/dec/tlu mcu_debug_mode o_debug_mode_status 1}
    {mci_top_i mci_rst_b mci_rst_b 1}
    {mci_top_i subsystem_rst_b cptra_ss_rst_b_o 1}
    {mci_top_i mcu_reset_reason { {mci_reg_hwif_out.RESET_REASON.WARM_RESET.value, mci_reg_hwif_out.RESET_REASON.FW_BOOT_UPD_RESET.value, mci_reg_hwif_out.RESET_REASON.FW_HITLESS_UPD_RESET.value} } 3}
    {mci_top_i mcu_reset_request mci_reg_hwif_out.RESET_REQUEST.mcu_req.value 1}
    {mci_top_i mcu_wdt_t1_timeout t1_timeout 1}
    {mci_top_i mcu_wdt_t2_timeout t2_timeout 1}
    {mci_top_i mcu_wdt_t1_pulse t1_timeout_p 1}
    {mci_top_i mcu_wdt_t2_pulse t2_timeout_p 1}
    {mci_top_i mcu_wdt_fatal_nmi nmi_intr 1}
}
# Entries are {owner source-root-variable relative-path}. soc_ifc_top is
# already patched by packaging; instrument that copy, not its upstream source.
set htg_boot_sources {
    {caliptra_top_dut caliptrartlDir src/integration/rtl/caliptra_top.sv}
    {key_vault1 caliptrartlDir src/keyvault/rtl/kv.sv}
    {caliptra_top_dut/rvtop/veer/dec/tlu caliptrartlDir src/riscv_core/veer_el2/rtl/dec/el2_dec_tlu_ctl.sv}
    {caliptra_top_dut/soc_ifc_top1 outputDir soc_ifc_top.sv}
    {caliptra_top_dut/soc_ifc_top1/i_soc_ifc_reg caliptrartlDir src/soc_ifc/rtl/soc_ifc_reg.sv}
    {rvtop_wrapper ssrtlDir src/mcu/rtl/mcu_top.sv}
    {rvtop_wrapper/rvtop/veer/dec/tlu ssrtlDir src/riscv_core/veer_el2/rtl/design/dec/css_mcu0_el2_dec_tlu_ctl.sv}
    {mci_top_i ssrtlDir src/mci/rtl/mci_top.sv}
}

proc htg_boot_instrument {text instance} {
    global htg_boot_schema
    set marker endmodule
    set moduleCount 1
    if {[file tail $instance] eq "tlu"} {
        set moduleName [expr {[string match rvtop_wrapper/* $instance] ?
            "css_mcu0_el2_dec_tlu_ctl" : "el2_dec_tlu_ctl"}]
        set marker "endmodule // $moduleName"
        set moduleCount 2
    }
    if {[regexp -all {\mendmodule\M} $text] != $moduleCount ||
        [string first $marker $text] < 0 ||
        [string first htg_boot_ $text] >= 0} {
        error "Unexpected or already instrumented source for $instance"
    }
    set declarations "\n"
    foreach spec $htg_boot_schema {
        lassign $spec owner label expression width
        if {$owner ne $instance} {continue}
        append declarations [format \
            {(* mark_debug = "true", keep = "true" *) wire [$bits(%s)-1:0] htg_boot_%s = %s;} \
            $expression $label $expression] "\n"
    }
    if {$declarations eq "\n"} {error "No Boot Flow ILA probes for $instance"}
    return [string map [list $marker "${declarations}$marker"] $text]
}

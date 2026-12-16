"""The safety chip's signals. Their pin numbers are assigned but not published here: they come from a pin list that NXP marks as confidential.

To fill them in, take NXP's own pin list for the S32K344 in the 100-pin LQFP and replace "?1", "?2", ... The supply, crystal and debug pins are in circuit.py.
"""
# signal: (pin, port, function used). "?" = number left out
PINS = {n: (f"?{i + 1}", "", "") for i, n in enumerate(("CAN0_TX", "CAN0_RX", "CAN1_TX", "CAN1_RX", "CAN2_TX", "CAN2_RX", "LINK_TX", "LINK_RX",
                            "RELAY_ON", "LATCH_SET", "LATCH_RB", "WDI", "T_OV", "T_BIST", "BIST_N", "OPEN_H_N",
                            "OPEN_L_N", "ALM_ARM", "ALM_DISARM", "ALM_SOUND", "ALM_HOLD_S", "ALM_I_S", "VS_SENSE", "OV_SENSE",
                            "SNS_SENSE", "AON_SENSE", "PLUG_SENSE", "WIND_SET", "WIND_CLR", "LED"))}
LEAK = (-.691e-6, .580e-6)      # A, highest leakage of a 5 V pin with one analog function, NXP datasheet table 28

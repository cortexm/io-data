"""STM32H7A3, H7B0 and H7B3 by RM0455, one silicon (DEV_ID 0x480)

It is a relative of STM32H743 with two domains instead of three. What the importer finds
right by itself isn't here. CRYP, HASH and OTFDEC are only in H7B0 and H7B3 (table 1),
H7B0 has only one bank of FLASH. Each of them has also a header for packages with SMPS
(suffix Q). RM0455 has the same registers for both, so they don't have own chips.
"""

_H7A3 = ('H7A3xx',)
_H7B0 = ('H7B0xx',)
_H7B3 = ('H7B3xx',)
_CRYPTO = (*_H7B0, *_H7B3)
_H7A = (*_H7A3, *_CRYPTO)

_ADVANCED = (
    'ch1', 'ch2', 'ch34', 'ch56', 'updown', 'slave', 'ts5', 'etr', 'trgo', 'dma',
    'dma_ch2', 'break', 'bkf', 'break2', 'sbif', 'af', 'tisel')

BLOCKS = {
    (f'STM32{chip}', name): (block, features)
    for chips, names in (
        # RM0455 2.2.4, 3.4, 6.8, 8.7, 10.4, 12.4, 17.6, 20.6, 31.6 and 64.5.7
        (_H7A, {
            'AXI': ('axi_h7_h7a3', ()), 'COMP12': ('comp_h7_h7a3', ()),
            'DBGMCU': ('dbgmcu_h7_h7a3', ()), 'DMAMUX2': ('dmamux_h7_d3_h7a3', ()),
            'EXTI': ('exti_h7_h7a3', ()), 'HSEM': ('hsem_h7_h7a3', ()),
            'PWR': ('pwr_h7_h7a3', ()), 'RAMECC': ('ramecc_h7_h7a3', ()),
            'RCC': ('rcc_h7_h7a3', ()), 'SYSCFG': ('syscfg_h7_h7a3', ())}),
        # 4.3.4, 4.9
        ((*_H7A3, *_H7B3), {'FLASH': ('flash_h7_h7a3', ('bank2',))}),
        (_H7B0, {'FLASH': ('flash_h7_h7a3', ())}),
        # DAC2 has one channel (table 219), DFSDM2 one filter (table 245)
        (_H7A, {
            'DAC2': ('dac_h7_u0', ()), 'DFSDM1': ('dfsdm_v1_h7a3', ()),
            'DFSDM2': ('dfsdm_v1_h7a3_1flt', ())}),
        # bits of bidirectional break inputs, 42.4, 45.5 and 45.6
        (_H7A, {
            'TIM1': ('tim_v2_advanced_h72x', _ADVANCED),
            'TIM8': ('tim_v2_advanced_h72x', _ADVANCED),
            'TIM15': ('tim_v2_2ch_break_h72x', (
                'ch1', 'ch2', 'slave', 'ts5', 'trgo', 'dma', 'break', 'bkf', 'af',
                'tisel')),
            **{f'TIM{number}': ('tim_v2_1ch_break_h72x', (
                'ch1', 'dma', 'break', 'bkf', 'af', 'tisel')) for number in (16, 17)}}),
        # 47.7, LPTIM3 has no inputs (table 337)
        (_H7A, {
            'LPTIM1': ('lptim_v1_h7a3', ('encoder', 'cfgr2', 'rst')),
            'LPTIM2': ('lptim_v1_h7a3', ('encoder', 'cfgr2', 'rst')),
            'LPTIM3': ('lptim_v1_h7a3', ('rst',))}),
        # table 392
        (_H7A, {
            'UART9': ('usart_v3', ('uart',)),
            'USART10': ('usart_v3', ('uart', 'sync', 'smartcard'))}),
        # 9.7, 21.5, 24.3, 25.5, 28.6, 35.5, 38.7, 50.6, 51.6, 56.6 and 57.5
        (_H7A, {
            'CRS': ('crs_h7_h72x', ()), 'DTS': ('dts_v1', ()),
            'GFXMMU': ('gfxmmu_v1_h7a3', ()),
            'OCTOSPI1': ('octospi_v1_h7a3', ('refresh', 'maxtran')),
            'OCTOSPI2': ('octospi_v1_h7a3', ('refresh', 'maxtran')),
            'OCTOSPIM': ('octospim_v1', ('mux',)), 'PSSI': ('pssi_v1', ()),
            'RNG': ('rng_v2_h7a3', ()), 'RTC': ('rtc_v3_g0', ()),
            'SAI1': ('sai_h7_h7a3', ('pdm',)), 'SAI2': ('sai_h7_h7a3', ()),
            'SPDIFRX': ('spdifrx_h7_h72x', ()), 'TAMP': ('tamp_v1_h7a3', ())}),
        # 39.7, 40.6 and 41.6
        (_CRYPTO, {
            'CRYP': ('cryp_f4', ('gcm', 'npblb')), 'HASH': ('hash_f4', ('sha2',)),
            'OTFDEC1': ('otfdec_v1', ()), 'OTFDEC2': ('otfdec_v1', ())}))
    for chip in chips for name, (block, features) in names.items()}


def _numbered(names):
    """Constants {name: number}, _ is a number without a name"""
    return {
        name: number for number, name in enumerate(names.split()) if name != '_'}


_COMPARATORS = _numbered('GPIO COMP1_OUT COMP2_OUT')
# tables 222 and 223. Table 222 has LPTIM2 for 14 of DAC1 again, the LL driver has LPTIM3
_DAC = {'CR.TSEL': _numbered(
    'SOFTWARE TIM1_TRGO TIM2_TRGO TIM4_TRGO TIM5_TRGO TIM6_TRGO TIM7_TRGO TIM8_TRGO'
    ' TIM15_TRGO _ _ LPTIM1_OUT LPTIM2_OUT EXTI9 LPTIM3_OUT')}
# table 250, the last ones are common for both DFSDM
_DFSDM = {
    'EXTI11': 24, 'EXTI15': 25, 'LPTIM1_OUT': 26, 'LPTIM2_OUT': 27, 'LPTIM3_OUT': 28,
    'COMP1_OUT': 29, 'COMP2_OUT': 30}
# tables 340, 343 and 344, and 341, 345 and 346
_LPTIM = {
    'CFGR.TRIGSEL': _numbered(
        'GPIO RTC_ALARMA RTC_ALARMB RTC_TAMP1 RTC_TAMP2 RTC_TAMP3 COMP1_OUT COMP2_OUT'),
    'CFGR2.IN2SEL': {'GPIO': 0, 'COMP2_OUT': 1}}
# table 479. Table 78 has TIM4 at 2 for SWTDEL and at 3 for EVTSEL
_TTCAN = {'TIM2_TRGO': 0, 'TIM3_TRGO': 1, 'TIM4_TRGO': 3}

# What isn't here is taken from H743. Peripherals with a block above have no reference, so
# all their constants are here, also the ones which are the same.
VALUES = {
    (f'STM32{chip}', name): values
    for chip in _H7A
    for name, values in {
        'DAC1': _DAC, 'DAC2': _DAC,
        'DFSDM1': {'FLTxCR1.JEXTSEL': _numbered(
            'TIM1_TRGO TIM1_TRGO2 TIM8_TRGO TIM8_TRGO2 TIM3_TRGO TIM4_TRGO TIM16_CC1'
            ' TIM6_TRGO TIM7_TRGO') | _DFSDM},
        'DFSDM2': {'FLTxCR1.JEXTSEL': _DFSDM},
        # tables 106 and 107
        'DMAMUX2': {
            'CxCR.SYNC_ID': _numbered(
                'DMAMUX2_EVT0 DMAMUX2_EVT1 DMAMUX2_EVT2 DMAMUX2_EVT3 DMAMUX2_EVT4'
                ' DMAMUX2_EVT5 LPUART1_RX_WKUP LPUART1_TX_WKUP LPTIM2_OUT LPTIM3_OUT'
                ' I2C4_WKUP SPI6_WKUP COMP1_OUT RTC_WKUP EXTI0 EXTI2'),
            'RGxCR.SIG_ID': _numbered(
                'DMAMUX2_EVT0 DMAMUX2_EVT1 DMAMUX2_EVT2 DMAMUX2_EVT3 DMAMUX2_EVT4'
                ' DMAMUX2_EVT5 DMAMUX2_EVT6 LPUART1_RX_WKUP LPUART1_TX_WKUP LPTIM2_WKUP'
                ' LPTIM2_OUT LPTIM3_WKUP LPTIM3_OUT _ _ I2C4_WKUP SPI6_WKUP COMP1_OUT'
                ' COMP2_OUT RTC_WKUP EXTI0 EXTI2 I2C4_EVENT_IT SPI6_IT LPUART1_IT_T'
                ' LPUART1_IT_R _ _ BDMA2_CH0_IT BDMA2_CH1_IT')},
        'FDCAN1': {'TTTS.SWTDEL': _TTCAN, 'TTTS.EVTSEL': _TTCAN},
        # RM0455 has no table of masters, it is the number of H743
        'HSEM': {
            f'{register}.MASTERID': {'CPU': 3} for register in ('Rx', 'RLRx', 'CR')},
        'LPTIM1': _LPTIM | {'CFGR2.IN1SEL': {'GPIO': 0, 'COMP1_OUT': 1}},
        'LPTIM2': _LPTIM | {
            'CFGR2.IN1SEL': _COMPARATORS | {'COMP1_OR_COMP2': 3}},
        # table 342
        'LPTIM3': {'CFGR.TRIGSEL': {
            'LPTIM2_OUT': 0, 'SAI1_FS_A': 4, 'SAI1_FS_B': 5, 'DFSDM2_BREAK0': 6}},
        # 42.4.26 and 42.4.28 to 42.4.31
        'TIM1': {
            'AF1.ETRSEL': _COMPARATORS | {
                f'ADC1_AWD{number}': number + 2 for number in (1, 2, 3)},
            'TISEL.TI1SEL': {'GPIO': 0, 'COMP1_OUT': 1}},
        'TIM8': {
            'AF1.ETRSEL': _COMPARATORS | {
                f'ADC2_AWD{number}': number + 2 for number in (1, 2, 3)},
            'TISEL.TI1SEL': {'GPIO': 0, 'COMP2_OUT': 1}},
        # 45.5 and 45.6
        'TIM15': {
            'TISEL.TI1SEL': _numbered(
                'GPIO TIM2_CH1 TIM3_CH1 TIM4_CH1 LSE CSI MCO2'),
            'TISEL.TI2SEL': _numbered('GPIO TIM2_CH2 TIM3_CH2 TIM4_CH2')},
        'TIM16': {'TISEL.TI1SEL': _numbered('GPIO LSI LSE RTC_WKUP')},
        'TIM17': {'TISEL.TI1SEL': _numbered('GPIO _ HSE_1MHZ MCO1')},
    }.items()}

# r1p2 only by the headers, RM0455 doesn't say it. The rest is as in H743, also sizes of
# TCM and caches (RM0455 2.4, figure 1) and calibration of SysTick (19.1.1).
CORES = {
    line: ('STM32H743', {
        'SCB': {'reset_value': {
            'CPUID': 0x411FC272, 'ID_MMFR0': 0x00110030, 'ITCMCR': 0x0000003B,
            'DTCMCR': 0x00000043, 'AHBPCR': 0x00000007}}})
    for line in ('H7A3', 'H7B0', 'H7B3')}

# 17.3.1, it is BDMA in H743
OUTPUTS = {(f'STM32{chip}', 'DMAMUX2'): ['BDMA2'] for chip in _H7A}

# Table 125. Names in the headers (WWDG, ECC) don't say the peripheral, a rule for the whole
# series would be shared with other H7.
IRQS = {
    (f'STM32{chip}', name): irq
    for chip in _H7A
    for name, irq in {'WWDG1': {'WWDG1': 0}, 'RAMECC': {'ECC': 145}}.items()}

# Maximum allowed clock frequencies and supply voltages, all datasheets have the same values.
# Wait states are by the clock of AXI, which is HCLK.
_LIMITS = {'SCALE0': 280, 'SCALE1': 225, 'SCALE2': 160, 'SCALE3': 88}
CLOCKS = {
    f'STM32{chip}': {
        'ref': f'RM0455 4.3.8 (table 16), 6.8.6, {datasheet}',
        'max': {
            'SYSCLK': _LIMITS, 'HCLK': _LIMITS,
            **{f'PCLK{bus}': {
                'SCALE0': 140, 'SCALE1': 112.5, 'SCALE2': 80, 'SCALE3': 44}
               for bus in range(1, 5)}},
        'scales': {
            'SCALE0': {
                'settings': 'PWR.SRDCR.VOS=SCALE0', 'vdd': 1710,
                'description': 'At most 105 °C of the junction'},
            **{f'SCALE{scale}': {'settings': f'PWR.SRDCR.VOS=SCALE{scale}'}
               for scale in (1, 2, 3)}},
        'flash': [
            {'scale': f'SCALE{scale}', 'ACR.LATENCY': latency, 'ACR.WRHIGHFREQ': delay}
            for scale, (latency, delay) in enumerate((
                ([42, 84, 126, 168, 210, 252, 280], [84, 168, 252, 280]),
                ([38, 76, 114, 152, 190, 225], [76, 152, 225]),
                ([34, 68, 102, 136, 160], [68, 136, 160]),
                ([22, 44, 66, 88], [44, 88])))]}
    for chips, datasheet in (
        (_H7A3, 'DS13195 tables 23 and 24'), (_H7B0, 'DS13196 tables 21 and 22'),
        (_H7B3, 'DS13139 tables 23 and 24'))
    for chip in chips}

"""STM32H723, H725, H730, H733 and H735 by RM0468, one silicon (DEV_ID 0x483)

It is a new version of STM32H743, so most peripherals are found by the importer itself.
Only what is different is here, by comparison of RM0468 with RM0433.
"""

# with LDO only, and with SMPS (H730xxQ has its own header)
_LDO = ('H723', 'H730xx', 'H733')
_SMPS = ('H725', 'H730xxQ', 'H735')
_CRYPTO = ('H730xx', 'H730xxQ', 'H733', 'H735')
_H72X = (*_LDO, *_SMPS)

_ADVANCED = (
    'ch1', 'ch2', 'ch34', 'ch56', 'updown', 'slave', 'ts5', 'etr', 'trgo', 'dma',
    'dma_ch2', 'break', 'bkf', 'break2', 'sbif', 'af', 'tisel')

BLOCKS = {
    (f'STM32{chip}', name): (block, features)
    for chips, names in (
        # RM0468 2.2.4, 3.4, 4.9, 6.8, 17.6 and 65.5.7
        (_H72X, {
            'AXI': ('axi_h7_h72x', ()), 'DBGMCU': ('dbgmcu_h7_h72x', ()),
            'DMAMUX1': ('dmamux_h7_h72x', ()), 'FLASH': ('flash_h7_h72x', ()),
            'RAMECC1': ('ramecc_h7_h72x', ()), 'RAMECC2': ('ramecc_h7_h72x_d2', ())}),
        (_LDO, {'PWR': ('pwr_h7_h72x', ('ldo',))}),
        (_SMPS, {'PWR': ('pwr_h7_h72x', ('smps',))}),
        # ADC3 is another one than ADC1 and ADC2, by RM0468 28.6, 28.7, 29.6 and 29.7
        (_H72X, {
            'ADC12_COMMON': ('adc_common_h7_h72x', ()),
            'ADC3': ('adc_g4_h72x', ()),
            'ADC3_COMMON': ('adc_common_h7_h72x_adc3', ())}),
        # bits of bidirectional break inputs, RM0468 43.4, 46.5 and 46.6
        (_H72X, {
            'TIM1': ('tim_v2_advanced_h72x', _ADVANCED),
            'TIM8': ('tim_v2_advanced_h72x', _ADVANCED),
            'TIM15': ('tim_v2_2ch_break_h72x', (
                'ch1', 'ch2', 'slave', 'ts5', 'trgo', 'dma', 'break', 'bkf', 'af',
                'tisel')),
            **{f'TIM{number}': ('tim_v2_1ch_break_h72x', (
                'ch1', 'dma', 'break', 'bkf', 'af', 'tisel')) for number in (16, 17)}}),
        # the same as TIM2, RM0468 44.4, but not its inputs
        (_H72X, {
            f'TIM{number}': ('tim_v2_32b', (
                'ch1', 'ch2', 'ch34', 'updown', 'slave', 'ts5', 'etr', 'trgo', 'dma',
                'dma_ch2', 'af', 'tisel')) for number in (23, 24)}),
        # I2S by table 434 and by features in datasheets (four of them), the macro
        # IS_I2S_ALL_INSTANCE of headers has only SPI1 to SPI3
        (_H72X, {'SPI6': ('spi_v3_16b', ('i2s',))}),
        # table 418
        (_H72X, {
            'UART9': ('usart_v3', ('uart',)),
            'USART10': ('usart_v3', ('uart', 'sync', 'smartcard'))}),
        (_H72X, {
            'CORDIC': ('cordic_v1', ()), 'CRS': ('crs_h7_h72x', ()),
            'DTS': ('dts_v1', ('quick',)), 'ETH': ('eth_h7_h72x', ()),
            'FMAC': ('fmac_v1', ()), 'PSSI': ('pssi_v1', ()), 'RNG': ('rng_v2', ()),
            'RTC': ('rtc_v2_h72x', ()), 'SAI1': ('sai_h7_h72x', ('pdm',)),
            'SAI4': ('sai_h7_h72x', ('pdm',)), 'SPDIFRX': ('spdifrx_h7_h72x', ()),
            'OCTOSPI1': ('octospi_v1', ('refresh', 'maxtran')),
            'OCTOSPI2': ('octospi_v1', ('refresh', 'maxtran')),
            'OCTOSPIM': ('octospim_v1', ('mux',))}),
        (_CRYPTO, {
            'CRYP': ('cryp_f4', ('gcm', 'npblb')), 'HASH': ('hash_f4', ('sha2',)),
            'OTFDEC1': ('otfdec_v1', ()), 'OTFDEC2': ('otfdec_v1', ())}))
    for chip in chips for name, (block, features) in names.items()}

_DMAMUX1_SIGNALS = {
    'DMAMUX1_EVT0': 0, 'DMAMUX1_EVT1': 1, 'DMAMUX1_EVT2': 2, 'LPTIM1_OUT': 3,
    'LPTIM2_OUT': 4, 'LPTIM3_OUT': 5, 'EXTI0': 6, 'TIM12_TRGO': 7}
# tables 226, 227 and 242, the same for all ADC, 16 and 17 are not connected
_ADC = {
    'CFGR.EXTSEL': {
        'TIM1_CC1': 0, 'TIM1_CC2': 1, 'TIM1_CC3': 2, 'TIM2_CC2': 3, 'TIM3_TRGO': 4,
        'TIM4_CC4': 5, 'EXTI11': 6, 'TIM8_TRGO': 7, 'TIM8_TRGO2': 8, 'TIM1_TRGO': 9,
        'TIM1_TRGO2': 10, 'TIM2_TRGO': 11, 'TIM4_TRGO': 12, 'TIM6_TRGO': 13,
        'TIM15_TRGO': 14, 'TIM3_CC4': 15, 'LPTIM1_OUT': 18, 'LPTIM2_OUT': 19,
        'LPTIM3_OUT': 20, 'TIM23_TRGO': 21, 'TIM24_TRGO': 22},
    'JSQR.JEXTSEL': {
        'TIM1_TRGO': 0, 'TIM1_CC4': 1, 'TIM2_TRGO': 2, 'TIM2_CC1': 3, 'TIM3_CC4': 4,
        'TIM4_TRGO': 5, 'EXTI15': 6, 'TIM8_CC4': 7, 'TIM1_TRGO2': 8, 'TIM8_TRGO': 9,
        'TIM8_TRGO2': 10, 'TIM3_CC3': 11, 'TIM3_TRGO': 12, 'TIM3_CC1': 13,
        'TIM6_TRGO': 14, 'TIM15_TRGO': 15, 'LPTIM1_OUT': 18, 'LPTIM2_OUT': 19,
        'LPTIM3_OUT': 20, 'TIM23_TRGO': 21, 'TIM24_TRGO': 22}}
# tables 373 and 374, 4 is not connected
_LPTIM = {
    'CFGR.TRIGSEL': {
        'GPIO': 0, 'RTC_ALARMA': 1, 'RTC_ALARMB': 2, 'RTC_TAMP1': 3, 'RTC_TAMP3': 5,
        'COMP1_OUT': 6, 'COMP2_OUT': 7}}
_WATCHDOGS = {
    'COMP1_OUT': 1, 'COMP2_OUT': 2, 'ADC3_AWD1': 6, 'ADC3_AWD2': 7, 'ADC3_AWD3': 8}

# What isn't here is taken from H743. Peripherals with a block above have no reference, so
# all their constants are here, also the ones which are the same.
VALUES = {
    (f'STM32{chip}', name): values
    for chip in _H72X
    for name, values in {
        'ADC1': _ADC, 'ADC2': _ADC, 'ADC3': _ADC,
        # table 264
        'DAC1': {'CR.TSEL': {
            'SOFTWARE': 0, 'TIM1_TRGO': 1, 'TIM2_TRGO': 2, 'TIM4_TRGO': 3,
            'TIM5_TRGO': 4, 'TIM6_TRGO': 5, 'TIM7_TRGO': 6, 'TIM8_TRGO': 7,
            'TIM15_TRGO': 8, 'LPTIM1_OUT': 11, 'LPTIM2_OUT': 12, 'EXTI9': 13,
            'TIM23_TRGO': 14, 'TIM24_TRGO': 15}},
        # table 287
        'DFSDM1': {'FLTxCR1.JEXTSEL': {
            'TIM1_TRGO': 0, 'TIM1_TRGO2': 1, 'TIM8_TRGO': 2, 'TIM8_TRGO2': 3,
            'TIM3_TRGO': 4, 'TIM4_TRGO': 5, 'TIM16_CC1': 6, 'TIM6_TRGO': 7,
            'TIM7_TRGO': 8, 'TIM23_TRGO': 11, 'TIM24_TRGO': 12, 'EXTI11': 24,
            'EXTI15': 25, 'LPTIM1_OUT': 26, 'LPTIM2_OUT': 27, 'LPTIM3_OUT': 28}},
        # tables 119 and 120
        'DMAMUX1': {
            'CxCR.SYNC_ID': _DMAMUX1_SIGNALS, 'RGxCR.SIG_ID': _DMAMUX1_SIGNALS},
        'LPTIM1': _LPTIM, 'LPTIM2': _LPTIM,
        # table 376
        'LPTIM4': {'CFGR.TRIGSEL': {
            'LPTIM2_OUT': 0, 'LPTIM3_OUT': 1, 'LPTIM5_OUT': 3, 'SAI4_FS_A': 4,
            'SAI4_FS_B': 5}},
        # RM0468 43.4.26, 43.4.28, 43.4.30 and 43.4.31
        'TIM1': {
            'AF1.ETRSEL': {
                'GPIO': 0, 'ADC1_AWD1': 3, 'ADC1_AWD2': 4, 'ADC1_AWD3': 5,
                **_WATCHDOGS},
            'TISEL.TI1SEL': {'GPIO': 0, 'COMP1_OUT': 1}},
        'TIM8': {
            'AF1.ETRSEL': {
                'GPIO': 0, 'ADC2_AWD1': 3, 'ADC2_AWD2': 4, 'ADC2_AWD3': 5,
                **_WATCHDOGS},
            'TISEL.TI1SEL': {'GPIO': 0, 'COMP2_OUT': 1}},
        # RM0468 44.4.25
        'TIM5': {'AF1.ETRSEL': {'GPIO': 0, 'SAI4_FS_A': 1, 'SAI4_FS_B': 2}},
        # RM0468 46.5.20
        'TIM15': {
            'TISEL.TI1SEL': {
                'GPIO': 0, 'TIM2_CH1': 1, 'TIM3_CH1': 2, 'TIM4_CH1': 3, 'LSE': 4,
                'CSI': 5, 'MCO2': 6},
            'TISEL.TI2SEL': {'GPIO': 0, 'TIM2_CH2': 1, 'TIM3_CH2': 2, 'TIM4_CH2': 3}},
        # RM0468 46.6.18 and 46.6.20
        'TIM16': {'TISEL.TI1SEL': {'GPIO': 0, 'LSI': 1, 'LSE': 2, 'RTC_WKUP': 3}},
        'TIM17': {'TISEL.TI1SEL': {'GPIO': 0, 'HSE_1MHZ': 2, 'MCO1': 3}},
        # RM0468 44.4.26 and 44.4.32
        'TIM23': {
            'AF1.ETRSEL': {'GPIO': 0, 'COMP1_OUT': 1, 'COMP2_OUT': 2},
            'TISEL.TI4SEL': {
                'GPIO': 0, 'COMP1_OUT': 1, 'COMP2_OUT': 2, 'COMP1_OR_COMP2': 3}},
        # RM0468 44.4.27 and 44.4.33
        'TIM24': {
            'AF1.ETRSEL': {
                'GPIO': 0, 'SAI4_FS_A': 1, 'SAI4_FS_B': 2, 'SAI1_FS_A': 3,
                'SAI1_FS_B': 4},
            'TISEL.TI1SEL': {
                'GPIO': 0, 'FDCAN1_TMP': 1, 'FDCAN1_RTP': 2, 'FDCAN1_SOC': 3}},
    }.items()}

# r1p2 only by the headers, RM0468 doesn't say it. The rest is as in H743, RM0468 19.1.1 has
# the same calibration of SysTick. Sizes of TCM are the ones after delivery
# (TCM_AXI_SHARED = 0).
CORES = {
    line: ('STM32H743', {
        'SCB': {'reset_value': {
            'CPUID': 0x411FC272, 'ID_MMFR0': 0x00110030, 'ITCMCR': 0x0000003B,
            'DTCMCR': 0x00000043, 'AHBPCR': 0x00000007}}})
    for line in ('H723', 'H725', 'H730', 'H733', 'H735')}

# Version 2.2 of the file for the same silicon. The one of H725 is 2.1 and doesn't have the
# interrupt HASH_RNG, which all MCUs have in RM0468 (table 140), also without HASH.
NEWER_SVD = {'STM32H725': 'STM32H723'}

# Tables of general operating conditions and of supply voltages, all datasheets have the same
# values. The LL driver has 200, 150 and 85 MHz as SYSCLK of SCALE1 to SCALE3, they are limits
# of HCLK. SCALE0 is a value of VOS, there is no over-drive as in H743.
CLOCKS = {
    f'STM32{chip}': {
        'ref': f'RM0468 4.3.8 (table 16), 6.6.2, {datasheet}',
        'max': {
            'SYSCLK': {'SCALE0': 550, 'SCALE1': 400, 'SCALE2': 300, 'SCALE3': 170},
            'HCLK': {'SCALE0': 275, 'SCALE1': 200, 'SCALE2': 150, 'SCALE3': 85},
            **{f'PCLK{bus}': {
                'SCALE0': 137.5, 'SCALE1': 100, 'SCALE2': 75, 'SCALE3': 42.5}
               for bus in range(1, 5)}},
        'scales': {
            'SCALE0': {
                'settings': 'PWR.D3CR.VOS=SCALE0', 'vdd': 1700, 'description': (
                    'At most 105 °C of the junction. SYSCLK over 520 MHz only with'
                    ' FLASH.OPTSR2_CUR.CPUFREQ_BOOST'
                    + (', VDD of 2.2 V when SMPS supplies the core'
                       if chip in _SMPS else ''))},
            **{f'SCALE{scale}': {'settings': f'PWR.D3CR.VOS=SCALE{scale}'}
               for scale in (1, 2, 3)}},
        # by the clock of AXI, which is HCLK
        'flash': [
            {'scale': f'SCALE{scale}', 'ACR.LATENCY': limits, 'ACR.WRHIGHFREQ': limits}
            for scale, limits in enumerate((
                [70, 140, 210, 275], [67, 133, 200], [50, 100, 150], [35, 70, 85]))]}
    for chips, datasheet in (
        (('H723',), 'DS13313 tables 12 and 13'),
        (('H725',), 'DS13311 tables 13 and 14'),
        (('H730xx', 'H730xxQ'), 'DS13315 tables 12 and 13'),
        (('H733',), 'DS13314 tables 12 and 13'),
        (('H735',), 'DS13312 tables 13 and 14'))
    for chip in chips}

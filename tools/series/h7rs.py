"""Rules of STM32H7R3, H7R7, H7S3 and H7S7 by RM0477, one silicon (DEV_ID 0x485)

It is a Cortex-M7 with peripherals which are mostly the ones of H5 and U5, not of other H7. Only
64 KB of FLASH are inside, the program runs from external memories. CRYP, SAES and MCE are only in
H7Sx (RM0477 4.7, 36, 37, 39), LTDC and GPU2D with its ICACHE only in H7x7 (RM0477 16, 17, 33,
DS14359 table 2). The same table has GFXMMU only in H7x7, too, but headers and STM32_open_pin_data
have it in all of them and RM0477 14 has no exception, so it is in all.
"""

_H7RS = ('H7R3', 'H7R7', 'H7S3', 'H7S7')
_CRYPTO = ('H7S3', 'H7S7')
_GRAPHICS = ('H7R7', 'H7S7')

_GENERAL = ('ch1', 'ch2', 'ch34', 'updown', 'slave', 'etr', 'trgo', 'dma', 'dma_ch2', 'occs')
_USART = ('uart', 'sync', 'smartcard')

# no described chip is of this series, so all peripherals are here
BLOCKS = {
    (f'STM32{chip}', name): (block, features)
    for chips, names in (
        # RM0477 2.2.4, 3.6, 5.9, 6.8, 7.8, 8.5, 20.6 and 66.8
        (_H7RS, {
            'AXI': ('axi_h7_h7rs', ()), 'RAMECC1': ('ramecc_h7_h7rs', ()),
            'RAMECC2': ('ramecc_h7_h7rs_d2', ()), 'FLASH': ('flash_h7rs', ()),
            'PWR': ('pwr_h7rs', ()), 'RCC': ('rcc_h7rs', ()), 'SBS': ('sbs_h7rs', ()),
            'EXTI': ('exti_h7rs', ()), 'DBGMCU': ('dbgmcu_h5_h7rs', ())}),
        # RM0477 9.7, 10.4, 12.8, 13.8, 14.5, 15.5, 18.5, 21.4, 22.4, 23.7 and 26.4
        (_H7RS, {
            'CRS': ('crs_h7_h7rs', ()),
            **{f'GPIO{port}': ('gpio_v2', ('brr', 'lckr', 'afr')) for port in 'ABCDEFGHMNOP'},
            'GPDMA1': ('gpdma_v1_h7rs', ()), 'HPDMA1': ('hpdma_v1', ()),
            'GFXMMU': ('gfxmmu_v1_h7rs', ()), 'DMA2D': ('dma2d_h7', ()),
            'GFXTIM': ('gfxtim_v1', ()), 'CRC': ('crc_v3', ()), 'CORDIC': ('cordic_v1', ()),
            'FMC': ('fmc_h7', ()),
            'DLYB_SDMMC1': ('dlyb_v1', ()), 'DLYB_SDMMC2': ('dlyb_v1', ())}),
        # RM0477 24.7, 25.6, 27.7, 27.8, 28.6, 29.5, 30.8, 31.10, 32.5, 34.5, 35.7, 38.6 and 40.7
        (_H7RS, {
            'XSPI1': ('xspi_v1', ()), 'XSPI2': ('xspi_v1', ()), 'XSPIM': ('octospim_v2', ()),
            'ADC1': ('adc_g4_h7rs', ()), 'ADC2': ('adc_g4_h7rs', ('vddcore',)),
            'ADC12_COMMON': ('adc_common_g4', ()), 'DTS': ('dts_v1_h7rs', ('quick',)),
            'VREFBUF': ('vrefbuf_h7_h7rs', ()), 'ADF1': ('adf_v1', ()),
            'DCMIPP': ('dcmipp_v1', ()), 'PSSI': ('pssi_v1_h7rs', ()),
            'JPEG': ('jpeg_v1_u5', ()), 'RNG': ('rng_v2_u5', ()), 'HASH': ('hash_f4_u3', ()),
            'PKA': ('pka_v1_wba', ())}),
        # RM0477 36.8, 37.8 and 39.6, only MCE1 has contexts (table 358)
        (_CRYPTO, {
            'SAES': ('saes_v1_h7rs', ()), 'CRYP': ('cryp_f4_h7rs', ('gcm', 'npblb')),
            'MCE1': ('mce_v1', ('context',)), 'MCE2': ('mce_v1', ()), 'MCE3': ('mce_v1', ())}),
        # RM0477 16, 17.7 and 33.7, the manual has no registers of GPU2D
        (_GRAPHICS, {
            'LTDC': ('ltdc_v1', ()), 'GPU2D': ('gpu2d_v1', ()), 'ICACHE': ('icache_v1', ())}),
        # RM0477 41.6, 42.5, 43.4, 44.7, 44.8, 45.7 and 45.8
        (_H7RS, {
            'TIM1': ('tim_v3_advanced_u5', (
                'ch1', 'ch2', 'ch34', 'ch56', 'updown', 'slave', 'etr', 'trgo', 'dma',
                'dma_ch2', 'break', 'break2', 'sbif')),
            **{f'TIM{number}': ('tim_v3_32b_u5', _GENERAL) for number in (2, 3, 4, 5)},
            **{f'TIM{number}': ('tim_v3_basic_g4', ('trgo', 'dma')) for number in (6, 7)},
            **{f'TIM{number}': ('tim_v3_2ch_h5', ('ch1', 'ch2', 'slave', 'trgo'))
               for number in (9, 12)},
            **{f'TIM{number}': ('tim_v3_1ch_h5', ('ch1',)) for number in (13, 14)},
            'TIM15': ('tim_v3_2ch_break_u5', (
                'ch1', 'ch2', 'slave', 'trgo', 'dma', 'dma_ch2', 'break')),
            **{f'TIM{number}': ('tim_v3_1ch_break_h5', ('ch1', 'dma', 'break'))
               for number in (16, 17)}}),
        # RM0477 46.7 (table 478), 47.6, 48.7, 49.6 and 50.6
        (_H7RS, {
            **{f'LPTIM{number}': ('lptim_v2_u5', ('encoder',)) for number in (1, 2, 3)},
            **{f'LPTIM{number}': ('lptim_v2_basic_u5', ()) for number in (4, 5)},
            'WWDG': ('wwdg_v2', ()), 'IWDG': ('iwdg_v3_u0', ()),
            'RTC': ('rtc_v3_h5_h503', ()), 'TAMP': ('tamp_v1_h7rs', ())}),
        # RM0477 51.9, 53.8 (tables 557 and 558), 54.7, 55.11 (table 578) and 56.6 (table 589)
        (_H7RS, {
            **{f'I2C{number}': ('i2c_v2_u5', ('wakeup', 'smbus')) for number in (1, 2, 3)},
            **{f'USART{number}': ('usart_v3', _USART) for number in (1, 2, 3)},
            **{f'UART{number}': ('usart_v3', ('uart',)) for number in (4, 5, 7, 8)},
            'LPUART1': ('lpuart_v3', ()),
            **{f'SPI{number}': ('spi_v4', ('i2s',)) for number in (1, 2, 3, 6)},
            **{f'SPI{number}': ('spi_v4_16b', ()) for number in (4, 5)},
            'SAI1': ('sai_h7_l5', ('pdm',)), 'SAI2': ('sai_h7_l5', ())}),
        # RM0477 57.5, 58.4, 59.10, 60.4, 61.15, 62.14, 63.8, 64.11 and 65.7
        (_H7RS, {
            'SPDIFRX': ('spdifrx_h7_h72x', ()), 'MDIOS': ('mdios_v1', ()),
            'SDMMC1': ('sdmmc_v3', ()), 'SDMMC2': ('sdmmc_v3', ()),
            'FDCAN1': ('fdcan_v1', ('ckdiv',)), 'FDCAN2': ('fdcan_v1', ()),
            'OTG_FS': ('otg_fs_h7rs', ()), 'OTG_HS': ('otg_hs_u5', ()),
            'UCPD1': ('ucpd_v1_u5', ()), 'ETH': ('eth_h7', ()), 'CEC': ('cec_v2', ())}))
    for chip in chips for name, (block, features) in names.items()}

# RM0477 10.4, 64.11.4 and 66.8.4, IDCODE is only DEV_ID
RESET_VALUES = {
    (f'STM32{chip}', name): values
    for chip in _H7RS
    for name, values in {
        'GPIOA': {'MODER': 0xABFFFFFF, 'OSPEEDR': 0x0C000000, 'PUPDR': 0x64000000},
        'GPIOB': {'MODER': 0xFFFFFEBF, 'OSPEEDR': 0x000000C0, 'PUPDR': 0x00000100},
        **{f'GPIO{port}': {'MODER': 0xFFFFFFFF} for port in 'CDEFGHMNOP'},
        'ETH': {'MACVR': 0x00003242},
    }.items()}


def _numbered(names, first=0):
    """Constants {name: number}, _ is a number without a name"""
    return {
        name: number for number, name in enumerate(names.split(), first) if name != '_'}


# RM0477 table 229, the same for both ADC
_ADC = {
    'CFGR.EXTSEL': _numbered(
        'TIM1_CC1 TIM1_CC2 TIM1_CC3 TIM2_CC2 TIM3_TRGO TIM4_CC4 EXTI11 TIM12_TRGO TIM9_TRGO'
        ' TIM1_TRGO TIM1_TRGO2 TIM2_TRGO TIM4_TRGO TIM6_TRGO TIM15_TRGO TIM3_CC4 _ _'
        ' LPTIM1_CH1 LPTIM2_CH1 LPTIM3_CH1'),
    'JSQR.JEXTSEL': _numbered(
        'TIM1_TRGO TIM1_CC4 TIM2_TRGO TIM2_CC1 TIM3_CC4 TIM4_TRGO EXTI15 TIM9_CC1 TIM1_TRGO2'
        ' TIM12_TRGO TIM9_TRGO TIM3_CC3 TIM3_TRGO TIM3_CC1 TIM6_TRGO TIM15_TRGO _ _'
        ' LPTIM1_CH2 LPTIM2_CH2 LPTIM3_CH1')}


def _existing(items, chip):
    """Constants without the ones of graphics where it isn't

    They are the last ones, so chips with it can include the ones without it.
    """
    def _is_graphics(name):
        return name.startswith(('LTDC_', 'GPU2D_'))

    return {
        name: number for name, number in sorted(
            items.items(), key=lambda item: (_is_graphics(item[0]), item[1]))
        if chip in _GRAPHICS or not _is_graphics(name)}


# RM0477 table 434 has DCMI_HSYNC, DCMI_VSYNC and DSI_TE, these MCUs have DCMIPP and no DSI. The
# HAL driver has DCMIPP and GFXTIM_TE there.
_ETR = {
    'TIM2': (
        'GPIO DCMIPP_HSYNC LTDC_HSYNC _ SAI1_FS_A SAI1_FS_B GFXTIM_TE DCMIPP_VSYNC LTDC_VSYNC'
        ' _ TIM3_ETR TIM4_ETR TIM5_ETR ETH_PPS'),
    'TIM3': (
        'GPIO DCMIPP_HSYNC LTDC_HSYNC _ _ _ GFXTIM_TE DCMIPP_VSYNC LTDC_VSYNC TIM2_ETR _'
        ' TIM4_ETR TIM5_ETR ETH_PPS'),
    'TIM4': (
        'GPIO DCMIPP_HSYNC LTDC_HSYNC _ _ _ GFXTIM_TE DCMIPP_VSYNC LTDC_VSYNC TIM2_ETR'
        ' TIM3_ETR _ TIM5_ETR'),
    'TIM5': (
        'GPIO SAI2_FS_A SAI2_FS_B DCMIPP_HSYNC LTDC_HSYNC _ GFXTIM_TE DCMIPP_VSYNC LTDC_VSYNC'
        ' TIM2_ETR TIM3_ETR TIM4_ETR')}
# RM0477 table 429
_TI1_BY_ETH = {'TISEL.TI1SEL': {'GPIO': 0, 'ETH_PPS': 1}}
# RM0477 table 257 and descriptions of the fields in 30.8
_ADF_TRIGGERS = {'TRGO': 0, 'EXTI15': 2}
# RM0477 table 483
_LPTIM_TRIGGERS = _numbered('GPIO RTC_ALARMA RTC_ALARMB RTC_TAMP1 RTC_TAMP2 RTC_TAMP3')
_HPDMA_CHANNELS = ' '.join(f'HPDMA1_CH{number}_TC' for number in range(16))
_GPDMA_CHANNELS = ' '.join(f'GPDMA1_CH{number}_TC' for number in range(16))

_VALUES = {
    # RM0477 table 94
    'GPDMA1': {'CxTR2.TRIGSEL': _numbered(
        f'{_HPDMA_CHANNELS} LPTIM1_CH1 LPTIM1_CH2 LPTIM2_CH1 LPTIM2_CH2 LPTIM3_CH1 LPTIM3_CH2'
        f' LPTIM4_OUT LPTIM5_OUT EXTI0 RTC_WKUP LPUART1_WKUP _ SPI6_IT {_GPDMA_CHANNELS}'
        ' TIM1_TRGO TIM1_TRGO2 TIM2_TRGO TIM3_TRGO TIM4_TRGO TIM5_TRGO TIM6_TRGO TIM7_TRGO'
        ' TIM9_TRGO TIM12_TRGO TIM15_TRGO')},
    # RM0477 table 106. Events of GFXTIM have numbers 1 to 4 in its chapter and in the LL driver,
    # the table has 0 to 3.
    'HPDMA1': {'CxTR2.TRIGSEL': _numbered(
        'DCMIPP_P0FRAME DCMIPP_P0HSYNC DCMIPP_P0LINE DCMIPP_P0VSYNC DMA2D_CTC DMA2D_TC DMA2D_TW'
        ' JPEG_EOC JPEG_IFNF JPEG_IFT JPEG_OFNE JPEG_OFT LTDC_LI GPU2D_FLAG0 GPU2D_FLAG1'
        ' GPU2D_FLAG2 GPU2D_FLAG3 GFXTIM_EV4 GFXTIM_EV3 GFXTIM_EV2 GFXTIM_EV1'
        f' {_GPDMA_CHANNELS} {_HPDMA_CHANNELS}')},
    'ADC1': _ADC, 'ADC2': _ADC,
    'ADF1': {'CKGCR.TRGSRC': _ADF_TRIGGERS, 'DFLTxCR.TRGSRC': _ADF_TRIGGERS},
    # RM0477 table 411
    'TIM1': {'AF1.ETRSEL': _numbered(
        'GPIO _ _ ADC1_AWD1 ADC1_AWD2 ADC1_AWD3 ADC2_AWD1 ADC2_AWD2 ADC2_AWD3')},
    'TIM2': {**_TI1_BY_ETH, 'AF1.ETRSEL': _numbered(_ETR['TIM2'])},
    'TIM3': {**_TI1_BY_ETH, 'AF1.ETRSEL': _numbered(_ETR['TIM3'])},
    'TIM4': {'AF1.ETRSEL': _numbered(_ETR['TIM4'])},
    'TIM5': {'AF1.ETRSEL': _numbered(_ETR['TIM5'])},
    # RM0477 table 452
    'TIM9': {'TISEL.TI1SEL': {'GPIO': 0, 'MCO1': 4, 'MCO2': 5}},
    'TIM12': {'TISEL.TI1SEL': _numbered(
        'GPIO SPDIFRX_FRAME_SYNC HSI_DIV1024 CSI_DIV128 MCO1 MCO2')},
    # RM0477 tables 464 and 465
    'TIM15': {
        'TISEL.TI1SEL': _numbered('GPIO TIM2_CH1 TIM3_CH1 TIM4_CH1 MCO1 MCO2'),
        'TISEL.TI2SEL': _numbered('GPIO TIM2_CH2 TIM3_CH2 TIM4_CH2')},
    'TIM16': {'TISEL.TI1SEL': {'GPIO': 0, 'RTC_WKUP': 3}},
    'TIM17': {'TISEL.TI1SEL': {'GPIO': 0, 'SPDIFRX_FRAME_SYNC': 1}},
    # RM0477 tables 483 to 488
    'LPTIM1': {
        'CFGR.TRIGSEL': _LPTIM_TRIGGERS, 'CFGR2.IC2SEL': {'GPIO': 0, 'LSI': 1, 'LSE': 2}},
    'LPTIM2': {
        'CFGR.TRIGSEL': _LPTIM_TRIGGERS,
        'CFGR2.IC2SEL': {'GPIO': 0, 'HSI_DIV1024': 1, 'CSI_DIV128': 2}},
    'LPTIM3': {'CFGR.TRIGSEL': _numbered(
        'GPIO _ LPTIM2_CH1 LPTIM4_OUT LPTIM5_OUT SAI1_FS_A SAI1_FS_B')},
    'LPTIM4': {'CFGR.TRIGSEL': _numbered(
        'GPIO LPTIM2_CH1 _ LPTIM3_CH1 LPTIM5_OUT SAI2_FS_A SAI2_FS_B')},
    'LPTIM5': {'CFGR.TRIGSEL': _numbered('GPIO LPTIM2_CH1 LPTIM3_CH1 _ LPTIM4_OUT')}}
VALUES = {
    (f'STM32{chip}', name): {
        field: _existing(items, chip) for field, items in values.items()}
    for chip in _H7RS for name, values in _VALUES.items()}

# r1p2 is only by the headers, as in H72x. ITCM and DTCM have 64 KB after delivery (RM0477 2.4),
# their registers and AHBPCR are computed by it as in H743, the manual doesn't have them. ETM and
# CTI have the same addresses (RM0477 66.9), SysTick the same calibration (RM0477 19.1.1).
CORES = {
    line: ('STM32H743', {
        'SCB': {
            'reset_value': {
                'CPUID': 0x411FC272, 'ID_MMFR0': 0x00110030, 'ITCMCR': 0x0000003B,
                'DTCMCR': 0x0000003B, 'AHBPCR': 0x00000007},
            'unverified': True}})
    for line in _H7RS}

# RM0477 table 142, PVD_PVM are lines of EXTI as in U5
IRQ_OWNERS = {
    ('h7rs', 'PVD_PVM'): ('EXTI',), ('h7rs', 'RAMECC'): ('RAMECC1', 'RAMECC2'),
    ('h7rs', 'ADC1_2'): ('ADC1', 'ADC2'), ('h7rs', 'WKUP'): ('PWR',)}
IRQ_NAMES = {'WAKEUP_PIN': 'WKUP'}

# I3C1 has the same address as I2C1, the option bit FLASH.OBW2SR.I2C_NI3C selects one of them
# (RM0477 5.9.34). The format can't have two peripherals at one address, so only I2C1 is there.
MISSING = {f'STM32{chip}': ('I3C1',) for chip in _H7RS}
# RM0477 table 142, interrupts of I3C1 have no owner then
IRQS = {
    (f'STM32{chip}', 'I2C1'): {'I3C1_EV': False, 'I3C1_ER': False, 'I3C1_WKUP': False}
    for chip in _H7RS}

# RM0477 2.2.4 and table 7. Headers have only ports of AXI (below), and GPU2D only as a number.
BASES = {
    **{(f'STM32{chip}', 'AXI'): 0xBFF00000 for chip in _H7RS},
    **{(f'STM32{chip}', 'GPU2D'): 0x52014000 for chip in _GRAPHICS}}

# headers have an instance for each port of AXI, and for regions and contexts of MCE
HEADER_NAMES = {'h7rs': {
    'USB_OTG_FS': 'OTG_FS', 'USB_OTG_HS': 'OTG_HS',
    **{f'AXIM_AMIB_{number}': 'AXI' for number in range(1, 11)},
    **{f'AXIM_ASIB_{number}': 'AXI' for number in range(1, 12)},
    **{f'MCE{number}_REGION1': f'MCE{number}' for number in (1, 2, 3)},
    'MCE1_CONTEXT1': 'MCE1'}}

NOTES = {
    f'STM32{chip}': (
        'I3C1 is left out: it has the address of I2C1, the option bit FLASH.OBW2SR.I2C_NI3C'
        ' selects one of them.')
    for chip in _H7RS}

# Limits are without ECC of RAM and caches. With it (FLASH.OBW2SR.ECC_ON_SRAM, on after delivery)
# the core has only 400 MHz (VOS high) or 300 MHz (VOS low). PCLK5 can't be in the format, it has
# the limit of other APB. Wait states are by the clock of AXI, which is HCLK.
CLOCKS = {
    f'STM32{chip}': {
        'ref': f'RM0477 5.3.7 (table 29), 6.8, {datasheet}',
        'max': {
            'SYSCLK': {'HIGH': 600, 'LOW': 400}, 'HCLK': {'HIGH': 300, 'LOW': 200},
            **{f'PCLK{bus}': {'HIGH': 150, 'LOW': 100} for bus in (1, 2, 4)}},
        'scales': {
            'HIGH': {
                'settings': 'PWR.CSR4.VOS=HIGH', 'description': (
                    'At most 105 °C of the junction. ECC of RAM must be off, with it SYSCLK is'
                    ' at most 400 MHz')},
            'LOW': {
                'settings': 'PWR.CSR4.VOS=LOW', 'description': (
                    'ECC of RAM must be off, with it SYSCLK is at most 300 MHz')}},
        'flash': [
            {'scale': 'HIGH', 'ACR.LATENCY': [40, 80, 120, 160, 200, 240, 280, 300],
             'ACR.WRHIGHFREQ': [80, 160, 240, 300]},
            {'scale': 'LOW', 'ACR.LATENCY': [36, 72, 108, 144, 180, 200],
             'ACR.WRHIGHFREQ': [72, 144, 200]}]}
    for chip, datasheet in (
        ('H7R3', 'DS14360 table 24'), ('H7R7', 'DS14360 table 24'),
        ('H7S3', 'DS14359 table 26'), ('H7S7', 'DS14359 table 26'))}

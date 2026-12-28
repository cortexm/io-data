"""Rules of STM32H7P4 and H7P5 by RM0533, one silicon (DEV_ID 0x47B)

It is a Cortex-M7 with two banks of FLASH, but its peripherals are newer than the ones of other
H7: the bus is the one of H7R and H7S, timers are as in C5, ADC, DAC and comparators are shared
with G5. H7P5 has also NPU, which has no registers in the manual, so it is only a bit of RCC and
DBGMCU here. Pins are by descriptors in the pack of ST.
"""

_H7P = ('H7P4', 'H7P5')

_GENERAL = (
    'ch1', 'ch2', 'ch34', 'updown', 'index', 'slave', 'etr', 'trgo', 'dma', 'dma_ch2')
_BREAK = ('break', 'sbif', 'comp2', 'comp34', 'tim20', 'play')
_USART = ('uart', 'sync', 'smartcard')
_COMPARATORS = range(1, 9)


def _blocks(chip):
    """Peripherals of one chip"""
    npu = ('npu',) if chip == 'H7P5' else ()
    return {
        # RM0533 2.2.4, 4.6, 5.9, 6.8, 7.8, 10.5, 16.6 and 52.9
        'AXI': ('axi_h7_h7p', ()), 'RAMECC1': ('ramecc_h7_h7p', ()),
        'RAMECC2': ('ramecc_h7_h7p_d2', ()), 'FLASH': ('flash_h7p', ()),
        'PWR': ('pwr_h7p', ()), 'RCC': ('rcc_h7p', npu), 'SBS': ('sbs_h7p', ()),
        'EXTI': ('exti_h7p', ()), 'DBGMCU': ('dbgmcu_h5_h7p', npu),
        # RM0533 8.7, 9.4, 12.8, 13.8, 17.4, 18.4, 19.4, 20.7, 21.7 to 21.9, 22.7, 23.10 and 24.5
        'CRS': ('crs_f0', ()),
        **{f'GPIO{port}': ('gpio_v2', ('brr', 'lckr', 'afr')) for port in 'ABCDEFGHI'},
        'HPDMA1': ('hpdma_v1_h7p', ()), 'GPDMA1': ('gpdma_v1_h7p', ()),
        'CRC': ('crc_v3_u0', ()), 'CORDIC': ('cordic_v1', ()), 'FMAC1': ('fmac_v1', ()),
        'HSP1': ('hsp_v1', ()), 'FMC': ('fmc_h7', ()), 'XSPI1': ('octospi_v1_h7p', ('refresh',)),
        'SDMMC1': ('sdmmc_v3', ()), 'DLYB_XSPI1': ('dlyb_v1', ()),
        'DLYB_SDMMC1': ('dlyb_v1', ()),
        # RM0533 25.6, 25.7, 26.6, 27.7, 28.5, 29.8, 30.8, 31.7 and 32.6
        **{f'ADC{number}': ('adc_h7_h7p', ()) for number in (1, 2, 3, 4)},
        'ADC12_COMMON': ('adc_common_h7_h7p', ('dual', 'vbat')),
        'ADC34_COMMON': ('adc_common_h7_h7p', ('dual', 'vbat')),
        'DTS': ('dts_v1_h7rs', ('quick',)),
        **{f'DAC{number}': ('dac_g4_h7p', ()) for number in (1, 2, 3, 4)},
        'VREFBUF': ('vrefbuf_u5_h7p', ()),
        **{f'COMP{number}': ('comp_h7p', ()) for number in _COMPARATORS},
        'ADF1': ('adf_v1', ()), 'RNG': ('rng_v3_h5', ()), 'HASH': ('hash_f4_u3', ()),
        # RM0533 33.5, 34.6, 35.5, 36.4, 37.7, 37.8, 38.7 and 38.8
        'HRTIM1': ('hrtim_v2', ('sync',)), 'HRTIM2': ('hrtim_v2', ('sync',)),
        **{f'TIM{number}': ('tim_v4_advanced_h7p', (
            *_GENERAL, 'ch56', *_BREAK, 'break2', 'hrtim', 'hrtim2')) for number in (1, 8, 20)},
        **{f'TIM{number}': ('tim_v4_32b', _GENERAL) for number in (2, 3, 4, 5)},
        **{f'TIM{number}': ('tim_v4_basic', ('trgo', 'dma')) for number in (6, 7)},
        **{f'TIM{number}': ('tim_v4_2ch', ('ch1', 'ch2', 'slave', 'trgo'))
           for number in (9, 12)},
        **{f'TIM{number}': ('tim_v4_1ch', ('ch1',)) for number in (10, 11, 13, 14)},
        'TIM15': ('tim_v4_2ch_break_h7p', (
            'ch1', 'ch2', 'updown', 'slave', 'trgo', 'dma', 'dma_ch2', *_BREAK)),
        **{f'TIM{number}': ('tim_v4_1ch_break_h7p', ('ch1', 'updown', 'dma', *_BREAK))
           for number in (16, 17)},
        # RM0533 39.7 (table 452), 40.7, 41.6, 42.6 and 43.6
        **{f'LPTIM{number}': ('lptim_v2_u5', ('encoder',)) for number in (1, 2, 3)},
        **{f'LPTIM{number}': ('lptim_v2_basic_u5', ()) for number in (4, 5)},
        'IWDG': ('iwdg_v3_u0', ()), 'WWDG': ('wwdg_v2', ()), 'RTC': ('rtc_v3_h7p', ()),
        'TAMP': ('tamp_v1_h7p', ()),
        # RM0533 44.9 (table 499), 45.16, 46.8 (tables 532 and 533), 47.7, 48.11 (table 553),
        # 49.4, 50.15 and 51.8
        **{f'I2C{number}': ('i2c_v2_h7p', ('wakeup', 'smbus')) for number in (1, 2, 3)},
        'I3C1': ('i3c_v2', ()),
        **{f'USART{number}': ('usart_v3', _USART) for number in (1, 2, 3, 6, 10)},
        **{f'UART{number}': ('usart_v3', ('uart',)) for number in (4, 5, 7, 8, 9)},
        'LPUART1': ('lpuart_v3', ()),
        **{f'SPI{number}': ('spi_v4', ('i2s', 'drds')) for number in (1, 2, 3)},
        **{f'SPI{number}': ('spi_v4_16b', ('drds',)) for number in (4, 5, 6)},
        'FDCAN1': ('fdcan_v1', ('ckdiv',)), 'FDCAN2': ('fdcan_v1', ()),
        'FDCAN3': ('fdcan_v1', ()), 'OTG_FS': ('otg_fs_h7p', ()), 'UCPD1': ('ucpd_v1_h5e5', ())}


BLOCKS = {
    (f'STM32{chip}', name): rule for chip in _H7P for name, rule in _blocks(chip).items()}

# RM0533 9.4
RESET_VALUES = {
    (f'STM32{chip}', name): values
    for chip in _H7P
    for name, values in {
        'GPIOA': {'MODER': 0xABFFFFFF, 'OSPEEDR': 0x0C000000, 'PUPDR': 0x64000000},
        'GPIOB': {'MODER': 0xFFFFFEBF, 'OSPEEDR': 0x000000C0, 'PUPDR': 0x00000100},
        **{f'GPIO{port}': {'MODER': 0xFFFFFFFF} for port in 'CDEFGH'},
        'GPIOI': {'MODER': 0x000303FF}}.items()}


def _numbered(names, first=0):
    """Constants {name: number}, _ is a number without a name"""
    return {
        name: number for number, name in enumerate(names.split(), first) if name != '_'}


def _by_option(name, number, other):
    """Trigger which a bit of the option register can replace by another one"""
    return {name: {'value': number, 'description': f'{other} by a bit of OR'}}


_COMP = {f'COMP{number}_OUT': number for number in _COMPARATORS}
_CLEAR = {f'COMP{number}_OUT': number - 1 for number in _COMPARATORS}
_HRTIM = ' '.join(f'HRTIM{unit}_ADCTRG{number}' for unit in (1, 2) for number in range(1, 7))

# RM0533 table 241, ADC1 and ADC2 have one set of triggers, ADC3 and ADC4 another one
_ADC12 = {
    'CFGR1.EXTSEL': {
        **_numbered('EXTI11 TIM1_CC1 TIM1_CC2 TIM1_CC3 TIM1_TRGO TIM1_TRGO2 TIM2_CC2 TIM2_TRGO'),
        **_by_option('TIM3_CC4', 8, 'TIM4_CC4'), **_by_option('TIM3_TRGO', 9, 'TIM4_TRGO'),
        **_numbered(
            'TIM6_TRGO TIM8_TRGO TIM8_TRGO2 TIM9_TRGO TIM15_TRGO TIM20_CC1 TIM20_CC2 TIM20_TRGO'
            f' TIM20_TRGO2 LPTIM1_CH1 {_HRTIM}', 10)},
    'JSQR.JEXTSEL': {
        **_numbered(
            'EXTI15 TIM1_CC4 TIM1_TRGO TIM1_TRGO2 TIM2_CC1 TIM2_TRGO TIM3_CC1 TIM3_CC3 TIM3_CC4'),
        **_by_option('TIM3_TRGO', 9, 'TIM4_TRGO'),
        **_numbered(
            'TIM7_TRGO TIM8_CC4 TIM8_TRGO TIM8_TRGO2 TIM12_TRGO TIM15_TRGO _ TIM20_TRGO'
            f' TIM20_TRGO2 LPTIM1_CH2 {_HRTIM}', 10)}}
_ADC34 = {
    'CFGR1.EXTSEL': {
        **_numbered('EXTI2 TIM1_CC3 TIM1_TRGO TIM1_TRGO2 TIM2_CC1 TIM2_CC3 TIM2_TRGO TIM3_CC1'),
        **_by_option('TIM3_CC2', 8, 'TIM4_CC1'), **_by_option('TIM3_TRGO', 9, 'TIM4_TRGO'),
        **_numbered(
            'TIM6_TRGO TIM8_CC1 TIM8_TRGO TIM8_TRGO2 TIM9_TRGO TIM15_TRGO TIM20_CC1 TIM20_TRGO'
            f' TIM20_TRGO2 LPTIM1_CH1 {_HRTIM}', 10)},
    'JSQR.JEXTSEL': {
        **_numbered(
            'EXTI3 TIM1_CC3 TIM1_CC4 TIM1_TRGO TIM1_TRGO2 TIM2_TRGO TIM3_TRGO TIM7_TRGO'),
        **_by_option('TIM8_CC2', 8, 'TIM4_CC3'), **_by_option('TIM8_CC4', 9, 'TIM4_TRGO'),
        **_numbered(
            'TIM8_TRGO TIM8_TRGO2 TIM12_TRGO TIM15_TRGO TIM16_CC1 TIM17_CC1 TIM20_CC2 TIM20_TRGO'
            f' TIM20_TRGO2 LPTIM1_CH2 {_HRTIM}', 10)}}


def _dac(odd):
    """RM0533 table 265. TSEL has only 4 bits, the highest one is in another field"""
    def _hrtim(unit, name):
        return ' '.join(f'HRTIM{unit}_DAC_{name}_TRG{number}' for number in range(1, 7))

    trigger = _numbered(
        'SOFTWARE TIM1_TRGO TIM6_TRGO TIM7_TRGO TIM8_TRGO TIM9_TRGO TIM12_TRGO TIM15_TRGO'
        ' TIM20_TRGO _ _ LPTIM1_CH1 EXTI9 _ HRTIM1_DACTRG1 HRTIM1_DACTRG2 HRTIM1_DACTRG3'
        f' {_hrtim(1, "RESET")} {_hrtim(2, "RESET")}'
        ' HRTIM2_DACTRG1 HRTIM2_DACTRG2 HRTIM2_DACTRG3')
    timers = 'TIM2_TRGO TIM3_TRGO' if odd else 'TIM4_TRGO TIM5_TRGO'
    return {
        'CR.TSEL': {name: number for name, number in trigger.items() if number < 16},
        'STMODR.STRSTTRIGSEL': trigger,
        'STMODR.STINCTRIGSEL': _numbered(
            f'SOFTWARE TIM1_TRGO TIM1_TRGO2 {timers} TIM6_TRGO TIM7_TRGO TIM8_TRGO TIM8_TRGO2'
            ' TIM9_TRGO TIM12_TRGO TIM15_TRGO TIM20_TRGO TIM20_TRGO2 _ _ LPTIM1_CH1 _ EXTI10 _'
            f' {_hrtim(1, "STEP")} {_hrtim(2, "STEP")}')}


# RM0533 tables 283 and 284, INMSEL 4 to 6
_COMP_DAC = {
    1: {'DAC1_CH1': 4, 'DAC3_CH2': 5}, 2: {'DAC1_CH2': 4, 'DAC4_CH1': 5},
    3: {'DAC4_CH1': 5, 'DAC1_CH1': 6}, 4: {'DAC4_CH2': 5, 'DAC1_CH1': 6},
    5: {'DAC2_CH1': 4, 'DAC1_CH2': 5, 'DAC4_CH2': 6}, 6: {'DAC2_CH2': 4, 'DAC3_CH2': 6},
    7: {'DAC3_CH1': 4, 'DAC2_CH2': 6}, 8: {'DAC3_CH2': 4, 'DAC2_CH1': 6}}


def _comparator(number):
    """RM0533 tables 281 to 286"""
    other = {'description': 'Input of the other comparator of the pair, for window mode'}
    # timers have 7 channels, the first two comparators of each half use the last one
    channel = 7 if number in (1, 2, 5, 6) else 6
    if number < 5:
        third, fourth = 'TIM2_OC3', 'TIM3_OC3'
    elif number < 7:
        third, fourth = 'TIM2_OC4', 'TIM3_OC3'
    else:
        third, fourth = 'TIM9_OC1', 'TIM3_OC4'
    return {
        'CFGR.INMSEL': {
            **_numbered('QUARTER_VREF HALF_VREF THREE_QUARTERS_VREF VREF'), **_COMP_DAC[number],
            'INM1': 7, 'INM2': 8, 'WINDOW': {'value': 9, **other}},
        'CFGR.INPSEL': {**_numbered('INP1 INP2 INP3'), 'WINDOW': {'value': 3, **other}},
        'CFGR.BLANKING': {
            **_numbered(
                f'NONE TIM1_OC5 TIM1_OC{channel} {third} {fourth} TIM4_OC3 TIM8_OC5'
                f' TIM8_OC{channel} TIM12_OC1 TIM20_OC5 TIM20_OC{channel} TIM15_OC1 TIM15_OC2'),
            **({'TIM9_OC1': 14} if number < 3 else {})}}


def _advanced(first, second):
    """RM0533 tables 369 to 377, watchdogs are of two ADC"""
    return {
        'TISEL.TI1SEL': _numbered('GPIO COMP1_OUT COMP2_OUT COMP3_OUT COMP4_OUT'),
        'AF1.ETRSEL': {
            'GPIO': 0, **_COMP, **_numbered(' '.join(
                f'ADC{adc}_AWD{number}' for adc in (first, second) for number in (1, 2, 3)), 17)},
        'AF2.OCRSEL': _CLEAR}


def _general(number):
    """TIM2 to TIM5, RM0533 tables 395 to 401 and the LL driver"""
    can, other_can = {2: (1, 2), 3: (2, 3), 4: (3, 1), 5: (1, 2)}[number]
    return {
        'TISEL.TI1SEL': {
            **_numbered('GPIO COMP1_OUT COMP3_OUT COMP5_OUT COMP7_OUT'), 'TIM1_TRGO': 7,
            'TIM15_TRGO' if number == 2 else 'TIM2_TRGO': 8, f'FDCAN{can}_RXEOF': 10},
        'TISEL.TI2SEL': {
            **_numbered('GPIO COMP2_OUT COMP4_OUT COMP6_OUT COMP8_OUT'),
            'TIM15_TRGO' if number == 3 else 'TIM3_TRGO': 7, 'TIM8_TRGO': 8,
            f'FDCAN{can}_TXEOF': 10},
        'TISEL.TI3SEL': {
            'GPIO': 0, 'TIM15_TRGO' if number == 4 else 'TIM4_TRGO': 1, 'TIM20_TRGO': 2,
            f'FDCAN{other_can}_RXEOF': 4},
        'TISEL.TI4SEL': {
            'GPIO': 0, 'TIM15_TRGO' if number == 5 else 'TIM5_TRGO': 1,
            f'FDCAN{other_can}_TXEOF': 4},
        'AF1.ETRSEL': {
            'GPIO': 0, **_COMP,
            **{f'TIM{other}_ETR': other + 11 for other in (2, 3, 4, 5) if other != number},
            **{f'ADC{number - 1}_AWD{watchdog}': watchdog + 16 for watchdog in (1, 2, 3)},
            **({'LSE': 22} if number == 2 else {})},
        'AF2.OCRSEL': _CLEAR}


# RM0533 tables 421, 422, 433, 434 and 438, and the LL driver
_CLOCK_INPUTS = {'MCO1': 2, 'MCO2': 3, 'HSI_DIV1024': 4}
_INPUTS = {
    'TIM9': {
        'TISEL.TI1SEL': {
            'GPIO': 0, 'COMP1_OUT': 1, **_CLOCK_INPUTS, 'OTG_FS_SOF': 6, 'TIM1_TRGO': 7,
            'TIM2_TRGO': 8},
        'TISEL.TI2SEL': {
            'GPIO': 0, 'COMP2_OUT': 1, 'TIM15_TRGO': 6, 'TIM3_TRGO': 7, 'TIM8_TRGO': 8}},
    'TIM10': {'TISEL.TI1SEL': _numbered('GPIO COMP3_OUT I3C1_IBIACK')},
    'TIM11': {'TISEL.TI1SEL': _numbered('GPIO COMP4_OUT')},
    'TIM12': {
        'TISEL.TI1SEL': {
            'GPIO': 0, 'COMP5_OUT': 1, **_CLOCK_INPUTS, 'OTG_FS_SOF': 6, 'TIM4_TRGO': 7,
            'TIM20_TRGO': 8},
        'TISEL.TI2SEL': {'GPIO': 0, 'COMP6_OUT': 1, 'TIM15_TRGO': 6, 'TIM5_TRGO': 7}},
    'TIM13': {'TISEL.TI1SEL': _numbered('GPIO COMP7_OUT I3C1_IBIACK')},
    'TIM14': {'TISEL.TI1SEL': _numbered('GPIO COMP8_OUT')},
    'TIM15': {
        'TISEL.TI1SEL': {
            'GPIO': 0, 'COMP1_OUT': 1, **_CLOCK_INPUTS, 'COMP4_OUT': 6, 'COMP5_OUT': 7,
            'COMP7_OUT': 8, 'LSE': 10},
        'TISEL.TI2SEL': _numbered('GPIO COMP2_OUT COMP3_OUT COMP6_OUT COMP8_OUT'),
        'AF2.OCRSEL': _CLEAR},
    'TIM16': {
        'TISEL.TI1SEL': _numbered('GPIO COMP6_OUT LSI LSE RTC_WKUP'), 'AF2.OCRSEL': _CLEAR},
    # the clock of RTC made from HSE
    'TIM17': {'TISEL.TI1SEL': _numbered('GPIO COMP5_OUT HSE_RTC MCO1'), 'AF2.OCRSEL': _CLEAR}}

# RM0533 tables 87 and 99, both DMA have the same numbers
_DMA = {'CxTR2.TRIGSEL': _numbered(
    'TIM1_TRGO TIM1_TRGO2 TIM2_TRGO TIM3_TRGO TIM4_TRGO TIM5_TRGO TIM6_TRGO TIM7_TRGO TIM8_TRGO'
    ' TIM8_TRGO2 TIM9_TRGO TIM12_TRGO TIM15_TRGO TIM20_TRGO TIM20_TRGO2 HSP1_TRGO0 HSP1_TRGO1'
    ' HSP1_TRGO2 HSP1_TRGO3 LPTIM1_CH1 LPTIM1_CH2 LPTIM2_CH1 LPTIM2_CH2 LPTIM3_CH1 LPTIM3_CH2'
    ' LPTIM4_OUT LPTIM5_OUT EXTI0 RTC_WKUP LPUART1_RX_WKUP LPUART1_TX_WKUP SPI6_IT '
    + ' '.join(f'GPDMA1_CH{number}_TC' for number in range(16)) + ' '
    + ' '.join(f'HPDMA1_CH{number}_TC' for number in range(16)))}

# RM0533 table 293
_ADF_TRIGGERS = {'TRGO': 0, 'EXTI15': 2}

# RM0533 tables 457 to 463
_LPTIM = {
    **{f'LPTIM{number}': {
        'CFGR.TRIGSEL': _numbered('GPIO RTC_ALARMA RTC_ALARMB RTC_TAMP1 RTC_TAMP2 RTC_TAMP3'),
        'CFGR2.IC2SEL': _numbered(names)}
       for number, names in ((1, 'GPIO LSI LSE'), (2, 'GPIO HSI_DIV1024 CSI_DIV128'))},
    'LPTIM3': {'CFGR.TRIGSEL': _numbered('GPIO _ LPTIM2_CH1 LPTIM4_OUT LPTIM5_OUT')},
    'LPTIM4': {'CFGR.TRIGSEL': _numbered('GPIO LPTIM2_CH1 _ LPTIM3_CH1 LPTIM5_OUT')},
    'LPTIM5': {'CFGR.TRIGSEL': _numbered('GPIO LPTIM2_CH1 LPTIM3_CH1 _ LPTIM4_OUT')}}


def _hsp(chip):
    """RM0533 table 137, the source of H7P5 is the last one, so it can include H7P4"""
    sources = {
        **_numbered(
            'GPDMA1_CH15_TC GPDMA1_CH14_TC GPDMA1_CH13_TC GPDMA1_CH12_TC EXTI0 _ TIM1_TRGO'
            ' TIM1_TRGO2 TIM2_TRGO TIM3_TRGO TIM6_TRGO TIM7_TRGO TIM8_TRGO TIM8_TRGO2 TIM15_TRGO'
            ' HPDMA1_CH15_TC HPDMA1_CH14_TC HPDMA1_CH13_TC HPDMA1_CH12_TC ADF1_SAD_DET'),
        **({'NPU_IT3': 5} if chip == 'H7P5' else {})}
    return {f'TRGINSELR{number}.TRGxSEL': sources for number in (0, 1, 2)}


def _values(chip):
    """Constants of one chip"""
    return {
        'ADC1': _ADC12, 'ADC2': _ADC12, 'ADC3': _ADC34, 'ADC4': _ADC34,
        **{f'DAC{number}': _dac(number % 2) for number in (1, 2, 3, 4)},
        **{f'COMP{number}': _comparator(number) for number in _COMPARATORS},
        'TIM1': _advanced(1, 2), 'TIM8': _advanced(2, 3), 'TIM20': _advanced(3, 4),
        **{f'TIM{number}': _general(number) for number in (2, 3, 4, 5)},
        **_INPUTS, **_LPTIM, 'GPDMA1': _DMA, 'HPDMA1': _DMA, 'HSP1': _hsp(chip),
        'ADF1': {'CKGCR.TRGSRC': _ADF_TRIGGERS, 'DFLTxCR.TRGSRC': _ADF_TRIGGERS}}


VALUES = {
    (f'STM32{chip}', name): values for chip in _H7P for name, values in _values(chip).items()}

# Revision r1p2 is by headers and by the pack, registers of TCM are computed from their sizes (192
# and 128 KB, ITCM is rounded up), so they are not verified
CORES = {
    'h7p': ('STM32H743', {
        'SCB': {
            'reset_value': {
                'CPUID': 0x411FC272, 'ID_MMFR0': 0x00110030, 'ITCMCR': 0x0000004B,
                'DTCMCR': 0x00000043, 'AHBPCR': 0x00000007},
            'unverified': True}})}

# RM0533 table 110. PVD and AVD are lines of EXTI as in C5, NPU has no registers, only bits in RCC,
# CTI_INT are of the trace and debug subsystem.
IRQ_OWNERS = {
    ('h7p', name): owners for name, owners in {
        'PVD_AVD': ('EXTI',), 'RAMECC': ('RAMECC1', 'RAMECC2'), 'LSECSS': ('RCC',),
        'CTI_INT0': ('DBGMCU',), 'CTI_INT1': ('DBGMCU',), 'WKUP1_4': ('PWR',),
        'WKUP5_8': ('PWR',), **{f'NPU_IT{number}': ('RCC',) for number in (0, 1, 2)}}.items()}
IRQ_NAMES = {
    'PWR_PVD_AVD': 'PVD_AVD', 'CTI0': 'CTI_INT0', 'CTI1': 'CTI_INT1', 'I2C3_ERR': 'I2C3_ER',
    'HRTIM1_M': 'HRTIM1_MST', 'HRTIM2_M': 'HRTIM2_MST'}

# bits which two instances share have their own instance in headers, and so does each half of COMP
MISSING = {
    f'STM32{chip}': {
        'COMP12_COMMON', 'COMP34_COMMON', 'COMP56_COMMON', 'COMP78_COMMON', 'NPU'}
    for chip in _H7P}

# headers have an instance for each memory of RAMECC and FMC, and for each channel of DMA
HEADER_NAMES = {'h7p': {
    'AXIM': 'AXI', 'USB_OTG_FS': 'OTG_FS', 'RAMECC2_BKPSRAM': 'RAMECC2',
    **{f'FMC_{name}': 'FMC' for name in (
        'NAND', 'SDRAM', *(f'NORSRAM1_SUBBANK{number}' for number in (1, 2, 3, 4)))},
    **{f'COMP{number}': f'COMP{number}' for number in _COMPARATORS},
    **{f'RAMECC1_{name}': 'RAMECC1' for name in (
        'AXISRAM1', 'AXISRAM2', 'AXISRAM3', 'AXISRAM4', 'ITCM', 'DTCM0', 'DTCM1')},
    **{f'{dma}_CH{channel}': dma for dma in ('GPDMA1', 'HPDMA1') for channel in range(16)}}}

# Limits are without ECC of RAM, with it the core has 465, 370 and 300 MHz. Table 14 of DS15208 and
# the pack have 550 MHz (and 275, 200 and 150 MHz of AXI), but its table 15, RM0533 and HAL have
# 520 MHz. Wait states are by the clock of AXI, which is HCLK. Table 15 has only parts of the core
# clock: 175 MHz of AXI with SCALE2, but there are no wait states for more than 150 MHz, and table
# 14 has 150 MHz, too, so it is here.
CLOCKS = {
    f'STM32{chip}': {
        'ref': 'DS15208 tables 14 and 15, RM0533 5.3.7 (table 25), 6.8',
        'max': {
            'SYSCLK': {'SCALE0': 520, 'SCALE1': 435, 'SCALE2': 350},
            **{name: {'SCALE0': 260, 'SCALE1': 217.5, 'SCALE2': 150}
               for name in ('HCLK', 'PCLK2')},
            **{name: {'SCALE0': 130, 'SCALE1': 108.75, 'SCALE2': 75}
               for name in ('PCLK1', 'PCLK4')}},
        'scales': {
            'SCALE0': {
                'settings': 'PWR.CSR4.VOS=SCALE0', 'description': (
                    'At most 105 °C of the junction. ECC of RAM must be off, with it SYSCLK is'
                    ' at most 465 MHz')},
            'SCALE1': {
                'settings': 'PWR.CSR4.VOS=SCALE1', 'description': (
                    'ECC of RAM must be off, with it SYSCLK is at most 370 MHz')},
            'SCALE2': {
                'settings': 'PWR.CSR4.VOS=SCALE2', 'description': (
                    'ECC of RAM must be off, with it SYSCLK is at most 300 MHz')}},
        'flash': [
            {'scale': 'SCALE0', 'ACCR.LATENCY': [40, 80, 120, 160, 200, 240, 260],
             'ACCR.WRHIGHFREQ': [80, 160, 240, 260]},
            {'scale': 'SCALE1', 'ACCR.LATENCY': [40, 80, 120, 160, 200, 217.5],
             'ACCR.WRHIGHFREQ': [80, 160, 217.5]},
            {'scale': 'SCALE2', 'ACCR.LATENCY': [40, 80, 120, 150],
             'ACCR.WRHIGHFREQ': [80, 150]}]}
    for chip in _H7P}

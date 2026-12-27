"""Rules of STM32H5 by RM0481, and of H503 by RM0492

There are four silicons: H503 (DEV_ID 0x474), H523 and H533 (0x478), H543 and H553 (0x47C), H562,
H563 and H573 (0x484). Addresses of peripherals are the non-secure ones, as in L5. H503 has no
TrustZone.
"""

_MID = ('23', '33')
_NEW = ('43', '53')
_BIG = ('62', '63', '73')
_WITH_TZ = (*_MID, *_NEW, *_BIG)
_H5 = ('03', *_WITH_TZ)


def _of_silicon(line, small, mid, new, big):
    """What is right for the silicon of a line"""
    return small if line == '03' else mid if line in _MID else new if line in _NEW else big


def _timers(line):
    """RM0481 43.6, 44.5 (table 473), 45.4, 46.7, 46.8, 47.7 and 47.8, RM0492 26.6 to 28.4"""
    general = (
        'ch1', 'ch2', 'ch34', 'updown', 'slave', 'etr', 'trgo', 'dma', 'dma_ch2', 'occs')
    # H503 has one comparator, H543 and H553 have two of them and PLAY
    is_new = line in _NEW
    comparators = ('comp1', 'comp2') if is_new else ()
    advanced = 'tim_v3_advanced_u5', (
        *general, 'ch56', 'break', 'break2', 'sbif',
        *_of_silicon(line, ('comp1',), (), (*comparators, 'cmp3'), ()))
    with_comparators = (*general, *comparators)
    return {
        'TIM1': advanced, 'TIM8': advanced,
        'TIM2': ('tim_v3_32b_u5', with_comparators), 'TIM5': ('tim_v3_32b_u5', general),
        'TIM3': ('tim_v3_u5', with_comparators), 'TIM4': ('tim_v3_u5', general),
        **{f'TIM{number}': ('tim_v3_basic_g4', ('trgo', 'dma')) for number in (6, 7)},
        'TIM12': ('tim_v3_2ch_h5', ('ch1', 'ch2', 'slave', 'trgo')),
        'TIM13': ('tim_v3_1ch_h5', ('ch1',)), 'TIM14': ('tim_v3_1ch_h5', ('ch1',)),
        'TIM15': ('tim_v3_2ch_break_u5', (
            'ch1', 'ch2', 'slave', 'trgo', 'dma', 'break',
            *(('occs', *comparators) if is_new else ()))),
        'TIM16': ('tim_v3_1ch_break_h5', ('ch1', 'dma', 'break')),
        'TIM17': ('tim_v3_1ch_break_h5', ('ch1', 'dma', 'break', 'or1'))}


def _communication(line):
    """Peripherals for communication, MCU without some of them has no rule in use"""
    usart = 'usart_v3', ('uart', 'sync', 'smartcard')
    is_new = line in _NEW
    i3c = 'i3c_v2' if is_new else 'i3c_v1', ()
    drds = ('drds',) if is_new else ()
    return {
        # RM0481 53.9 (table 578), 54.15 (H543 and H553), 55.15, 56.8 (table 624), 57.7 and 58.11
        # (table 645), RM0492 34.9, 35.15, 36.8, 37.7 and 38.11
        **{f'I2C{number}': ('i2c_v2_u5', ('wakeup', 'smbus')) for number in range(1, 5)},
        'I3C1': i3c, 'I3C2': i3c,
        **{f'USART{number}': usart for number in (1, 2, 3, 6, 10, 11)},
        **{f'UART{number}': ('usart_v3', ('uart',)) for number in (4, 5, 7, 8, 9, 12)},
        'LPUART1': ('lpuart_v3', ()),
        **{f'SPI{number}': ('spi_v4', ('i2s', *drds)) for number in (1, 2, 3)},
        **{f'SPI{number}': ('spi_v4_16b', drds) for number in (4, 5, 6)},
        # RM0481 59.6 (table 656), 60.4, 61.6, 62.8, 63.11, 64.11 (H543 and H553) and 65.7, RM0492
        # 39.4 and 40.6
        'SAI1': ('sai_h7_l5', ('pdm',)), 'SAI2': ('sai_h7_l5', ()),
        'FDCAN1': ('fdcan_v1', ('ckdiv',)), 'FDCAN2': ('fdcan_v1', ()),
        'USB': ('usb_v2_u5', ()), 'UCPD1': ('ucpd_v1_u5', ()),
        'ETH': ('eth_h7_h5_h543' if is_new else 'eth_h7', ()), 'CEC': ('cec_v2', ()),
        # RM0481 23.6.6 to 23.8.5, 24.7 (table 232), 25.7 (H543 and H553, table 240), 26.10 and
        # 27.5 (table 275). H523 and H533 have no SDRAM.
        'FMC': (_of_silicon(line, None, 'fmc_l4_u5', 'fmc_h7_h5', 'fmc_h7_h5'), ()),
        'OCTOSPI1': ('octospi_v1_h5_h543' if is_new else 'octospi_v1', ('refresh',)),
        'SDMMC1': ('sdmmc_v3', ()), 'SDMMC2': ('sdmmc_v3', ()),
        **{f'DLYB_{name}': ('dlyb_v1', ()) for name in ('SDMMC1', 'SDMMC2', 'OCTOSPI1')}}


def _analog(line):
    """RM0481 28 to 34, RM0492 19 to 23"""
    is_small = line == '03'
    return {
        # RM0481 28.6, 28.7, 29.6 (table 299), 30.7 and 31.5, RM0492 19.6, 19.7, 20.6 and 21.7
        'ADC1': ('adc_g4_h5', ('op1',) if is_small else ()), 'ADC2': ('adc_g4_h5', ()),
        'ADC12_COMMON': ('adc_common_l4_1adc' if is_small else 'adc_common_g4', ()),
        'ADC3': ('adc_g4_h5', ()), 'ADC3_COMMON': ('adc_common_l4_1adc', ()),
        'DTS': ('dts_v1_h5', ('quick', *(('lptim3',) if line in _BIG else ()))),
        'DAC1': ('dac_g4_u5', ()), 'VREFBUF': ('vrefbuf_u5', ()),
        # RM0481 32.7, RM0492 22.7 and 23.6
        'COMP': ('comp_h7_h5_h503' if is_small else 'comp_h7_h5', ()),
        'OPAMP': ('opamp_h7_h5_h503', ()),
        # RM0481 33.5 and 34.5
        'DCMI': ('dcmi_v1', ('subsampling',)), 'PSSI': ('pssi_v1', ())}


def _trust_zone(line):
    """RM0481 5.6 to 5.8, RM0492 6.5 and 6.6

    MPCBB has a register for each 16 KB of its memory.
    """
    if line == '03':
        return {
            'GTZC1_TZSC': ('tzsc_h5_h503', ()),
            'GTZC1_MPCBB1': ('mpcbb_v1_h5_h503', ()), 'GTZC1_MPCBB2': ('mpcbb_v1_h5_h503', ())}
    sizes = _of_silicon(line, (), (8, 5, 4), (8, 5, 6), (16, 4, 20))
    return {
        'GTZC1_TZSC': ('tzsc_h5', () if line in _MID else ('sdram',)),
        'GTZC1_TZIC': ('tzic_h5', ()),
        **{f'GTZC1_MPCBB{number}': (f'mpcbb_v1_{size}sb', ('priv',))
           for number, size in enumerate(sizes, 1)}}


def _system(line):
    """Memories, clocks, DMA and other parts of the system"""
    def _name(block, with_h523=True):
        """Block of the silicon, the one of H562, H563 and H573 has no suffix"""
        return block + _of_silicon(line, '_h503', '_h523' if with_h523 else '', '_h543', '')

    is_small, is_new = line == '03', line in _NEW
    gpio = 'gpio_v2_h5_h503' if is_small else 'gpio_v2_u5', ('brr', 'lckr', 'afr')
    gpdma = 'gpdma_v1_h5_h503' if is_small else 'gpdma_v1_h5', ()
    return {
        # RM0481 6.6, 7.11, 8.7, 9.7, 10.11, 11.8 and 12.7, RM0492 5.6, 7.10, 8.7, 9.11, 10.8
        # and 11.7
        'RAMCFG': _of_silicon(
            line, ('ramcfg_v1_h5_h503', ()), ('ramcfg_v1_h5', ('wpr3',)),
            ('ramcfg_v1_h5', ('wpr3',)), ('ramcfg_v1_h5', ())),
        'FLASH': (_name('flash_h5'), ()), 'PWR': (_name('pwr_h5'), ()),
        'ICACHE': ('icache_v1', () if is_small else ('remap',)), 'DCACHE1': ('dcache_v1', ()),
        'RCC': (_name('rcc_h5', with_h523=False), ()), 'CRS': ('crs_f0', ()),
        # RM0481 13.4, 14.5, 16.8, 18.7 (table 157), 19.5 and 66.12.4, RM0492 12.4, 13.5, 15.8,
        # 17.6 (table 99), 18.4 and 41
        **{f'GPIO{port}': gpio for port in 'ABCDEFGHI'},
        'SBS': (
            _name('sbs_h5', with_h523=False),
            ('eth',) if line in ('43', '53', '63', '73') else ()),
        'GPDMA1': gpdma, 'GPDMA2': gpdma, 'EXTI': (_name('exti_h5'), ()),
        'CRC': ('crc_v3_u0' if is_new else 'crc_v3', ()),
        'DBGMCU': ('dbgmcu_h5_h543' if is_new else 'dbgmcu_h5', ()),
        # RM0481 22.6
        'PLAY1': ('play_v1', ()),
        # RM0481 48.7 (table 527), 49.7, 50.6, 51.6 and 52.7, RM0492 29.7 to 33.6
        **{f'LPTIM{number}': ('lptim_v2_u5', ('encoder',)) for number in (1, 2, 3, 5, 6)},
        'LPTIM4': ('lptim_v2_basic_u5', ()), 'IWDG': ('iwdg_v3_u0', ()), 'WWDG': ('wwdg_v2', ()),
        'RTC': ('rtc_v3_h5_h503', ()) if is_small else ('rtc_v3_u5', ('or',)),
        'TAMP': ('tamp_v1_h5_h503' if is_small else 'tamp_v1_h5', ())}


def _computing(line):
    """RM0481 20.4, 21.4, 35.7, 36.7, 37.7 (H543 and H553), 38.8, 39.8, 40.6 (table 397), 41.8 and
    42.6, RM0492 24.7 and 25.6
    """
    is_new = line in _NEW
    return {
        'CORDIC': ('cordic_v1', ()), 'FMAC': ('fmac_v1', ()),
        'RNG': ('rng_v3_h5' if is_new else 'rng_v2_u5', ()),
        'SAES': ('saes_v1', ('gcm',)), 'AES': ('aes_f4_u5', ()),
        'HASH': (
            'hash_f4_h5_h503' if line == '03' else 'hash_f4_h5', ('sha3',) if is_new else ()),
        # H523, H543, H562 and H563 can only verify ECDSA (41.3), registers are the same
        'PKA': ('pka_v1_h5_h543' if is_new else 'pka_v1_u5', ()), 'CCB': ('ccb_v1', ()),
        'OTFDEC1': ('otfdec_v1_l5', ())}


# no described chip is of this series, so all peripherals are here. Which of them an MCU has is
# by its header.
BLOCKS = {
    (f'STM32H5{line}', name): item for line in _H5
    for part in (_timers, _communication, _analog, _trust_zone, _system, _computing)
    for name, item in part(line).items() if item[0]}


def _resets(line):
    """What the block has different"""
    return {
        # RM0481 13.4 and RM0492 12.4
        'GPIOA': {'MODER': 0xABFFFFFF, 'OSPEEDR': 0x0C000000, 'PUPDR': 0x64000000},
        'GPIOB': {
            'MODER': _of_silicon(line, 0xFF33FEBF, 0xFF3FFEBF, 0xFFFFFEBF, 0xFFFFFEBF),
            'OSPEEDR': 0x000000C0, 'PUPDR': 0x00000100},
        **{f'GPIO{port}': {'MODER': 0xFFFFFFFF} for port in 'CDEFGH'},
        'GPIOI': {'MODER': 0x00FFFFFF, 'SECCFGR': 0x00000FFF},
        **({'GPIOD': {'MODER': 0x00000030}, 'GPIOH': {'MODER': 0x0000000F}}
           if line == '03' else {}),
        # RM0481 11.8 has 0xFFFFFFFF in all of them, only bits of existing peripherals are here
        'RCC': _of_silicon(line, {}, {
            'AHB1LPENR': 0xF1021103, 'AHB2LPENR': 0xC01F1CFF, 'AHB4LPENR': 0x00110880,
            'APB1LLPENR': 0x13FEC87F, 'APB1HLPENR': 0x40800228, 'APB2LPENR': 0x01097800,
            'APB3LPENR': 0x0030FAE2}, {}, {}),
        # RM0481 63.11 and 66.12.4, reserved bits 15:12 of IDCODE are 6
        'ETH': {} if line in _NEW else {'MACVR': 0x00003242},
        'DBGMCU': {'IDCODE': _of_silicon(line, 0x6474, 0x6478, 0x647C, 0x6484)}}


RESET_VALUES = {
    (f'STM32H5{line}', name): values
    for line in _H5 for name, values in _resets(line).items() if values}


def _numbered(first, names):
    """Sources with consecutive numbers"""
    return {name: first + index for index, name in enumerate(names)}


# RM0481 tables 282 and RM0492 table 109
_EXTSEL = {
    **_numbered(0, (
        'TIM1_CC1', 'TIM1_CC2', 'TIM1_CC3', 'TIM2_CC2', 'TIM3_TRGO', 'TIM4_CC4', 'EXTI11',
        'TIM8_TRGO', 'TIM8_TRGO2', 'TIM1_TRGO', 'TIM1_TRGO2', 'TIM2_TRGO', 'TIM4_TRGO',
        'TIM6_TRGO', 'TIM15_TRGO', 'TIM3_CC4', 'EXTI15')),
    'TIM7_TRGO': 17, 'LPTIM1_CH1': 18, 'LPTIM2_CH1': 19}
_JEXTSEL = {
    **_numbered(0, (
        'TIM1_TRGO', 'TIM1_CC4', 'TIM2_TRGO', 'TIM2_CC1', 'TIM3_CC4', 'TIM4_TRGO', 'EXTI15',
        'TIM8_CC4', 'TIM1_TRGO2', 'TIM8_TRGO', 'TIM8_TRGO2', 'TIM3_CC3', 'TIM3_TRGO',
        'TIM3_CC1', 'TIM6_TRGO', 'TIM15_TRGO')),
    'TIM7_TRGO': 17, 'LPTIM1_CH1': 18, 'LPTIM2_CH1': 19}
_ALARMS = {'GPIO': 0, 'RTC_ALARMA': 1, 'RTC_ALARMB': 2, 'RTC_TAMP1': 3}
_LPTIM1 = {**_ALARMS, 'RTC_TAMP2': 4, 'GPDMA1_CH1_TC': 5}
_LPTIM2 = {**_ALARMS, 'GPDMA1_CH0_TC': 4, 'GPDMA1_CH4_TC': 5}


def _gpdma_triggers(line):
    """RM0481 table 146 and RM0492 table 90"""
    return {
        **_numbered(0, (
            *(f'EXTI{number}' for number in range(8)), 'TAMP_TRG1', 'TAMP_TRG2')),
        **({} if line == '03' else {'TAMP_TRG3': 10}),
        **_numbered(11, (
            'LPTIM1_CH1', 'LPTIM1_CH2', 'LPTIM2_CH1', 'LPTIM2_CH2', 'RTC_ALARMA', 'RTC_ALARMB',
            'RTC_WKUP',
            *(f'GPDMA{dma}_CH{channel}_TC' for dma in (1, 2) for channel in range(8)),
            'TIM2_TRGO')),
        **({} if line == '03' else {'TIM15_TRGO': 35, 'TIM12_TRGO': 36}),
        **(_numbered(37, (
            'LPTIM3_CH1', 'LPTIM3_CH2', 'LPTIM4_OUT', 'LPTIM5_CH1', 'LPTIM5_CH2', 'LPTIM6_CH1',
            'LPTIM6_CH2')) if line in _BIG else {'EVENTOUT': 45}),
        # H543 and H553 have also PLAY1_OUT15 as 72, but the field has only 6 bits, also in headers
        **({'COMP1_OUT': 44} if line in ('03', *_NEW) else {}),
        **({'COMP2_OUT': 46} if line in _NEW else {})}


# RM0492 tables 109, 131, 166 to 194 and 215 to 219
_H503_VALUES = {
    'ADC1': {
        field: {
            name: number for name, number in items.items()
            if not name.startswith(('TIM4_', 'TIM8_', 'TIM15_'))}
        for field, items in (('CFGR.EXTSEL', _EXTSEL), ('JSQR.JEXTSEL', _JEXTSEL))},
    'DAC1': {'CR.TSEL': {
        'SOFTWARE': 0, 'TIM1_TRGO': 1, 'TIM2_TRGO': 2, 'TIM3_TRGO': 3, 'TIM6_TRGO': 5,
        'TIM7_TRGO': 6, 'LPTIM1_CH1': 11, 'LPTIM2_CH1': 12, 'EXTI9': 13}},
    'TIM1': {
        'TISEL.TI1SEL': {'GPIO': 0, 'COMP1_OUT': 1},
        'AF1.ETRSEL': {
            'GPIO': 0, 'COMP1_OUT': 1, 'ADC1_AWD1': 3, 'ADC1_AWD2': 4, 'ADC1_AWD3': 5}},
    'TIM2': {
        'TISEL.TI1SEL': {'GPIO': 0, 'LSI': 1, 'LSE': 2, 'RTC_WKUP': 3, 'TIM3_CH1': 4},
        'TISEL.TI2SEL': {
            'GPIO': 0, 'HSI_DIV1024': 1, 'CSI_DIV128': 2, 'MCO2': 3, 'MCO1': 4},
        'TISEL.TI4SEL': {'GPIO': 0, 'COMP1_OUT': 1},
        'AF1.ETRSEL': {'GPIO': 0, 'COMP1_OUT': 1, 'LSE': 3, 'TIM3_ETR': 9}},
    'TIM3': {
        'TISEL.TI1SEL': {
            'GPIO': 0, 'COMP1_OUT': 1, 'MCO1': 2, 'TIM2_CH1': 3, 'HSE_1MHZ': 4},
        'TISEL.TI2SEL': {'GPIO': 0, 'CSI_DIV128': 1, 'MCO2': 2, 'HSI_DIV1024': 3},
        'AF1.ETRSEL': {'GPIO': 0, 'COMP1_OUT': 1, 'TIM2_ETR': 8}},
    'LPTIM1': {
        'CFGR.TRIGSEL': {**_LPTIM1, 'COMP1_OUT': 6, 'EVENTOUT': 7},
        'CFGR2.IN1SEL': {'GPIO': 0, 'COMP1_OUT': 1, 'LPTIM2_CH1': 2},
        'CFGR2.IC1SEL': {'GPIO': 0, 'COMP1_OUT': 1, 'EVENTOUT': 2, 'MCO1': 3},
        'CFGR2.IC2SEL': {'GPIO': 0, 'LSI': 1, 'LSE': 2, 'HSE_1MHZ': 3}},
    'LPTIM2': {
        'CFGR.TRIGSEL': {**_LPTIM2, 'COMP1_OUT': 6, 'EVENTOUT': 7},
        'CFGR2.IN1SEL': {'GPIO': 0, 'COMP1_OUT': 1, 'LPTIM1_CH2': 2},
        'CFGR2.IC1SEL': {'GPIO': 0, 'COMP1_OUT': 1, 'EVENTOUT': 2, 'MCO2': 3},
        'CFGR2.IC2SEL': {'GPIO': 0, 'HSI_DIV1024': 1, 'CSI_DIV128': 2, 'HSI_DIV8': 3}}}


def _etr_of_timers():
    """AF1.ETRSEL of timers, RM0481 tables 452, 457 and 481

    ADC2 of TIM3 and USB of TIM2 and TIM5 are there only for H543 and H553, the HAL driver has
    them in all.
    """
    def _others(number):
        return {f'TIM{item}_ETR': 6 + item for item in (2, 3, 4, 5) if item != number}

    def _watchdogs(adc):
        return {f'ADC{adc}_AWD{number}': 2 + number for number in (1, 2, 3)}

    return {
        'TIM1': _watchdogs(1), 'TIM8': _watchdogs(2),
        'TIM2': {
            'LSE': 3, 'SAI1_FS_A': 4, 'SAI1_FS_B': 5, **_others(2), 'USB_SOF': 13,
            'ETH_PPS': 14},
        'TIM3': {**_watchdogs(2), **_others(3), 'ETH_PPS': 14},
        'TIM4': _others(4),
        'TIM5': {'SAI2_FS_A': 1, 'SAI2_FS_B': 2, **_others(5), 'USB_SOF': 13}}


# RM0481 tables 282, 306, 476 to 480, 500, 512, 513 and 532 to 538. Fields where only the pin is
# possible aren't here.
_VALUES = {
    'ADC1': {
        field: {name: number for name, number in items.items() if name != 'TIM7_TRGO'}
        for field, items in (('CFGR.EXTSEL', _EXTSEL), ('JSQR.JEXTSEL', _JEXTSEL))},
    'DAC1': {'CR.TSEL': {
        'SOFTWARE': 0, 'TIM1_TRGO': 1, 'TIM2_TRGO': 2, 'TIM4_TRGO': 3, 'TIM5_TRGO': 4,
        'TIM6_TRGO': 5, 'TIM7_TRGO': 6, 'TIM8_TRGO': 7, 'TIM15_TRGO': 8, 'LPTIM1_CH1': 11,
        'LPTIM2_CH1': 12, 'EXTI9': 13}},
    **{name: {'AF1.ETRSEL': {'GPIO': 0, **items}} for name, items in _etr_of_timers().items()},
    'TIM12': {'TISEL.TI1SEL': {'GPIO': 0, 'HSI_DIV1024': 4, 'CSI_DIV128': 5}},
    'TIM15': {
        'TISEL.TI1SEL': {
            'GPIO': 0, 'TIM2_CH1': 1, 'TIM3_CH1': 2, 'TIM4_CH1': 3, 'LSE': 4, 'CSI_DIV128': 5,
            'MCO2': 6},
        'TISEL.TI2SEL': {'GPIO': 0, 'TIM2_CH2': 1, 'TIM3_CH2': 2, 'TIM4_CH2': 3}},
    'TIM16': {'TISEL.TI1SEL': {'GPIO': 0, 'LSI': 1, 'LSE': 2, 'RTC_WKUP': 3}},
    'TIM17': {'TISEL.TI1SEL': {'GPIO': 0, 'HSE_1MHZ': 2, 'MCO1': 3}},
    'LPTIM1': {
        'CFGR.TRIGSEL': _LPTIM1, 'CFGR2.IC2SEL': {'GPIO': 0, 'LSI': 1, 'LSE': 2}},
    'LPTIM2': {
        'CFGR.TRIGSEL': _LPTIM2,
        'CFGR2.IC2SEL': {'GPIO': 0, 'HSI_DIV1024': 1, 'CSI_DIV128': 2, 'HSI_DIV8': 3}},
    **{f'LPTIM{number}': {'CFGR.TRIGSEL': _ALARMS} for number in (3, 4, 5, 6)}}
_VALUES['ADC2'] = _VALUES['ADC1']
_VALUES['TIM2']['TISEL.TI1SEL'] = _VALUES['TIM3']['TISEL.TI1SEL'] = {'GPIO': 0, 'ETH_PPS': 1}


def _comparators(first):
    """Both comparators, the first one has this number"""
    return {'COMP1_OUT': first, 'COMP2_OUT': first + 1}


# what only H543 and H553 have, the same tables
_INPUTS_BY_PLAY = {
    'TISEL.TI1SEL': {**_comparators(2), 'PLAY1_OUT3': 4},
    'TISEL.TI2SEL': {'GPIO': 0, **_comparators(1), 'PLAY1_OUT4': 3},
    'TISEL.TI3SEL': {'GPIO': 0, 'PLAY1_OUT5': 1}, 'TISEL.TI4SEL': {'GPIO': 0, 'PLAY1_OUT6': 1},
    'AF1.ETRSEL': {**_comparators(1), 'PLAY1_OUT0': 15}}
_INPUTS_BY_COMP = {'GPIO': 0, **_comparators(2)}
_NEW_VALUES = {
    'ADC1': {'CFGR.EXTSEL': {'PLAY1_OUT7': 20}, 'JSQR.JEXTSEL': {'PLAY1_OUT9': 20}},
    'DAC1': {'CR.TSEL': {'PLAY1_OUT11': 14, 'PLAY1_OUT12': 15}},
    'TIM1': {'TISEL.TI1SEL': _INPUTS_BY_COMP, 'AF1.ETRSEL': _comparators(1)},
    'TIM8': {
        'TISEL.TI1SEL': _INPUTS_BY_COMP,
        'AF1.ETRSEL': {
            **_comparators(1), 'ADC3_AWD1': 6, 'ADC3_AWD2': 7, 'ADC3_AWD3': 8}},
    'TIM2': _INPUTS_BY_PLAY, 'TIM3': _INPUTS_BY_PLAY,
    'TIM4': {'TISEL.TI1SEL': _INPUTS_BY_COMP, 'AF1.ETRSEL': _comparators(1)},
    'TIM5': {'TISEL.TI1SEL': _INPUTS_BY_COMP, 'AF1.ETRSEL': _comparators(6)},
    'TIM12': {
        'TISEL.TI1SEL': _comparators(2), 'TISEL.TI2SEL': {'GPIO': 0, 'COMP2_OUT': 1}},
    'TIM15': {'TISEL.TI1SEL': _comparators(8), 'TISEL.TI2SEL': _comparators(4)},
    # inputs from PLAY1 are in table 184, but reserved in tables 532 to 535
    'LPTIM1': {'CFGR.TRIGSEL': {'PLAY1_OUT0': 7}},
    'LPTIM2': {'CFGR.TRIGSEL': {'PLAY1_OUT0': 7}}}
_NEW_VALUES['ADC2'] = _NEW_VALUES['ADC1']


def _values(line):
    """Constants of all peripherals of an MCU without the ones of missing sources"""
    triggers = {'CxTR2.TRIGSEL': _gpdma_triggers(line)}
    missing = (
        *(('SAI',) if line not in _BIG else ()),
        *(('ETH_',) if line in (*_MID, '62') else ()))
    tables = _H503_VALUES if line == '03' else _VALUES
    if line in _NEW:
        tables = {
            name: {
                field: {**fields.get(field, {}), **_NEW_VALUES.get(name, {}).get(field, {})}
                for field in {**fields, **_NEW_VALUES.get(name, {})}}
            for name, fields in tables.items()}
        tables['ADC3'] = tables['ADC1']
    result = {}
    for name, fields in tables.items():
        if line in (*_MID, *_NEW) and name in (
                'TIM16', 'TIM17', 'LPTIM3', 'LPTIM4', 'LPTIM5', 'LPTIM6'):
            continue
        fields = {
            field: {
                source: number for source, number in items.items()
                if not missing or not source.startswith(missing)}
            for field, items in fields.items()}
        result[name] = {field: items for field, items in fields.items() if len(items) > 1}
    return {**result, 'GPDMA1': triggers, 'GPDMA2': triggers}


VALUES = {
    (f'STM32H5{line}', name): values
    for line in _H5 for name, values in _values(line).items()}

# RM0481 17.1 and 17.2, RM0492 16.2. Debug components are by their ROM tables (RM0481 table 871,
# RM0492 table 366), without MTB. Revision is r0p0 by the macro in headers and r0p1 by its
# comment, so CPUID is a guess.
CORES = {
    key: ('STM32L476', {
        'block': 'cm33', 'features': features,
        'SCB': {'reset_value': {'CPUID': 0x410FD210}, 'unverified': True},
        'SYSTICK': {'reset_value': {'CALIB': 0x000003E8}}})
    for key, features in (
        ('H503', ['fpu', 'mpu', 'dsp', 'etm', 'cti']),
        ('h5', ['fpu', 'mpu', 'sau', 'dsp', 'etm', 'cti']))}

CLOCKS = {
    f'STM32H5{line}': {
        'ref': 'RM0492 7.3.4 (table 19), 9.7.1, 10.4.8' if line == '03'
        else 'RM0481 7.3.4 (table 48), 10.7.1, 11.4.8',
        'max': {
            clock: {'SCALE0': 250, 'SCALE1': 200, 'SCALE2': 150, 'SCALE3': 100}
            for clock in ('SYSCLK', 'HCLK', 'PCLK1', 'PCLK2', 'PCLK3')},
        'scales': {
            f'SCALE{number}': {'settings': f'PWR.VOSCR.VOS=SCALE{number}'}
            for number in range(4)},
        'flash': [
            {'scale': 'SCALE0', 'ACR.LATENCY': [42, 84, 126, 168, 210, 250],
             'ACR.WRHIGHFREQ': [84, 168, 250]},
            {'scale': 'SCALE1', 'ACR.LATENCY': [34, 68, 102, 136, 170, 200],
             'ACR.WRHIGHFREQ': [68, 136, 200]},
            {'scale': 'SCALE2', 'ACR.LATENCY': [30, 60, 90, 120, 150],
             'ACR.WRHIGHFREQ': [60, 120, 150]},
            {'scale': 'SCALE3', 'ACR.LATENCY': [20, 40, 60, 80, 100],
             'ACR.WRHIGHFREQ': [40, 80, 100]}]}
    for line in _H5}

HEADER_NAMES = {'h5': {
    'GTZC_TZSC1': 'GTZC1_TZSC', 'GTZC_TZIC1': 'GTZC1_TZIC',
    **{f'GTZC_MPCBB{number}': f'GTZC1_MPCBB{number}' for number in (1, 2, 3)},
    # each memory has its own instance in the header
    'RAMCFG_BKPRAM': 'RAMCFG', **{f'RAMCFG_SRAM{number}': 'RAMCFG' for number in (1, 2, 3)},
    # it is always at the secure address in headers
    'ETH_MAC': 'ETH',
    'COMP1': 'COMP', 'COMP2': 'COMP', 'COMP12': 'COMP', 'COMP12_COMMON': 'COMP',
    'OPAMP1': 'OPAMP', 'USB_DRD_FS': 'USB'}}

# addresses of timers are 0 in headers. H543 and H553 have DCMI and PSSI only there, RM0481 (table
# 7) and datasheets don't have them.
MISSING = {
    **{f'STM32H5{line}': {'TIM13', 'TIM14'} for line in _MID},
    **{f'STM32H5{line}': {'DCMI', 'PSSI'} for line in _NEW}}

# they are not in the archive of SVD files, sizes are by STM32_open_pin_data
DEVICES = {'h5': {
    **{f'STM32H543{code}': None
       for code in ('CE', 'CG', 'RE', 'RG', 'UG', 'VE', 'VG', 'ZE', 'ZG')},
    **{f'STM32H553{code}': None for code in ('CG', 'RG', 'UG', 'VG', 'ZG')}}}

IRQ_OWNERS = {
    # RM0481 table 154, PVD_AVD is the line 16 of EXTI
    ('h5', 'PVD_AVD'): ('EXTI',), ('h5', 'GTZC'): ('GTZC1_TZIC',),
    ('h5', 'COMP1'): ('COMP',), ('h5', 'DCMI_PSSI'): ('DCMI', 'PSSI')}

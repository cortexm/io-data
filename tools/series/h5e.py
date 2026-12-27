"""Rules of STM32H5E4, H5E5, H5F4 and H5F5 by RM0517, one silicon (DEV_ID 0x47A)

They are STM32H563 with more memory, graphics, MDF, PLAY and the second OCTOSPI. H5E5 and H5F5
have high speed USB, H5F4 and H5F5 have encryption. The core and names in headers are the same
as in other STM32H5, see h5.py.
"""

_LINES = ('E4', 'E5', 'F4', 'F5')
_WITH_HS = ('E5', 'F5')
_WITH_AES = ('F4', 'F5')

# RM0517 49.6, 50.5, 51.4, 52.7, 52.8, 53.7 and 53.8. TIM4 and TIM5 can clear outputs by OCREF_CLR
# (table 532), its sources are only for TIM2 and TIM3 (table 541).
_GENERAL = 'ch1', 'ch2', 'ch34', 'updown', 'slave', 'etr', 'trgo', 'dma', 'dma_ch2', 'occs'
_COMP = 'comp1', 'comp2'
_TIM16 = 'ch1', 'dma', 'break', 'occs', *_COMP, 'mdf'
_ADVANCED = 'tim_v3_advanced_h5e5', (
    *_GENERAL, 'ch56', 'break', 'break2', 'sbif', *_COMP, 'cmp3', 'mdf')
_TIMERS = {
    'TIM1': _ADVANCED, 'TIM8': _ADVANCED,
    'TIM2': ('tim_v3_32b_u5', (*_GENERAL, *_COMP)), 'TIM5': ('tim_v3_32b_u5', _GENERAL),
    'TIM3': ('tim_v3_u5', (*_GENERAL, *_COMP)), 'TIM4': ('tim_v3_u5', _GENERAL),
    **{f'TIM{number}': ('tim_v3_basic_g4', ('trgo', 'dma')) for number in (6, 7)},
    'TIM12': ('tim_v3_2ch_h5', ('ch1', 'ch2', 'slave', 'trgo')),
    'TIM13': ('tim_v3_1ch_h5', ('ch1',)), 'TIM14': ('tim_v3_1ch_h5', ('ch1',)),
    'TIM15': ('tim_v3_2ch_break_h5e5', (
        'ch1', 'ch2', 'slave', 'trgo', 'dma', 'break', 'occs', *_COMP, 'mdf')),
    'TIM16': ('tim_v3_1ch_break_h5e5', _TIM16),
    'TIM17': ('tim_v3_1ch_break_h5e5', (*_TIM16, 'or1'))}

_COMMUNICATION = {
    # RM0517 59.9 (table 636), 60.15, 61.8 (table 667, it doesn't have UART9), 62.7, 63.11 (table
    # 688) and 64.6 (table 699)
    **{f'I2C{number}': ('i2c_v2_u5', ('wakeup', 'smbus')) for number in range(1, 5)},
    **{f'I3C{number}': ('i3c_v2_h5e5', ()) for number in (1, 2)},
    **{f'USART{number}': ('usart_v3', ('uart', 'sync', 'smartcard'))
       for number in (1, 2, 3, 6, 10, 11)},
    **{f'UART{number}': ('usart_v3', ('uart',)) for number in (4, 5, 7, 8, 9, 12)},
    'LPUART1': ('lpuart_v3', ()),
    **{f'SPI{number}': ('spi_v4', ('i2s', 'drds')) for number in (1, 2, 3)},
    **{f'SPI{number}': ('spi_v4_16b', ('drds',)) for number in (4, 5, 6)},
    'SAI1': ('sai_h7_l5', ('pdm',)), 'SAI2': ('sai_h7_l5', ()),
    # RM0517 65.4, 66.15, 67.14, 68.8, 69.11 and 70.7
    'FDCAN1': ('fdcan_v1', ('ckdiv',)), 'FDCAN2': ('fdcan_v1', ()), 'FDCAN3': ('fdcan_v1', ()),
    'OTG_FS': ('otg_fs_h5e5', ()), 'OTG_HS': ('otg_hs_h5e5', ()), 'UCPD1': ('ucpd_v1_h5e5', ()),
    'ETH': ('eth_h7_h5_h543', ()), 'CEC': ('cec_v2', ()),
    # RM0517 25.6.6 to 25.8.5, 26.7, 27.6, 28.10 and 29.5
    'FMC': ('fmc_h7_h5_h5e5', ()), 'OCTOSPIM': ('octospim_v2', ()),
    **{f'OCTOSPI{number}': ('octospi_v1_h5_h5e5', ('refresh', 'maxtran')) for number in (1, 2)},
    **{f'SDMMC{number}': ('sdmmc_v3', ()) for number in (1, 2)},
    **{f'DLYB_{name}': ('dlyb_v1', ())
       for name in ('SDMMC1', 'SDMMC2', 'OCTOSPI1', 'OCTOSPI2')}}

_ANALOG = {
    # RM0517 30.6, 30.7, 31.6, 32.7, 33.5, 34.6 and 35.7
    **{f'ADC{number}': ('adc_g4_h5_h5e5', ()) for number in (1, 2, 3)},
    'ADC12_COMMON': ('adc_common_g4', ()), 'ADC3_COMMON': ('adc_common_l4_1adc', ()),
    'DTS': ('dts_v1_h5', ('quick', 'lptim3')), 'DAC1': ('dac_g4_u5', ()),
    'VREFBUF': ('vrefbuf_u5', ()), 'OPAMP': ('opamp_h7_h5_h5e5', ()),
    'COMP': ('comp_h7_h5', ())}

_MEDIA = {
    # RM0517 17.5, 18.5, 36.8, 37.8, 38.5, 39.5, 40.7 and 41.5
    'DMA2D': ('dma2d_v2', ()), 'GFXTIM': ('gfxtim_v1', ()), 'MDF1': ('mdf_v1', ()),
    'ADF1': ('adf_v1', ()), 'DCMI': ('dcmi_v1', ('subsampling',)), 'PSSI': ('pssi_v1', ()),
    'LTDC': ('ltdc_v1', ()), 'JPEG': ('jpeg_v1_u5', ())}

_COMPUTING = {
    # RM0517 21.4, 22.4, 23.4, 24.6, 42.7, 43.7, 44.8, 45.8, 46.6, 47.7 and 48.6
    'CRC': ('crc_v3_u0', ()), 'CORDIC': ('cordic_v1', ()), 'FMAC': ('fmac_v1', ()),
    'PLAY1': ('play_v1', ()), 'CCB': ('ccb_v1', ()), 'RNG': ('rng_v3_h5', ()),
    'AES': ('aes_f4_u5', ()), 'SAES': ('saes_v1', ('gcm',)), 'HASH': ('hash_f4_h5', ('sha3',)),
    'PKA': ('pka_v1_h5_h543', ()), 'OTFDEC1': ('otfdec_v1_l5', ()),
    'OTFDEC2': ('otfdec_v1_l5', ())}


def _system(line):
    """Memories, clocks, DMA, TrustZone and other parts of the system"""
    otg_hs = ('otg_hs',) if line in _WITH_HS else ()
    return {
        # RM0517 5.6 to 5.8, MPCBB has a register for each 16 KB of its memory
        'GTZC1_TZSC': ('tzsc_h5_h5e5', ('sdram',)), 'GTZC1_TZIC': ('tzic_h5_h5e5', ()),
        **{f'GTZC1_MPCBB{number}': (f'mpcbb_v1_{size}sb', ('priv',))
           for number, size in enumerate((16, 8, 24, 24, 24), 1)},
        # RM0517 6.6, 7.11, 8.7, 9.7, 10.11, 11.8, 12.7, 13.4 and 14.5
        'RAMCFG': ('ramcfg_v1_h5_h5e5', ()), 'FLASH': ('flash_h5_h5e5', ()),
        'ICACHE': ('icache_v1', ('remap',)), 'DCACHE1': ('dcache_v1', ()),
        'PWR': ('pwr_h5_h5e5', otg_hs), 'RCC': ('rcc_h5_h5e5', ()), 'CRS': ('crs_f0', ()),
        **{f'GPIO{port}': ('gpio_v2_u5', ('brr', 'lckr', 'afr')) for port in 'ABCDEFGHIJK'},
        'SBS': ('sbs_h5_h5e5', ('eth', *otg_hs)),
        # RM0517 16.8, 20.6 and 71.12.4
        'GPDMA1': ('gpdma_v1_h5_h5e5', ()), 'GPDMA2': ('gpdma_v1_h5_h5e5', ()),
        'EXTI': ('exti_h5_h5e5', ()), 'DBGMCU': ('dbgmcu_h5_h5e5', ()),
        # RM0517 54.7 (table 586), 55.7, 56.6, 57.6 and 58.6
        **{f'LPTIM{number}': ('lptim_v2_u5', ('encoder',)) for number in (1, 2, 3, 5, 6)},
        'LPTIM4': ('lptim_v2_basic_u5', ()), 'IWDG': ('iwdg_v3_u0', ()), 'WWDG': ('wwdg_v2', ()),
        'RTC': ('rtc_v3_u5', ('or',)), 'TAMP': ('tamp_v1_h5', ())}


# no described chip is of this series, so all peripherals are here. Which of them an MCU has is
# by its header.
BLOCKS = {
    (f'STM32H5{line}', name): item for line in _LINES
    for part in (
        _TIMERS, _COMMUNICATION, _ANALOG, _MEDIA, _COMPUTING, _system(line))
    for name, item in part.items()}

# RM0517 69.11 and 13.4
RESET_VALUES = {
    (f'STM32H5{line}', name): values for line in _LINES for name, values in {
        'ETH': {'MACVR': 0x00003354},
        'GPIOA': {'MODER': 0xABFFFFFF, 'OSPEEDR': 0x0C000000, 'PUPDR': 0x64000000},
        'GPIOB': {'MODER': 0xFFFFFEBF, 'OSPEEDR': 0x000000C0, 'PUPDR': 0x00000100},
        **{f'GPIO{port}': {'MODER': 0xFFFFFFFF} for port in 'CDEFGHIJK'}}.items()}


def _numbered(first, names):
    """Sources with consecutive numbers"""
    return {name: first + index for index, name in enumerate(names)}


def _comparators(first):
    """Both comparators, the first one has this number"""
    return {'COMP1_OUT': first, 'COMP2_OUT': first + 1}


def _others(number):
    """ETR of the other general purpose timers"""
    return {f'TIM{item}_ETR': 6 + item for item in (2, 3, 4, 5) if item != number}


def _watchdogs(adc, first=3):
    """Analog watchdogs of an ADC"""
    return _numbered(first, (f'ADC{adc}_AWD{number}' for number in (1, 2, 3)))


# RM0517 table 290, all three ADC have the same triggers
_ADC = {
    'CFGR.EXTSEL': {
        **_numbered(0, (
            'TIM1_CC1', 'TIM1_CC2', 'TIM1_CC3', 'TIM2_CC2', 'TIM3_TRGO', 'TIM4_CC4', 'EXTI11',
            'TIM8_TRGO', 'TIM8_TRGO2', 'TIM1_TRGO', 'TIM1_TRGO2', 'TIM2_TRGO', 'TIM4_TRGO',
            'TIM6_TRGO', 'TIM15_TRGO', 'TIM3_CC4', 'EXTI15')),
        'LPTIM1_CH1': 18, 'LPTIM2_CH1': 19, 'PLAY1_OUT7': 20},
    'JSQR.JEXTSEL': {
        **_numbered(0, (
            'TIM1_TRGO', 'TIM1_CC4', 'TIM2_TRGO', 'TIM2_CC1', 'TIM3_CC4', 'TIM4_TRGO', 'EXTI15',
            'TIM8_CC4', 'TIM1_TRGO2', 'TIM8_TRGO', 'TIM8_TRGO2', 'TIM3_CC3', 'TIM3_TRGO',
            'TIM3_CC1', 'TIM6_TRGO', 'TIM15_TRGO')),
        'LPTIM1_CH1': 18, 'LPTIM2_CH1': 19, 'PLAY1_OUT9': 20}}
# RM0517 tables 511, 516, 535 to 540, 559, 560, 571 and 572. Fields where only the pin is possible
# aren't here.
_BY_COMP = {'TISEL.TI1SEL': {'GPIO': 0, **_comparators(2)}}
_TIM2_TI = {
    'TISEL.TI1SEL': {'GPIO': 0, 'ETH_PPS': 1, **_comparators(2), 'PLAY1_OUT3': 4},
    'TISEL.TI2SEL': {'GPIO': 0, **_comparators(1), 'PLAY1_OUT4': 3}}
_TIMER_VALUES = {
    'TIM1': {**_BY_COMP, 'AF1.ETRSEL': {'GPIO': 0, **_comparators(1), **_watchdogs(1)}},
    'TIM8': {
        **_BY_COMP,
        'AF1.ETRSEL': {'GPIO': 0, **_comparators(1), **_watchdogs(2), **_watchdogs(3, 6)}},
    'TIM2': {**_TIM2_TI, 'AF1.ETRSEL': {
        'GPIO': 0, **_comparators(1), 'LSE': 3, 'SAI1_FS_A': 4, 'SAI1_FS_B': 5, **_others(2),
        'OTG_HS_SOF': 12, 'OTG_FS_SOF': 13, 'ETH_PPS': 14, 'PLAY1_OUT0': 15}},
    'TIM3': {**_TIM2_TI, 'AF1.ETRSEL': {
        'GPIO': 0, **_comparators(1), **_watchdogs(2), **_others(3), 'ETH_PPS': 14,
        'PLAY1_OUT0': 15}},
    'TIM4': {**_BY_COMP, 'AF1.ETRSEL': {'GPIO': 0, **_comparators(1), **_others(4)}},
    'TIM5': {**_BY_COMP, 'AF1.ETRSEL': {
        'GPIO': 0, 'SAI2_FS_A': 1, 'SAI2_FS_B': 2, **_comparators(6), **_others(5),
        'OTG_HS_SOF': 12, 'OTG_FS_SOF': 13}},
    'TIM12': {
        'TISEL.TI1SEL': {'GPIO': 0, **_comparators(2), 'HSI_DIV1024': 4, 'CSI_DIV128': 5},
        'TISEL.TI2SEL': {'GPIO': 0, 'COMP2_OUT': 1}},
    'TIM13': {'TISEL.TI1SEL': {'GPIO': 0, 'I3C1_IBIACK': 1, **_comparators(2)}},
    'TIM14': {'TISEL.TI1SEL': {'GPIO': 0, 'I3C2_IBIACK': 1, **_comparators(2)}},
    'TIM15': {
        'TISEL.TI1SEL': {
            'GPIO': 0, 'TIM2_CH1': 1, 'TIM3_CH1': 2, 'TIM4_CH1': 3, 'LSE': 4, 'CSI_DIV128': 5,
            'MCO2': 6, **_comparators(8)},
        'TISEL.TI2SEL': {
            'GPIO': 0, 'TIM2_CH2': 1, 'TIM3_CH2': 2, 'TIM4_CH2': 3, **_comparators(4)}},
    'TIM16': {'TISEL.TI1SEL': {
        'GPIO': 0, 'LSI': 1, 'LSE': 2, 'RTC_WKUP': 3, **_comparators(8)}},
    'TIM17': {'TISEL.TI1SEL': {'GPIO': 0, 'HSE_1MHZ': 2, 'MCO1': 3, **_comparators(8)}}}

# RM0517 tables 591 to 597. The last one has LPTIM3, LPTIM4 and LPTIM5 in its columns, but LPTIM3,
# LPTIM5 and LPTIM6 in its title, as the HAL driver.
_ALARMS = {'GPIO': 0, 'RTC_ALARMA': 1, 'RTC_ALARMB': 2, 'RTC_TAMP1': 3}
_IC = {'GPIO': 0, **_comparators(1)}
_IN = {'CFGR2.IN1SEL': {'GPIO': 0, 'COMP1_OUT': 1}, 'CFGR2.IN2SEL': {'GPIO': 0, 'COMP2_OUT': 1}}
_IN_BY_PLAY = {
    'CFGR2.IN1SEL': {'GPIO': 0, 'COMP1_OUT': 1, 'PLAY1_OUT3': 2},
    'CFGR2.IN2SEL': {'GPIO': 0, 'COMP2_OUT': 1, 'PLAY1_OUT4': 2},
    'CFGR2.IC1SEL': {**_IC, 'PLAY1_OUT5': 3}}
_LPTIM_VALUES = {
    'LPTIM1': {
        'CFGR.TRIGSEL': {
            **_ALARMS, 'RTC_TAMP2': 4, 'GPDMA1_CH1_TC': 5, 'COMP1_OUT': 6, 'PLAY1_OUT0': 7},
        **_IN_BY_PLAY,
        'CFGR2.IC2SEL': {'GPIO': 0, 'LSI': 1, 'LSE': 2, 'HSE_1MHZ': 3}},
    'LPTIM2': {
        'CFGR.TRIGSEL': {
            **_ALARMS, 'GPDMA1_CH0_TC': 4, 'GPDMA1_CH4_TC': 5, 'COMP1_OUT': 6,
            'PLAY1_OUT0': 7},
        **_IN_BY_PLAY,
        'CFGR2.IC2SEL': {'GPIO': 0, 'HSI_DIV1024': 1, 'CSI_DIV128': 2, 'HSI_DIV8': 3}},
    'LPTIM3': {
        'CFGR.TRIGSEL': {**_ALARMS, 'RTC_TAMP2': 4, 'RTC_TAMP3': 5, **_comparators(6)}, **_IN,
        'CFGR2.IC1SEL': _IC, 'CFGR2.IC2SEL': _IC},
    'LPTIM4': {
        'CFGR.TRIGSEL': {**_ALARMS, 'RTC_TAMP2': 4, 'RTC_TAMP3': 5, **_comparators(6)},
        'CFGR2.IN1SEL': _IN['CFGR2.IN1SEL']},
    **{f'LPTIM{number}': {
        'CFGR.TRIGSEL': {**_ALARMS, **_comparators(6)}, **_IN,
        'CFGR2.IC1SEL': {**_IC, f'I3C{number - 4}_IBIACK': 3},
        'CFGR2.IC2SEL': {'GPIO': 0, 'COMP1_OUT': 1, 'EVENTOUT': 2}} for number in (5, 6)}}

# RM0517 table 132. The number needs 7 bits, as in the register, the table says 6.
_GPDMA_TRIGGERS = {
    **_numbered(0, (
        *(f'EXTI{number}' for number in range(8)), 'TAMP_TRG1', 'TAMP_TRG2', 'TAMP_TRG3',
        'LPTIM1_CH1', 'LPTIM1_CH2', 'LPTIM2_CH1', 'LPTIM2_CH2', 'RTC_ALARMA', 'RTC_ALARMB',
        'RTC_WKUP',
        *(f'GPDMA{dma}_CH{channel}_TC' for dma in (1, 2) for channel in range(8)),
        'TIM2_TRGO', 'TIM15_TRGO', 'TIM12_TRGO', 'LPTIM3_CH1', 'LPTIM3_CH2', 'LPTIM4_OUT',
        'LPTIM5_CH1', 'LPTIM5_CH2', 'LPTIM6_CH1', 'LPTIM6_CH2', 'COMP1_OUT', 'EVENTOUT',
        'COMP2_OUT', 'DMA2D_TC', 'DMA2D_CTC', 'DMA2D_TW',
        *(f'DMA2D_GPFLAG{number}' for number in range(4)),
        'JPEG_IFT', 'JPEG_IFNF', 'JPEG_OFT', 'JPEG_OFNE', 'JPEG_EOC',
        *(f'GFXTIM_EV{number}' for number in (1, 2, 3, 4)), 'LTDC_LI',
        *(f'GPDMA{dma}_CH{channel}_TC' for dma in (1, 2) for channel in range(8, 12)),
        'PLAY1_OUT15'))}

# RM0517 table 344, 0 is TRGO and in filters 1 is OLD
_MDF_TRIGGERS = {'TRGO': 0, **_numbered(2, (
    'TIM1_TRGO', 'TIM1_TRGO2', 'TIM8_TRGO', 'TIM8_TRGO2', 'TIM3_TRGO', 'TIM4_TRGO', 'TIM16_CC1',
    'TIM6_TRGO', 'TIM7_TRGO', 'ADF1_SAD_DET', 'EXTI11', 'EXTI15', 'LPTIM1_CH1', 'ADF1_TRGO'))}
# RM0517 table 365
_ADF_TRIGGERS = {'TRGO': 0, 'EXTI15': 2}

_VALUES = {
    **_TIMER_VALUES, **_LPTIM_VALUES, 'ADC1': _ADC, 'ADC2': _ADC, 'ADC3': _ADC,
    # RM0517 table 314
    'DAC1': {'CR.TSEL': {
        'SOFTWARE': 0, 'TIM1_TRGO': 1, 'TIM2_TRGO': 2, 'TIM4_TRGO': 3, 'TIM5_TRGO': 4,
        'TIM6_TRGO': 5, 'TIM7_TRGO': 6, 'TIM8_TRGO': 7, 'TIM15_TRGO': 8, 'LPTIM1_CH1': 11,
        'LPTIM2_CH1': 12, 'EXTI9': 13, 'PLAY1_OUT11': 14, 'PLAY1_OUT12': 15}},
    'GPDMA1': {'CxTR2.TRIGSEL': _GPDMA_TRIGGERS}, 'GPDMA2': {'CxTR2.TRIGSEL': _GPDMA_TRIGGERS},
    'MDF1': {
        'CKGCR.TRGSRC': _MDF_TRIGGERS, 'DFLTxCR.TRGSRC': {'OLD': 1, **_MDF_TRIGGERS}},
    'ADF1': {'CKGCR.TRGSRC': _ADF_TRIGGERS, 'DFLTxCR.TRGSRC': _ADF_TRIGGERS}}


def _existing(items, line):
    """Constants ordered by number, the ones of the high speed USB only when the MCU has it

    They are the last ones, so chips with it can include the ones without it.
    """
    def _order(item):
        return item[0].startswith('OTG_HS_'), item[1]

    return {
        name: number for name, number in sorted(items.items(), key=_order)
        if line in _WITH_HS or not name.startswith('OTG_HS_')}


VALUES = {
    (f'STM32H5{line}', name): {
        field: _existing(items, line) for field, items in values.items()}
    for line in _LINES for name, values in _VALUES.items()}

# RM0517 7.3.4 (table 39), DS14971 table 20 and DS14972 table 21
CLOCKS = {
    f'STM32H5{line}': {
        'ref': 'RM0517 7.3.4 (table 39), 10.7.1, 11.4.8, ' + (
            'DS14972 table 21' if line in _WITH_AES else 'DS14971 table 20'),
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
    for line in _LINES}

# names which other STM32H5 don't have
HEADER_NAMES = {'h5': {
    **{f'GTZC_MPCBB{number}': f'GTZC1_MPCBB{number}' for number in (4, 5)},
    **{f'RAMCFG_SRAM{number}': 'RAMCFG' for number in (4, 5)}}}

# RM0517 19.1 (table 166). The name LCD is the segment LCD in other series. Headers of H5E4 and H5E5
# have the interrupt of OTFDEC2, but not OTFDEC2.
IRQ_OWNERS = {
    ('h5', 'LCD'): ('LTDC',), ('h5', 'LCD_GBL_ERROR'): ('LTDC',),
    ('h5', 'OTFDEC2'): ('OTFDEC2', 'OCTOSPI2')}
IRQS = {
    **{(f'STM32H5{line}', 'LTDC'): {
        'LTDC': 145, 'LTDC_ER': 146, 'LCD': False, 'LCD_GBL_ERROR': False}
       for line in _LINES},
    **{(f'STM32H5{line}', 'OCTOSPI2'): {'OTFDEC2': False} for line in _LINES}}

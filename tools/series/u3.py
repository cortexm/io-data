"""Rules of STM32U3 by RM0487

There are four silicons: U335 and U345 (DEV_ID 0x42C), U356 and U366 (0x42B), U375 and U385
(0x454), U3B5 and U3C5 (0x42A). Addresses of peripherals are the non-secure ones, as in L5.

U335 and U345 are in no manual, everything about them is only by their headers,
STM32_open_pin_data and the HAL driver, the rest is as in U356. Which MCU has AES, SAES, CCB, PKA
and ADF1 is by chapters of the manual and by headers, its table 4 is wrong.
"""

_SMALL = ('35', '45')
_LCD = ('56', '66')
_MID = ('75', '85')
_BIG = ('B5', 'C5')
_U3 = (*_SMALL, *_LCD, *_MID, *_BIG)


def _of_silicon(line, small, lcd, mid, big):
    """What is right for the silicon of a line"""
    if line in _SMALL:
        return small
    if line in _LCD:
        return lcd
    return mid if line in _MID else big


def _timers(line):
    """RM0487 37.6 (table 386), 38.5 (table 401), 39.4, 40.6, 41.7 and 41.8 (table 441)

    Break inputs 3 and 4 are connected to HSP1.
    """
    comp = ('comp1', 'comp2')
    general = (
        'ch1', 'ch2', 'ch34', 'updown', 'slave', 'etr', 'trgo', 'dma', 'dma_ch2', 'occs', *comp,
        'adsync')
    breaks = (*comp, 'cmp3', 'cmp4') if line in _BIG else comp
    advanced = 'tim_v3_advanced_u5', (
        *general, 'ch56', 'break', 'break2', 'sbif', *breaks[2:])
    one_channel = 'tim_v3_1ch_break_u5', ('ch1', 'dma', 'break', 'occs', *breaks)
    return {
        'TIM1': advanced, 'TIM8': advanced,
        **{f'TIM{number}': ('tim_v3_32b_u5', general) for number in (2, 3, 4)},
        **{f'TIM{number}': ('tim_v3_basic_u3', ('trgo', 'dma', 'adsync'))
           for number in (6, 7)},
        'TIM12': ('tim_v3_2ch_h5', ('ch1', 'ch2', 'slave', 'trgo')),
        'TIM15': (
            'tim_v3_2ch_break_u5',
            ('ch1', 'ch2', 'slave', 'trgo', 'dma', 'break', 'occs', *breaks, 'adsync')),
        'TIM16': one_channel, 'TIM17': one_channel}


def _communication(line):
    """Peripherals for communication, MCU without some of them has no rule in use"""
    usart = 'usart_v3_u5', ('uart', 'sync', 'smartcard')
    uart = 'usart_v3_u5', ('uart',)
    # I3C1 of U356 and U366 is another one, it has its own chapter
    i3c = 'i3c_v2_u3', _of_silicon(line, (), ('i2c_target',), (), ())
    return {
        # 48.9 (table 501), 49.16, 50.16, 51.8 (tables 554 and 555) and 52.7
        **{f'I2C{number}': ('i2c_v2_u5', ('wakeup', 'smbus', 'autocr'))
           for number in (1, 2, 3, 4)},
        'I3C1': i3c, 'I3C2': i3c,
        'USART1': usart, 'USART2': usart, 'USART3': usart, 'UART4': uart, 'UART5': uart,
        'LPUART1': ('lpuart_v3_u5', ()),
        # 53.8 (table 577), 54.6 (table 585), 55.5 and 56.6
        'SPI1': ('spi_v4', ('autocr',)), 'SPI2': ('spi_v4', ('autocr',)),
        'SPI3': ('spi_v4_limited', ('autocr',)), 'SPI4': ('spi_v4_limited', ('autocr',)),
        'SAI1': ('sai_h7_l5', ('pdm',)),
        'FDCAN1': ('fdcan_v1', ('ckdiv',)), 'FDCAN2': ('fdcan_v1', ()),
        'USB': ('usb_v2_u5', ()),
        # 20.7 (table 165), 21.10 and 22.5
        'OCTOSPI1': ('octospi_v1', ('refresh',)), 'SDMMC1': ('sdmmc_v3', ()),
        'DLYB_SDMMC1': ('dlyb_v1', ()), 'DLYB_OCTOSPI1': ('dlyb_v1', ())}


def _analog(line):
    """RM0487 23 to 30"""
    return {
        # 23.7, 23.8, 24.7 and 25.5. U335 and U345 have only ADC1.
        'ADC1': ('adc_h7_u3', ()), 'ADC2': ('adc_h7_u3', ()),
        'ADC1_COMMON': ('adc_common_h7_u3', ()),
        'ADC12_COMMON': ('adc_common_h7_u3', ('dual',)),
        'DAC1': ('dac_g4_u5', ('autocr',)), 'VREFBUF': ('vrefbuf_u5', ()),
        # 26.6, 27.5, 28.8, 29.6 and 30.7 (table 278)
        'COMP': ('comp_g0_u3', ('comp2',)),
        'OPAMP': (_of_silicon(
            line, 'opamp_l4_u3_1amp', 'opamp_l4_u3', 'opamp_l4_u3', 'opamp_l4_u3'), ()),
        'ADF1': ('adf_v1_u3', ()), 'LCD': ('lcd_v1', ('bufen',)),
        'TSC': (_of_silicon(line, 'tsc_v1_7g', 'tsc_v1_7g', 'tsc_v1_7g', 'tsc_v1'), ())}


def _system(line):
    """Memories, clocks, DMA, TrustZone and other parts of the system"""
    return {
        # 5.2 to 5.7, MPCBB has a register for each 16 KB of its memory
        'GTZC1_TZSC': ('tzsc_u3', ()), 'GTZC1_TZIC': ('tzic_u3', ()),
        'GTZC1_MPCBB1': (_of_silicon(
            line, 'mpcbb_v1_1sb', 'mpcbb_v1_8sb', 'mpcbb_v1_12sb', 'mpcbb_v1_12sb'), ('priv',)),
        'GTZC1_MPCBB2': ('mpcbb_v1_4sb', ('priv',)),
        'GTZC1_MPCBB3': ('mpcbb_v1_20sb', ('priv',)),
        'GTZC1_MPCBB4': ('mpcbb_v1_5sb', ('priv',)),
        # 6.6, 7.10, 8.7, 9.5, 10.5 and 11.7
        'RAMCFG': (_of_silicon(
            line, 'ramcfg_v1_u3', 'ramcfg_v1_u3', 'ramcfg_v1_u3', 'ramcfg_v1_u3b5'), ()),
        'FLASH': ('flash_u3', _of_silicon(line, (), (), ('bl_hslv',), ('sram3',))),
        'ICACHE': ('icache_v1', ('remap',)),
        'PWR': ('pwr_u3', _of_silicon(
            line, ('vddio2', 'pb7'), ('wkup10', 'porte', 'pb7'), ('vddio2', 'porte', 'portg'),
            ('vddio2', 'porte', 'portg', 'portf', 'pb7'))),
        'RCC': ('rcc_u3', ()), 'CRS': ('crs_f0_7bit', ()),
        # 12.6, 13.3, 15.8, 17.4, 18.4 and 57.12.4
        **{f'GPIO{port}': ('gpio_v2_u5', ('brr', 'lckr', 'afr')) for port in 'ABCDEFGH'},
        'SYSCFG': ('syscfg_u3', _of_silicon(
            line, ('vddio2',), (), ('vddio2',), ('vddio2', 'tsc_comp'))),
        'GPDMA1': ('gpdma_v1_u3', ()), 'EXTI': ('exti_u3', ('comp2',)),
        'CRC': ('crc_v3_u0', ()), 'DBGMCU': ('dbgmcu_u3', ()),
        # 42.7 (table 453), 44.7, 45.6, 46.6 and 47.6
        'LPTIM1': ('lptim_v2_u5', ('encoder',)), 'LPTIM2': ('lptim_v2_u5', ('encoder',)),
        'LPTIM3': ('lptim_v2_u5', ()), 'LPTIM4': ('lptim_v2_basic_u5', ()),
        'IWDG': ('iwdg_v3_u0', ()), 'WWDG': ('wwdg_v2', ()),
        'RTC': ('rtc_v3_u5', ('tampts',)), 'TAMP': ('tamp_v1_u3', ())}


def _computing(line):
    """RM0487 19.7, 31.7, 32.7, 33.8 (table 301), 34.8 (table 315), 35.6 and 36.8"""
    return {
        'HSP1': ('hsp_v1', ()), 'RNG': ('rng_v3_h5', ()), 'HASH': ('hash_f4_u3', ()),
        'AES': ('aes_f4_u5', ()), 'SAES': ('saes_v1', ('gcm',)), 'CCB': ('ccb_v1', ()),
        'PKA': ('pka_v1_h5_h543', ())}


# no described chip is of this series, so all peripherals are here. Which of them an MCU has is
# by its header.
BLOCKS = {
    (f'STM32U3{line}', name): item for line in _U3
    for part in (_timers, _communication, _analog, _system, _computing)
    for name, item in part(line).items()}


def _resets(line):
    """What the block has different: RM0487 12.6, 10.5 and 57.12.4

    RCC has the values of smaller MCUs. Reserved bits 15:12 of IDCODE are 6.
    """
    return {
        'GPIOA': {'MODER': 0xABFFFFFF, 'OSPEEDR': 0x0C000000, 'PUPDR': 0x64000000},
        'GPIOB': {'MODER': 0xFFFFFEBF, 'OSPEEDR': 0x000000C0, 'PUPDR': 0x00000100},
        **{f'GPIO{port}': {'MODER': 0xFFFFFFFF} for port in 'CDEFG'},
        'GPIOH': {'MODER': 0x000000CF, 'SECCFGR': 0x0000000B},
        'RCC': _of_silicon(
            line, {}, {}, {}, {'AHB1ENR1': 0xC0000100, 'AHB2ENR1': 0xC0000000}),
        'DBGMCU': {'IDCODE': _of_silicon(line, 0x642C, 0x642B, 0x6454, 0x642A)}}


RESET_VALUES = {
    (f'STM32U3{line}', name): values
    for line in _U3 for name, values in _resets(line).items() if values}


def _numbered(first, names):
    """Sources with consecutive numbers"""
    return {name: first + index for index, name in enumerate(names)}


def _autonomous(exti, lptim, field='AUTOCR.TRIGSEL'):
    """Triggers of the autonomous mode, tables 504, 524, 541, 558, 570, 580 and 581"""
    return {field: {
        **_numbered(0, [f'GPDMA1_CH{number}_TC' for number in range(4)]),
        f'EXTI{exti[0]}': 4, f'EXTI{exti[1]}': 5, 'LPTIM1_CH1': 6, f'LPTIM{lptim}_CH1': 7,
        'COMP1_OUT': 8, 'COMP2_OUT': 9, 'RTC_ALARMA': 10, 'RTC_WKUP': 11}}


_COMP = {'GPIO': 0, 'COMP1_OUT': 1, 'COMP2_OUT': 2}
_ALARMS = {'GPIO': 0, 'RTC_ALARMA': 1, 'RTC_ALARMB': 2}
_COMP_TRIGGERS = {'COMP1_OUT': 6, 'COMP2_OUT': 7}
_IN1 = {'GPIO': 0, 'COMP1_OUT': 1}
_IN2 = {'GPIO': 0, 'COMP2_OUT': 1}
# tables 458 to 465
_LPTIM_VALUES = {
    'LPTIM1': {
        'CFGR.TRIGSEL': {
            **_ALARMS, 'TAMP_TRG1': 3, 'TAMP_TRG2': 4, 'GPDMA1_CH2_TC': 5, **_COMP_TRIGGERS},
        'CFGR2.IN1SEL': _IN1, 'CFGR2.IN2SEL': _IN2,
        'CFGR2.IC1SEL': {**_COMP, 'I3C2_IBIACK': 3},
        'CFGR2.IC2SEL': {'GPIO': 0, 'LSI': 1, 'LSE': 2}},
    'LPTIM2': {
        'CFGR.TRIGSEL': {
            **_ALARMS, 'TAMP_TRG1': 3, 'GPDMA1_CH0_TC': 4, 'GPDMA1_CH4_TC': 5,
            **_COMP_TRIGGERS},
        'CFGR2.IN1SEL': _IN1, 'CFGR2.IN2SEL': _IN2,
        'CFGR2.IC1SEL': {**_COMP, 'I3C1_IBIACK': 3},
        'CFGR2.IC2SEL': {'GPIO': 0, 'HSI_DIV256': 1, 'MSIS_DIV1024': 2, 'MSIS_DIV4': 3}},
    'LPTIM3': {
        'CFGR.TRIGSEL': {
            **_ALARMS, 'TAMP_TRG1': 3, 'GPDMA1_CH1_TC': 4, 'TAMP_TRG3': 5, **_COMP_TRIGGERS},
        'CFGR2.IN1SEL': _IN1, 'CFGR2.IC1SEL': {**_COMP, 'I3C1_IBIACK': 3},
        'CFGR2.IC2SEL': {'GPIO': 0, 'I3C2_IBIACK': 1}},
    'LPTIM4': {
        'CFGR.TRIGSEL': {
            **_ALARMS, 'GPDMA1_CH3_TC': 3, 'TAMP_TRG2': 4, 'TAMP_TRG3': 5, **_COMP_TRIGGERS},
        'CFGR2.IN1SEL': _IN1}}

_CLOCKS_OF_ETR = {**_COMP, 'MSIK': 3, 'HSI': 4}
_ADVANCED = {
    'TISEL.TI1SEL': _COMP,
    'AF1.ETRSEL': {
        **_CLOCKS_OF_ETR, **{f'ADC1_AWD{number}': 7 + number for number in (1, 2, 3)},
        **{f'ADC2_AWD{number}': 10 + number for number in (1, 2, 3)}}}
_TWO_CHANNELS = {
    'TISEL.TI1SEL': {'GPIO': 0, 'LSE': 1, 'COMP1_OUT': 2, 'COMP2_OUT': 3, 'I3C1_IBIACK': 4},
    'TISEL.TI2SEL': {'GPIO': 0, 'COMP2_OUT': 1, 'I3C2_IBIACK': 2}}
_ONE_CHANNEL = {
    'GPIO': 0, 'MCO': 2, 'HSE_DIV32': 3, 'RTC_WKUP': 4, 'LSE': 5, 'LSI': 6, 'MSIS_DIV1024': 7,
    'MSIS_DIV4': 8, 'HSI_DIV256': 9}
# 37.3.2 (table 385), 38.4.2 (table 409), 40.3.2, tables 438 and 439. TI2SEL to TI4SEL which
# aren't here have only the pin.
_TIMER_VALUES = {
    'TIM1': _ADVANCED, 'TIM8': _ADVANCED,
    'TIM2': {
        'TISEL.TI1SEL': _COMP, 'TISEL.TI2SEL': _COMP, 'TISEL.TI4SEL': _COMP,
        'AF1.ETRSEL': {
            **_CLOCKS_OF_ETR, 'TIM3_ETR': 8, 'TIM4_ETR': 9, 'LSE': 11, 'USB_SOF': 13}},
    'TIM3': {
        'TISEL.TI1SEL': _COMP, 'TISEL.TI2SEL': _COMP,
        'AF1.ETRSEL': {
            **_CLOCKS_OF_ETR, 'TIM2_ETR': 8, 'TIM4_ETR': 9, 'ADC1_AWD1': 11, 'ADC1_AWD2': 12,
            'ADC1_AWD3': 13}},
    'TIM4': {
        'TISEL.TI1SEL': _COMP, 'TISEL.TI2SEL': _COMP,
        'AF1.ETRSEL': {**_CLOCKS_OF_ETR, 'MSIS': 5, 'TIM3_ETR': 8}},
    'TIM12': _TWO_CHANNELS, 'TIM15': _TWO_CHANNELS,
    'TIM16': {'TISEL.TI1SEL': {**_ONE_CHANNEL, 'I3C1_IBIACK': 10}},
    'TIM17': {'TISEL.TI1SEL': {**_ONE_CHANNEL, 'I3C2_IBIACK': 10}}}

# table 206
_ADC_VALUES = {
    'CFGR1.EXTSEL': {
        **_numbered(0, (
            'TIM1_CC1', 'TIM1_CC2', 'TIM1_CC3', 'TIM2_CC2', 'TIM3_TRGO', 'TIM4_CC4', 'EXTI11',
            'TIM8_TRGO', 'TIM8_TRGO2', 'TIM1_TRGO', 'TIM1_TRGO2', 'TIM2_TRGO', 'TIM4_TRGO',
            'TIM6_TRGO', 'TIM15_TRGO', 'TIM3_CC4', 'EXTI15')),
        'LPTIM1_CH1': 18, 'LPTIM2_CH1': 19, 'LPTIM3_CH1': 20, 'LPTIM4_OUT': 21},
    'JSQR.JEXTSEL': {
        **_numbered(0, (
            'TIM1_TRGO', 'TIM1_CC4', 'TIM2_TRGO', 'TIM2_CC1', 'TIM3_CC4', 'TIM4_TRGO', 'EXTI15',
            'TIM8_CC4', 'TIM1_TRGO2', 'TIM8_TRGO', 'TIM8_TRGO2', 'TIM3_CC3', 'TIM3_TRGO',
            'TIM3_CC1', 'TIM6_TRGO', 'TIM15_TRGO')),
        'LPTIM1_CH2': 18, 'LPTIM2_CH2': 19, 'LPTIM3_CH1': 20, 'LPTIM4_OUT': 21}}
# table 128
_GPDMA_TRIGGERS = {
    **_numbered(0, (
        *(f'EXTI{number}' for number in range(8)), 'TAMP_TRG1', 'TAMP_TRG2', 'TAMP_TRG3',
        'LPTIM1_CH1', 'LPTIM1_CH2', 'LPTIM2_CH1', 'LPTIM2_CH2', 'LPTIM4_OUT', 'COMP1_OUT',
        'COMP2_OUT', 'RTC_ALARMA', 'RTC_ALARMB', 'RTC_WKUP')),
    **_numbered(22, (
        *(f'GPDMA1_CH{number}_TC' for number in range(12)),
        *(f'HSP1_TRGO{number}' for number in range(4)),
        *(f'HSP1_GPO{number}' for number in range(4)),
        'TIM2_TRGO', 'TIM15_TRGO', 'TIM8_TRGO', 'TIM12_TRGO')),
    'ADC2_AWD1': 57, 'ADC1_AWD1': 58}
# 19.4.2
_HSP_TRIGGERS = _numbered(0, (
    *(f'GPDMA1_CH{number}_TC' for number in range(4)), 'EXTI0', 'EXTI1', 'TIM1_TRGO',
    'TIM1_TRGO2', 'TIM2_TRGO', 'TIM3_TRGO', 'TIM6_TRGO', 'TIM7_TRGO', 'TIM8_TRGO', 'TIM8_TRGO2',
    'TIM15_TRGO', 'LPTIM1_CH1', 'LPTIM1_CH2', 'LPTIM2_CH1', 'LPTIM2_CH2', 'ADF1_SAD_DET'))
# 28.8.3 and table 253, TRGO is the software trigger of the peripheral itself. The external one is
# selected by TRGISEL, its constants are in the block.
_ADF_TRIGGERS = {'TRGO': 0, 'EXTERNAL': 2}


def _i3c_triggers():
    """Tables 524 and 541"""
    (field, triggers), = _autonomous((5, 9), 2, 'CFGR.TRIGSEL').items()
    return {field: {**triggers, 'TIM15_TRGO': 12, 'TIM16_CC1': 13, 'TIM12_TRGO': 14}}


_VALUES = {
    **{f'SPI{number}': _autonomous((4, 9), 2) for number in (1, 2)},
    **{f'SPI{number}': _autonomous((4, 8), 3) for number in (3, 4)},
    **{f'I2C{number}': _autonomous((5, 9), 2) for number in (1, 2)},
    **{f'I2C{number}': _autonomous((5, 8), 3) for number in (3, 4)},
    **{name: _autonomous((6, 9), 2)
       for name in ('USART1', 'USART2', 'USART3', 'UART4', 'UART5')},
    'LPUART1': _autonomous((6, 8), 3), 'I3C1': _i3c_triggers(), 'I3C2': _i3c_triggers(),
    **_LPTIM_VALUES, **_TIMER_VALUES, 'ADC1': _ADC_VALUES, 'ADC2': _ADC_VALUES,
    # table 226
    'DAC1': {'CR.TSEL': {
        'SOFTWARE': 0, 'TIM1_TRGO': 1, 'TIM2_TRGO': 2, 'TIM4_TRGO': 3, 'TIM6_TRGO': 5,
        'TIM7_TRGO': 6, 'TIM8_TRGO': 7, 'TIM15_TRGO': 8, 'LPTIM1_CH1': 11, 'LPTIM3_CH1': 12,
        'EXTI9': 13}},
    'ADF1': {'CKGCR.TRGSRC': _ADF_TRIGGERS, 'DFLTxCR.TRGSRC': _ADF_TRIGGERS},
    'GPDMA1': {'CxTR2.TRIGSEL': _GPDMA_TRIGGERS},
    'HSP1': {f'TRGINSELR{number}.TRGxSEL': _HSP_TRIGGERS for number in range(3)}}


def _missing(line):
    """Peripherals with constants which the MCU doesn't have, headers say the same"""
    big = ('TIM8', 'TIM12', 'USART2', 'SPI4', 'I2C4', 'HSP1')
    return _of_silicon(
        line, (*big, 'ADC2', 'I2C2', 'I3C2', 'SPI3', 'UART5'),
        (*big, 'I2C2', 'I3C2', 'ADF1'), big, ())


def _existing(values, line):
    """Constants of a peripheral without the ones of missing sources, ordered by number"""
    return {
        field: {
            name: number
            for name, number in sorted(items.items(), key=lambda item: item[1])
            if name.split('_')[0] not in _missing(line)}
        for field, items in values.items()}


def _values(line):
    """Constants of all peripherals of an MCU, a field which has only the pin has none"""
    result = {}
    for name, values in _VALUES.items():
        if name not in _missing(line):
            values = _existing(values, line)
            result[name] = {field: items for field, items in values.items() if len(items) > 1}
    return result


VALUES = {
    (f'STM32U3{line}', name): values
    for line in _U3 for name, values in _values(line).items()}

# 16.2, debug components are by 57.9 and 57.11. Revision is r0p0 by the macro in headers, the
# manual doesn't have it, so CPUID is a guess.
CORES = {
    'u3': ('STM32L476', {
        'block': 'cm33', 'features': ['fpu', 'mpu', 'sau', 'dsp', 'etm', 'cti'],
        'SCB': {'reset_value': {'CPUID': 0x410FD210}, 'unverified': True},
        'SYSTICK': {'reset_value': {'CALIB': 0x000003E8}}})}


def _clocks(line):
    """Wait states are without the low-power read mode of FLASH (ACR.LPM)

    The booster (PWR.VOSR.BOOSTEN) is needed only above 24 MHz. Wait states of U335 and U345 are
    the ones of the HAL driver.
    """
    result = {
        'ref': 'RM0487 7.3.3 (table 43), 9.3.3 (table 103), 9.5.4',
        'max': {
            clock: {'RANGE1': 96, 'RANGE2': 48}
            for clock in ('SYSCLK', 'HCLK', 'PCLK1', 'PCLK2', 'PCLK3')},
        'scales': {
            name: {
                'settings': f'PWR.VOSR.R1EN={first}, PWR.VOSR.R2EN={1 - first}, '
                            'PWR.VOSR.BOOSTEN=1',
                'description': 'Without the booster the limit is 24 MHz'}
            for name, first in (('RANGE1', 1), ('RANGE2', 0))},
        'flash': [
            {'scale': 'RANGE1',
             'ACR.LATENCY': [25, 50, 75, 96] if line in _BIG else [32, 64, 96]},
            {'scale': 'RANGE2', 'ACR.LATENCY': [16, 32, 48]}]}
    if line in _SMALL:
        result |= {'ref': 'HAL driver of STM32U3, as in STM32U356', 'unverified': True}
    return result


CLOCKS = {f'STM32U3{line}': _clocks(line) for line in _U3}

HEADER_NAMES = {'u3': {
    'GTZC_TZSC1': 'GTZC1_TZSC', 'GTZC_TZIC1': 'GTZC1_TZIC',
    **{f'GTZC_MPCBB{number}': f'GTZC1_MPCBB{number}' for number in (1, 2, 3, 4)},
    # each memory has its own instance in the header
    **{f'RAMCFG_SRAM{number}': 'RAMCFG' for number in (1, 2, 3)},
    'USB_DRD_FS': 'USB', 'COMP1': 'COMP', 'COMP12': 'COMP', 'COMP12_COMMON': 'COMP',
    'OPAMP1': 'OPAMP', 'OPAMP12_COMMON': 'OPAMP'}}

IRQ_OWNERS = {
    # table 134: lines 16 and 19 to 22 of EXTI
    ('u3', 'PVD_PVM'): ('EXTI',), ('u3', 'GTZC'): ('GTZC1_TZIC',)}


def _devices(line, packages, codes):
    """Devices of one line without SVD"""
    return {f'STM32U3{line}{pins}{code}': None for code in codes for pins in packages}


# STM32_open_pin_data has neither it nor its pins in any package
MISSING = {f'STM32U3{line}': {'OPAMP2'} for line in _SMALL}

NOTES = {
    f'STM32U3{line}':
        'This MCU is neither in RM0487 nor in any other manual or datasheet which is available.'
        ' Peripherals, addresses, interrupts and memories are by the header, pins by'
        ' STM32_open_pin_data. What these two do not say is only a guess, as in STM32U356:'
        ' versions and features of blocks, values after reset, triggers and DMA requests.'
        ' OPAMP2 is only in the header, so it is not here.'
    for line in _SMALL}

# They are in no pack of ST and have no SVD, names are by STM32_open_pin_data
DEVICES = {'u3': {
    **_devices('35', 'CKR', 'BC'), **_devices('45', 'CKR', 'C'),
    **_devices('56', 'CKRV', 'CE'), **_devices('66', 'CKRV', 'E')}}

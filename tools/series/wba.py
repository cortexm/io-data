"""Rules of STM32WBA by RM0493 (WBA5), RM0515 (WBA6) and RM0521 (WBA2)

There are three silicons: WBA5x (DEV_ID 0x492), WBA6x (0x4B0) and WBA2x (0x4B2). WBA5M and WBA6M
are modules with WBA55 and WBA65. Addresses of peripherals are the non-secure ones, WBA50 doesn't
have TrustZone. WBA20 isn't in RM0521, nor in any other manual, datasheet or pack, so it isn't
imported.
"""

_WBA5 = ('50', '52', '54', '55', '5M')
_WBA6 = ('62', '63', '64', '65', '6M')
_WBA2 = ('23', '25')
_WBA = (*_WBA5, *_WBA6, *_WBA2)
# with ports D, E and G, more timers and communication
_WBA6_BIG = ('62', '64', '65', '6M')
_WITHOUT_COMP = ('50', '52', *_WBA2)


def _family(line, wba5, wba6, wba2):
    """What is right for the family of a line"""
    return wba5 if line in _WBA5 else wba6 if line in _WBA6 else wba2


def _comp(line):
    """Comparators, RM0493 chapter 22, RM0515 chapter 23 (WBA64 has only COMP1)"""
    if line in _WITHOUT_COMP:
        return ()
    return ('comp1',) if line == '64' else ('comp1', 'comp2')


def _timers(line):
    """RM0493 chapters 29 to 32, RM0515 30 to 33, RM0521 28 to 30"""
    comp = _comp(line)
    adsync = _family(line, (), ('adsync',), ('adsync',))
    general = (
        'ch1', 'ch2', 'ch34', 'updown', 'slave', 'etr', 'trgo', 'dma', 'dma_ch2', 'occs', *comp,
        *adsync)
    one_channel = 'tim_v3_1ch_break_u5', ('ch1', 'dma', 'break', 'occs', *comp)
    return {
        'TIM1': ('tim_v3_advanced_u5', (*general, 'ch56', 'break', 'break2', 'sbif')),
        # TIM3 has 16 bits, SVD of WBA5 has 32
        'TIM2': ('tim_v3_32b_u5', general), 'TIM3': ('tim_v3_u5', general),
        'TIM4': ('tim_v3_32b_u5', general), 'TIM16': one_channel, 'TIM17': one_channel,
        'LPTIM1': ('lptim_v2_u5', ('encoder',)), 'LPTIM2': ('lptim_v2_u5', ('encoder',))}


def _communication(line):
    """Peripherals for communication, MCU without some of them has no rule in use"""
    usart = 'usart_v3_u5', ('uart', 'sync', 'smartcard')
    return {
        **{f'I2C{number}': ('i2c_v2_u5', ('wakeup', 'smbus', 'autocr'))
           for number in range(1, 5)},
        'USART1': usart, 'USART2': usart, 'USART3': usart, 'LPUART1': ('lpuart_v3_u5', ()),
        'SPI1': ('spi_v4', ('autocr',)), 'SPI2': ('spi_v4', ('autocr',)),
        'SPI3': ('spi_v4_limited', ('autocr',)), 'SAI1': ('sai_h7_wb', ('pdm',)),
        'USB': ('usb_v2_wba', ()), 'OTG_HS': ('otg_hs_wba', ('phyc',)),
        'XSPI1': ('octospi_v1_wba', ()), 'DLYB_XSPI1': ('dlyb_v1', ()),
        'PTACONV': ('ptaconv_v1', ())}


_PWR = {
    '50': (), '52': (), '54': (), '55': ('smps', 'pa'), '5M': ('smps', 'pa'),
    '62': ('port_d', 'port_eg'), '63': ('smps', 'pa'), '64': ('port_d',),
    '65': ('smps', 'pa', 'port_d', 'port_eg'), '6M': ('smps', 'pa', 'port_d', 'port_eg'),
    '23': ('smps', 's2ret'), '25': ('smps', 'pa', 's2ret')}


def _system(line):
    """System peripherals, sections are in comments of blocks"""
    port = 'gpio_v2_l5', ('brr', 'lckr', 'afr')
    # with HSLVR, only ports D, E and G have it in RM0515 14.4
    fast_port = 'gpio_v2_u5', ('brr', 'lckr', 'afr')
    suffix = _family(line, 'wba', 'wba_wba6x', 'wba_wba2x')
    return {
        **{f'GPIO{name}': port for name in 'ABCH'},
        **{f'GPIO{name}': fast_port for name in 'DEG'},
        'WWDG': ('wwdg_v2', ()),
        'IWDG': (_family(line, 'iwdg_v3_u0', 'iwdg_v3_u0', 'iwdg_v3_wba'), ()),
        'RTC': ('rtc_v3_u5', ()),
        'TAMP': (_family(line, 'tamp_v1_wba', 'tamp_v1_wba', 'tamp_v1_wba_wba2x'), ()),
        'GPDMA1': (_family(line, 'gpdma_v1_wba', 'gpdma_v1_wba_wba6x', None), ()),
        'LPDMA1': ('lpdma_v1_wba', ()),
        'FLASH': (_family(line, 'flash_wba', 'flash_u5_wba6x', 'flash_wba_wba2x'), ()),
        'RAMCFG': ('ramcfg_v1_wba', _family(line, ('wpr2',), ('wpr2',), ())),
        'ICACHE': ('icache_v1', ('remap',)),
        'GTZC_TZSC': ('tzsc_wba', ('mpcwm',) if line == '25' else ()),
        'GTZC_TZIC': ('tzic_wba', _family(
            line, ('gpdma', 'sram6'), ('gpdma', 'sram6'), ('lpdma',))),
        'GTZC_MPCBB1': (_family(line, 'mpcbb_v1_4sb', 'mpcbb_v1_28sb', 'mpcbb_v1_4sb'), ('priv',)),
        'GTZC_MPCBB2': (_family(line, 'mpcbb_v1_4sb', 'mpcbb_v1_4sb', 'mpcbb_v1_2sb'), ('priv',)),
        'GTZC_MPCBB6': ('mpcbb_v1_1sb', ('priv',)),
        'PWR': (f'pwr_{suffix}', _PWR[line]),
        'RCC': (_family(line, 'rcc_wba', 'rcc_wba', 'rcc_wba_wba2x'), _family(
            line, () if line in ('50', '52') else ('lsi2', 'audio'), ('lsi2', 'audio'),
            ('audio',))),
        'SYSCFG': ('syscfg_wba', _family(line, (), ('vddio2', 'otg_hs'), ('abort',))),
        'EXTI': ('exti_wba', (*_comp(line), *_family(line, (), ('radio',), ()))),
        'HSEM': ('hsem_wba', ()),
        'DBGMCU': ('dbgmcu_wba', _family(
            line, ('gpdma',), ('gpdma', 'trace'), ('lpdma', 'trace', 'sleep')))}


def _others(line):
    """Analog peripherals, computing and TSC"""
    return {
        'ADC4': ('adc_g0_wba', _family(line, ('tim1',), ('tim1',), ())),
        'ADC4_COMMON': ('adc_common_wba', ()),
        'COMP': ('comp_g0_wba', ('comp2',) if 'comp2' in _comp(line) else ()),
        'VREFBUF': ('vrefbuf_u5', ()),
        'TSC': (_family(line, 'tsc_v1_u0', 'tsc_v1', None), ()),
        'CRC': (_family(line, 'crc_v3', 'crc_v3_u0', 'crc_v3'), ()),
        'RNG': (_family(line, 'rng_v2_u5', 'rng_v3_h5', 'rng_v3_h5'), ()),
        'HASH': (_family(line, 'hash_f4_u5', 'hash_f4_u5', 'hash_f4_h5_h503'), ()),
        'AES': (_family(line, 'aes_f4_u5', 'aes_f4_u5', 'aes_f4_wba'), ()),
        'SAES': ('saes_v1', ('gcm',)), 'PKA': ('pka_v1_wba', ()),
        'OTFDEC1': ('otfdec_v1_l5', ())}


def _is_there(name, line):
    """If the MCU has a peripheral, only the ones with own constants are known here

    Headers say the same.
    """
    return name not in {
        *(('I2C2', 'I2C4', 'SPI2', 'USART3', 'TIM4') if line not in _WBA6_BIG else ()),
        *(('I2C1', 'LPTIM2', 'TIM17', 'SPI1', 'USART2', 'TIM3') if line == '50' else ()),
        *(('SPI1', 'USART2', 'TIM1', 'TIM3') if line in _WBA2 else ())}


# no described chip is of this series, so all peripherals are here. Which of them an MCU has is
# by its header.
BLOCKS = {
    (f'STM32WBA{line}', name): item for line in _WBA
    for part in (_timers, _communication, _system, _others)
    for name, item in part(line).items() if item[0] and _is_there(name, line)}

# Tables 5. Headers have only the secure address of TZIC, and CCR as the common part of ADC4.
BASES = {
    **{(f'STM32WBA{line}', 'ADC4_COMMON'): 0x46021300 for line in _WBA},
    **{(f'STM32WBA{line}', 'GTZC_TZIC'): 0x40032800 for line in _WBA if line != '50'}}

# The radio has only an address (0x48020000) in the manuals and none of its registers is described
# there, it is used only by the firmware of ST. So it is no peripheral of ours.
MISSING = {f'STM32WBA{line}': {'RADIO'} for line in _WBA}

_GPIO_RESETS = {
    # RM0493 14.5 to 14.8
    'wba5': {
        'GPIOA': {'MODER': 0xABFFFFFF, 'OSPEEDR': 0x08000000, 'PUPDR': 0x64000000},
        'GPIOB': {'MODER': 0xFFFFFEBF, 'OSPEEDR': 0x00000080, 'PUPDR': 0x00000100},
        'GPIOC': {'MODER': 0xFC000000}, 'GPIOH': {'MODER': 0x000000C0}},
    # RM0515 14.5 to 14.10
    'wba6': {
        'GPIOA': {'MODER': 0xABFFFFFF, 'OSPEEDR': 0x08000000, 'PUPDR': 0x64000000},
        'GPIOB': {'MODER': 0xFFFFFEBF, 'OSPEEDR': 0x00000080, 'PUPDR': 0x00000100},
        'GPIOC': {'MODER': 0xFFFFFFFF}, 'GPIOD': {'MODER': 0xFFFFFFFF},
        'GPIOE': {'MODER': 0x00003FFF, 'SECCFGR': 0x0000007F},
        'GPIOG': {'MODER': 0xFFFFFFF0, 'SECCFGR': 0x0000FFFC},
        'GPIOH': {'MODER': 0x000000C0, 'SECCFGR': 0x00000008}},
    # RM0521 13.5 to 13.8
    'wba2': {
        'GPIOA': {'MODER': 0xABFFFC3F, 'OSPEEDR': 0x08000000, 'PUPDR': 0x64000000},
        'GPIOB': {'MODER': 0xC30F3EB0, 'OSPEEDR': 0x00000080, 'PUPDR': 0x00000100},
        'GPIOC': {'MODER': 0xFC000000}, 'GPIOH': {'MODER': 0x000000C0}}}


def _resets(line):
    """What the block has different"""
    return {
        **_GPIO_RESETS[_family(line, 'wba5', 'wba6', 'wba2')],
        # RM0515 45.13.7, RM0521 41.13.7, reserved bits 15:12 are 6
        'DBGMCU': _family(line, {}, {'IDCODE': 0x64B0}, {'IDCODE': 0x64B2}),
        # RM0515 15.3.8 and 15.3.10
        'SYSCFG': _family(line, {}, {'CCCSR': 0x0000000A, 'CCCR': 0x00007878}, {})}


RESET_VALUES = {
    (f'STM32WBA{line}', name): values
    for line in _WBA for name, values in _resets(line).items() if values}


def _numbered(first, names):
    """Sources with consecutive numbers"""
    return {name: first + index for index, name in enumerate(names)}


def _autonomous(dma, exti, *extra):
    """Triggers of the autonomous mode

    RM0493 tables 357, 358, 377, 389, 399 and 400, RM0515 370, 371, 390, 402, 412 and 413,
    RM0521 324, 325, 344, 356 and 366. Not all of them have LPTIM2 and COMP2.
    """
    known = {'LPTIM2_CH1': 7, 'COMP2_OUT': 9}
    return {'AUTOCR.TRIGSEL': {
        **_numbered(0, [f'{dma}_CH{number}_TC' for number in range(4)]),
        f'EXTI{exti[0]}': 4, f'EXTI{exti[1]}': 5, 'LPTIM1_CH1': 6, 'COMP1_OUT': 8,
        'RTC_ALARMA': 10, 'RTC_WKUP': 11, **{name: known[name] for name in extra}}}


def _communication_values(dma):
    """USART3 isn't in the title of RM0515 table 390, it is taken as USART1 and USART2"""
    usart = _autonomous(dma, (6, 9), 'LPTIM2_CH1', 'COMP2_OUT')
    i2c = _autonomous(dma, (5, 9), 'LPTIM2_CH1', 'COMP2_OUT')
    spi = _autonomous(dma, (4, 9), 'LPTIM2_CH1', 'COMP2_OUT')
    return {
        'USART1': usart, 'USART2': usart, 'USART3': usart,
        'I2C1': i2c, 'I2C2': i2c, 'I2C4': i2c, 'SPI1': spi, 'SPI2': spi,
        'I2C3': _autonomous(dma, (5, 8), 'COMP2_OUT'),
        'LPUART1': _autonomous(dma, (6, 8), 'COMP2_OUT'), 'SPI3': _autonomous(dma, (4, 8))}


_COMP = {'GPIO': 0, 'COMP1_OUT': 1, 'COMP2_OUT': 2}


def _lptim_values(dma):
    """RM0493 tables 311 to 315, RM0515 324 to 328, RM0521 283 to 287"""
    trigger = {
        'GPIO': 0, 'RTC_ALARMA': 1, 'RTC_ALARMB': 2, 'RTC_TAMP1': 3, 'COMP1_OUT': 6,
        'COMP2_OUT': 7}
    inputs = {
        'CFGR2.IN1SEL': {'GPIO': 0, 'COMP1_OUT': 1}, 'CFGR2.IN2SEL': {'GPIO': 0, 'COMP2_OUT': 1},
        'CFGR2.IC1SEL': _COMP}
    return {
        'LPTIM1': {
            'CFGR.TRIGSEL': {**trigger, 'RTC_TAMP2': 4}, **inputs,
            'CFGR2.IC2SEL': {'GPIO': 0, 'LSI': 1, 'LSE': 2}},
        'LPTIM2': {
            'CFGR.TRIGSEL': {**trigger, f'{dma}_CH0_TC': 4, f'{dma}_CH4_TC': 5}, **inputs,
            'CFGR2.IC2SEL': {'GPIO': 0, 'HSI_DIV256': 1}}}


def _timer_values(line):
    """RM0493 tables 255 to 264, 279 to 285 and 297 to 300, RM0515 268 to 277, 292 to 298 and
    310 to 313, RM0521 251 to 257 and 269 to 272

    TI2SEL to TI4SEL which aren't here have only the pin.
    """
    etr = {**_COMP, 'HSI': 4}
    tim16 = {'TISEL.TI1SEL': {
        'GPIO': 0, 'MCO': 2, 'HSE_DIV32': 3, 'RTC_WKUP': 4, 'LSE': 5, 'LSI': 6, 'HSI_DIV256': 9}}
    # number of ADC4_AWD1
    awd = {name: {f'ADC4_AWD{number}': first + number - 1 for number in (1, 2, 3)}
           for name, first in (('TIM1', 11), ('TIM3', 11), ('TIM2', 12))}
    tim2 = {'AF1.ETRSEL': {**etr, 'LSE': 11, **awd['TIM2']}} if line in _WBA2 else {
        'TISEL.TI1SEL': _COMP, 'TISEL.TI2SEL': _COMP, 'TISEL.TI4SEL': _COMP,
        'AF1.ETRSEL': {**etr, 'TIM3_ETR': 8, 'LSE': 11}}
    return {
        'TIM1': {'TISEL.TI1SEL': _COMP, 'AF1.ETRSEL': {**etr, **awd['TIM1']}},
        'TIM2': tim2,
        'TIM3': {
            'TISEL.TI1SEL': _COMP, 'TISEL.TI2SEL': _COMP,
            'AF1.ETRSEL': {**etr, 'TIM2_ETR': 8, **awd['TIM3']}},
        'TIM4': {
            'TISEL.TI1SEL': _COMP, 'TISEL.TI2SEL': _COMP,
            'AF1.ETRSEL': {**etr, 'TIM3_ETR': 8}},
        'TIM16': tim16, 'TIM17': tim16}


_EXTI_AND_TAMP = (
    *(f'EXTI{number}' for number in range(8)), 'TAMP_TRG1', 'TAMP_TRG2', 'TAMP_TRG3',
    'LPTIM1_CH1', 'LPTIM1_CH2', 'LPTIM2_CH1', 'LPTIM2_CH2')
_RTC = ('RTC_ALARMA', 'RTC_ALARMB', 'RTC_WKUP')
# RM0493 table 129, the last two are only in RM0515 table 132
_GPDMA_TRIGGERS = _numbered(0, (
    *_EXTI_AND_TAMP, 'COMP1_OUT', 'COMP2_OUT', *_RTC,
    *(f'GPDMA1_CH{number}_TC' for number in range(8)), 'TIM2_TRGO', 'ADC4_AWD1', 'TIM3_TRGO',
    'TIM4_TRGO'))
# RM0521 table 134
_LPDMA_TRIGGERS = _numbered(0, (
    *_EXTI_AND_TAMP, *_RTC, *(f'LPDMA1_CH{number}_TC' for number in range(8)), 'TIM2_TRGO',
    'ADC4_AWD1'))


def _missing(line):
    """Prefixes of sources which the MCU doesn't have"""
    comp = _comp(line)
    return (
        *(('COMP1_',) if 'comp1' not in comp else ()),
        *(('COMP2_',) if 'comp2' not in comp else ()),
        *(('LPTIM2_', 'TIM3_') if line == '50' else ()),
        *(('TIM4_',) if line not in _WBA6_BIG else ()))


def _existing(name, values, line):
    """Constants of a peripheral without the ones of missing sources, ordered by number"""
    missing = _missing(line)
    if name == 'GPDMA1' and line in _WBA5:
        missing = (*missing, 'TIM3_')
    return {
        field: {
            source: number
            for source, number in sorted(items.items(), key=lambda item: item[1])
            if not source.startswith(missing)}
        for field, items in values.items()}


def _values(line):
    """All constants of an MCU"""
    dma = _family(line, 'GPDMA1', 'GPDMA1', 'LPDMA1')
    return {
        **_communication_values(dma), **_lptim_values(dma), **_timer_values(line),
        dma: {'CxTR2.TRIGSEL': _GPDMA_TRIGGERS if dma == 'GPDMA1' else _LPDMA_TRIGGERS}}


VALUES = {
    (f'STM32WBA{line}', name): _existing(name, values, line)
    for line in _WBA for name, values in _values(line).items() if _is_there(name, line)}


def _core(calibration, *trace):
    """Revision of the core is only a guess: r0p0 by the macro in headers, r0p1 by its comment"""
    return 'STM32L476', {
        'block': 'cm33', 'features': ['fpu', 'mpu', 'sau', 'dsp', *trace, 'cti'],
        'SCB': {'reset_value': {'CPUID': 0x410FD210}, 'unverified': True},
        'SYSTICK': {'reset_value': {'CALIB': calibration}}}


# STCALIB: RM0493 12.4.16, RM0515 12.4.17, RM0521 12.4.18. ROM tables of the core: RM0493 43.6.1
# (without ETM), RM0515 45.6.1, RM0521 41.6.1.
CORES = {
    **{f'WBA{line}': _core(0x3E8) for line in _WBA5},
    **{f'WBA{line}': _core(0x2710, 'etm') for line in _WBA6},
    **{f'WBA{line}': _core(0x3E8, 'etm') for line in _WBA2}}

# HCLK5 of the radio has its own limits (32 MHz, 12 MHz in RANGE2) and PCLK7 is as PCLK1, the
# format doesn't have them. SRAM needs a wait state above 12 MHz in RANGE2 (RAMCFG.MxCR.WSC).
_CLOCKS = {
    'wba5': {
        'ref': 'RM0493 7.3.3 (table 41), 11.5.4, 12.4.6 (table 101)',
        'max': {
            clock: {'RANGE1': 100, 'RANGE2': 16} for clock in ('SYSCLK', 'HCLK', 'PCLK1', 'PCLK2')},
        'scales': {
            'RANGE1': {'settings': 'PWR.VOSR.VOS=RANGE1'},
            'RANGE2': {'settings': 'PWR.VOSR.VOS=RANGE2'}},
        'flash': [
            {'scale': 'RANGE1', 'ACR.LATENCY': [32, 64, 96, 100]},
            {'scale': 'RANGE2', 'ACR.LATENCY': [8, 16]}]},
    'wba2': {
        'ref': 'RM0521 7.3.3 (table 44), 12.4.6 (table 109)',
        'max': {
            clock: {'RANGE1': 64, 'RANGE1_5': 64, 'RANGE2': 16}
            for clock in ('SYSCLK', 'HCLK', 'PCLK1', 'PCLK2')},
        'scales': {
            'RANGE1': {'settings': 'PWR.VOSR.VOS=RANGE1'},
            'RANGE1_5': {'settings': 'PWR.VOSR.VOS=RANGE1_5'},
            'RANGE2': {'settings': 'PWR.VOSR.VOS=RANGE2'}},
        'flash': [
            {'scale': 'RANGE1', 'ACR.LATENCY': [32, 64]},
            {'scale': 'RANGE1_5', 'ACR.LATENCY': [32, 64]},
            {'scale': 'RANGE2', 'ACR.LATENCY': [8, 16]}]}}
_CLOCKS['wba6'] = _CLOCKS['wba5'] | {
    'ref': 'RM0515 7.3.3 (table 42), 11.5.4, 12.4.6 (table 103)'}
CLOCKS = {f'STM32WBA{line}': _CLOCKS[_family(line, 'wba5', 'wba6', 'wba2')] for line in _WBA}

HEADER_NAMES = {'wba': {
    # each memory has its own instance in the header
    **{f'RAMCFG_SRAM{number}': 'RAMCFG' for number in (1, 2, 6)},
    'USB_DRD_FS': 'USB', 'USB_OTG_HS': 'OTG_HS', 'COMP1': 'COMP', 'COMP2': 'COMP',
    'COMP12': 'COMP', 'COMP12_COMMON': 'COMP', 'DLYB1': 'DLYB_XSPI1', 'DLYBXS1': 'DLYB_XSPI1'}}

# the header doesn't have it, RM0521 table 140 does
IRQS = {('STM32WBA25', 'EXTI'): {'EXTI0': 11}}

IRQ_OWNERS = {
    # line 16 of EXTI, the radio has no peripheral, its state is in PWR as in WL
    ('wba', 'PVD'): ('EXTI',), ('wba', 'RADIO'): ('PWR',), ('wba', 'WKUP'): ('PWR',),
    ('wba', 'WKUP_S'): ('PWR',), ('wba', 'GTZC'): ('GTZC_TZIC',),
    ('wba', 'RCC_AUDIOSYNC'): ('RCC',),
    ('wba', 'EXTI19_RADIO_IO'): ('EXTI',), ('wba', 'EXTI20_RADIO_IO'): ('EXTI',)}

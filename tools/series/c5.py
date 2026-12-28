"""Rules of STM32C5 by RM0522

There are five silicons: C531, C532 and C542 (DEV_ID 0x44F), C551, C552 and C562 (0x44E), C591,
C593 and C5A3 (0x45A), C5J1 and C5K1 (0x45C), C5P1 and C5Q1 (0x45E). They have no TrustZone.

C5J1, C5K1, C5P1 and C5Q1 are in no public manual or datasheet, everything about them is only by
their headers, SVD, descriptors of the pack of ST and the LL driver, the rest is as in the others.
STM32_open_pin_data doesn't have any STM32C5, pins and DEV_ID are from the pack (tools/pack.py).
"""

_C53 = ('31', '32', '42')
_C55 = ('51', '52', '62')
_C59 = ('91', '93', 'A3')
_C5J = ('J1', 'K1')
_C5P = ('P1', 'Q1')
_NEW = (*_C5J, *_C5P)
_C5 = (*_C53, *_C55, *_C59, *_NEW)
_WITH_FDCAN = ('32', '42', '52', '62', '93', 'A3', *_NEW)
_WITH_FDCAN2 = ('32', '42', '93', 'A3')
_WITH_AES = ('42', '62', 'A3', 'K1', 'Q1')


def _of_silicon(line, c53, c55, c59, c5j, c5p):
    """What is right for the silicon of a line"""
    return next(
        item for lines, item in (
            (_C53, c53), (_C55, c55), (_C59, c59), (_C5J, c5j), (_C5P, c5p))
        if line in lines)


def _is_there(name, line):
    """If the MCU has a peripheral, by its header and RM0522 table 1

    The header of C591 has also ETH, but not its interrupts, and RM0522 table 1 doesn't have it.
    """
    groups = {
        (*_C55, *_C59, *_NEW): ('ADC2', 'I2C2', 'TIM5', 'TIM16', 'TIM17'),
        (*_C59, *_NEW): ('ADC3', 'ADC3_COMMON', 'TIM3'),
        (*_C53, *_C55, *_C59): ('LPTIM1', 'USB', 'COMP'),
        (*_C53, *_C55, *_C59, *_C5P): ('LPDMA2',),
        (*_C55, *_C59, *_C5P): ('SPI3', 'USART3'),
        (*_C53, *_NEW): ('OPAMP1',),
        _NEW: ('COMP1', 'COMP2', 'COMP3', 'COMP4', 'DAC2', 'OPAMP2', 'OPAMP3'),
        (*_C59, *_C5P): ('GPIOF', 'GPIOG', 'XSPI1', 'DLYB_XSPI1'),
        _C59: ('PKA', 'TIM4', 'UART7', 'USART6'),
        _C5P: ('PLAY1', 'TIM20'),
        _WITH_FDCAN: ('FDCAN1',), _WITH_FDCAN2: ('FDCAN2',), _WITH_AES: ('AES',),
        ('93', 'A3'): ('ETH',), ('A3',): ('SAES', 'CCB')}
    return next((line in lines for lines, names in groups.items() if name in names), True)


def _timers(line):
    """RM0522 31.6, 32.5, 33.4, 34.6, 35.8 and 35.9, break inputs by tables 289, 290
    and 350

    TIM2 to TIM5 have 32 bits (table 307). RM0522 table 306 has TIM5 also in C53x and C542, but
    neither headers nor the table of DMA requests do.
    """
    sources = _of_silicon(
        line, ('comp2',), ('tim16',), ('tim16',), ('comp2', 'comp34', 'tim16'),
        ('comp2', 'comp34', 'tim16', 'tim20', 'play'))
    general = (
        'ch1', 'ch2', 'ch34', 'updown', 'index', 'slave', 'etr', 'trgo', 'dma', 'dma_ch2')
    advanced = 'tim_v4_advanced', (*general, 'ch56', 'break', 'break2', 'sbif', *sources)
    one_channel = 'tim_v4_1ch_break', ('ch1', 'updown', 'dma', 'break', 'sbif', *sources)
    return {
        'TIM1': advanced, 'TIM8': advanced, 'TIM20': advanced,
        **{f'TIM{number}': ('tim_v4_32b', general) for number in (2, 3, 4, 5)},
        'TIM6': ('tim_v4_basic', ('trgo', 'dma')), 'TIM7': ('tim_v4_basic', ('trgo', 'dma')),
        'TIM12': ('tim_v4_2ch', ('ch1', 'ch2', 'slave', 'trgo')),
        'TIM15': (
            'tim_v4_2ch_break',
            ('ch1', 'ch2', 'updown', 'slave', 'trgo', 'dma', 'dma_ch2', 'break', 'sbif',
             *sources)),
        'TIM16': one_channel, 'TIM17': one_channel}


def _analog(line):
    """RM0522 21.6, 21.7, 22.7 (table 155), 23.8 and 24.6"""
    adc = 'adc_h7_c5', _of_silicon(line, (), (), (), ('or',), ('or', 'or_op67'))
    one_channel = 'dac_g4_c5_1ch', ()
    dac = _of_silicon(
        line, ('dac_g4_c5', ()), one_channel, one_channel, one_channel, ('dac_g4_c5', ('or',)))
    return {
        'ADC1': adc, 'ADC2': adc, 'ADC3': adc,
        'ADC12_COMMON': ('adc_common_h7_c5', () if line in _C53 else ('dual',)),
        'ADC3_COMMON': ('adc_common_h7_c5', ()),
        'DAC1': dac, 'DAC2': dac,
        'COMP': ('comp_h7_c5' if line in _C53 else 'comp_h7_c5_c55x', ()),
        **{f'COMP{number}': ('comp_c5px', ()) for number in (1, 2, 3, 4)},
        **{f'OPAMP{number}': ('opamp_c5', ()) for number in (1, 2, 3)}}


def _communication(line):
    """RM0522 41.9, 42.16, 43.8 (table 438), 44.7, 45.11 (table 459), 46.5, 47.6 and 48.11"""
    usart = 'usart_v3', ('uart', 'sync', 'smartcard')
    uart = 'usart_v3', ('uart',)
    return {
        'I2C1': ('i2c_v2_u5', ('wakeup', 'smbus')), 'I2C2': ('i2c_v2_u5', ('wakeup', 'smbus')),
        'I3C1': ('i3c_v2_h5e5', ()),
        **{f'USART{number}': usart for number in (1, 2, 3, 6)},
        **{f'UART{number}': uart for number in (4, 5, 7)},
        'LPUART1': ('lpuart_v3', ()),
        **{f'SPI{number}': ('spi_v4', ('drds', 'i2s')) for number in (1, 2, 3)},
        'FDCAN1': ('fdcan_v1', ('ckdiv',)), 'FDCAN2': ('fdcan_v1', ()),
        'USB': ('usb_v2_u5', ()), 'ETH': ('eth_h7_h5_h543', ())}


def _security(line):
    """RM0522 25.7, 26.7, 27.8, 28.8, 29.6 (table 231) and 30.7

    AES of C5K1 and C5Q1 has no KMOD in headers.
    """
    return {
        'RNG': ('rng_v3_h5', ()),
        'AES': ('aes_f4_wba' if line in _NEW else 'aes_f4_u5', ()),
        'SAES': ('saes_v1', ('gcm',)), 'CCB': ('ccb_v1', ()),
        'HASH': ('hash_f4_h5' if line in _C59 else 'hash_f4_h5_h503', ()),
        'PKA': ('pka_v1_h5_h543', ())}


def _system(line):
    """Memories, clocks, DMA and other parts of the system"""
    four_channels = 'lpdma_v1_c5_4ch', ()
    lpdma = 'lpdma_v1_c5', ()
    # line 36 of EXTI and bits of SBS.PMCR
    eth = ('eth',) if _is_there('ETH', line) else ()
    return {
        # RM0522 5.6, 6.10, 7.7, 8.10, 9.8, 10.7, 11.4 and 12.5
        'RAMCFG': ('ramcfg_v1_c5', _of_silicon(
            line, (), ('wpr2',), ('wpr2', 'wpr34'), (), ('wpr2',))),
        'FLASH': ('flash_c5', ()),
        'ICACHE': ('icache_v1', ('remap',) if line in (*_C59, *_C5P) else ()),
        'PWR': _of_silicon(
            line, ('pwr_c5_c53x', ('sram2_16',)), ('pwr_c5', ('sram2_16',)),
            ('pwr_c5', ('sram2_16', 'sram2_64')), ('pwr_c5_c53x', ()), ('pwr_c5', ())),
        'RCC': _of_silicon(
            line, ('rcc_c5', ()), ('rcc_c5', ()), ('rcc_c5', ()),
            ('rcc_c5_c5px', ('stopwuck',)), ('rcc_c5_c5px', ('lscosel2',))),
        'CRS': ('crs_f0_c5', ()),
        **{f'GPIO{port}': ('gpio_v2', ('brr', 'lckr', 'afr')) for port in 'ABCDEFGH'},
        'SBS': ('sbs_h5_c5', _of_silicon(
            line, ('adc_remap',), (), ('next_hdpl', *eth), (), ())),
        # RM0522 14.8 (tables 86 to 88), 16.6, 17.4, 18.4, 19.7 (table 125), 20.4 and 49
        'LPDMA1': four_channels if line in _C53 else lpdma,
        'LPDMA2': lpdma if line in _C59 else four_channels,
        'EXTI': _of_silicon(
            line, ('exti_h5_c5', ('comp2',)), ('exti_h5_c5', ()), ('exti_h5_c5', eth),
            ('exti_h5_c5_c5px', ('comp2',)), ('exti_h5_c5_c5px', ('comp2', 'play'))),
        'CRC': ('crc_v3_u0', ()), 'CORDIC': ('cordic_v1', ()),
        'XSPI1': ('octospi_v1_c5px', ()) if line in _C5P else ('octospi_v1_h5_h5e5', ('refresh',)),
        'DLYB_XSPI1': ('dlyb_v1', ()), 'DBGMCU': ('dbgmcu_u5_c5', ()),
        'PLAY1': ('play_v1', ()),
        # RM0522 36.7, 37.7, 38.6, 39.6 and 40.6
        'LPTIM1': ('lptim_v2_u5', ('encoder',)), 'IWDG': ('iwdg_v3_c5', ()),
        'WWDG': ('wwdg_v2', ()), 'RTC': ('rtc_v3_c5', ()), 'TAMP': ('tamp_v1_c5', ())}


BLOCKS = {
    (f'STM32C5{line}', name): item
    for line in _C5
    for part in (_timers, _analog, _communication, _security, _system)
    for name, item in part(line).items() if _is_there(name, line)}


def _resets(line):
    """What differs from blocks

    GPIO: RM0522 11.4, ports of C5J1 to C5Q1 by SVD, which has 0 at missing pins there. LPENR:
    RM0522 9.8, SVD of C5J1. ID of revision isn't in IDCODE, it is 0x6 in SVD (unverified).
    """
    port = {'MODER': 0xFFFFFFFF, 'OSPEEDR': 0, 'PUPDR': 0}
    lpenr = _of_silicon(
        line,
        {'AHB1LPENR': 0xC4025103, 'AHB2LPENR': 0x00070C9F, 'AHB4LPENR': 0,
         'APB1LLPENR': 0x01BA6871, 'APB2LPENR': 0x01017800},
        {'AHB1LPENR': 0xC4025103, 'AHB2LPENR': 0x00070C9F, 'AHB4LPENR': 0,
         'APB1LLPENR': 0x01FEC879, 'APB2LPENR': 0x01077800},
        {},
        {'AHB1LPENR': 0xC4025101, 'AHB2LPENR': 0x01071C8F, 'AHB4LPENR': 0,
         'APB1LLPENR': 0x01FA6E7B, 'APB2LPENR': 0x00077800},
        {})
    return {
        **{f'GPIO{name}': port for name in 'CDEFGH'},
        'GPIOA': {'MODER': 0xABFFFFFF, 'OSPEEDR': 0x0C000000, 'PUPDR': 0x64000000},
        'GPIOB': {'MODER': 0xFF3FFEBF, 'OSPEEDR': 0x000000C0, 'PUPDR': 0x00000100},
        **_of_silicon(line, {}, {}, {}, {
            'GPIOB': {'MODER': 0xFF0FFE8F, 'OSPEEDR': 0x000000C0, 'PUPDR': 0x00000100},
            'GPIOD': port | {'MODER': 0x00000030}, 'GPIOE': port | {'MODER': 0x00000030},
            'GPIOH': port | {'MODER': 0x0000003F}}, {
            'GPIOF': port | {'MODER': 0x0FFFFFFF}, 'GPIOG': port | {'MODER': 0x0FFFFFF0},
            'GPIOH': port | {'MODER': 0xC0000FFF}}),
        'RCC': lpenr,
        'DBGMCU': {
            'IDCODE': 0x6000 | _of_silicon(line, 0x44F, 0x44E, 0x45A, 0x45C, 0x45E)},
        # by the register map in RM0522 16.6, the text of 16.6.19 has 0x7B with the missing line 36
        'EXTI': {'IMR2': 0x0000006B} if line in _C59 else {},
        'ETH': {'MACVR': 0x00003354}}


RESET_VALUES = {
    (f'STM32C5{line}', name): values
    for line in _C5 for name, values in _resets(line).items()
    if values and _is_there(name, line)}


def _numbered(first, names):
    """Sources with consecutive numbers"""
    return {name: first + index for index, name in enumerate(names)}


def _pins(first, **pins):
    """Inputs of comparators and amplifiers"""
    return {
        name: {'value': first + int(name[-1]), 'description': pin} for name, pin in pins.items()}


def _missing(line):
    """Prefixes of sources which the MCU doesn't have"""
    names = (
        'TIM3', 'TIM4', 'TIM5', 'TIM20', 'LPTIM1', 'FDCAN1', 'FDCAN2', 'PLAY1', 'ADC2', 'ADC3',
        'ETH', 'DAC2', 'LPDMA2')
    result = [f'{name}_' for name in names if not _is_there(name, line)]
    if line in (*_C55, *_C59):
        result.append('COMP2_')
    if line not in _NEW:
        result += ['COMP3_', 'COMP4_']
    if line in _C53:
        result += [f'LPDMA1_CH{number}_' for number in range(4, 8)]
    if line not in _C59:
        result += [f'LPDMA2_CH{number}_' for number in range(4, 8)]
    if line not in _C5P:
        result.append('DAC2_CH2')
    return tuple(result)


def _converters(line):
    """RM0522 13.3 (table 85) and table 158, C5J1 to C5Q1 by descriptors of the pack"""
    # numbers of PLAY1 outputs for ADC1 with ADC2, and for ADC3
    def _adc(regular, injected):
        return {
            'CFGR1.EXTSEL': {
                **_numbered(0, (
                    'EXTI11', 'TIM1_CC1', 'TIM1_CC2', 'TIM1_CC3', 'TIM1_TRGO', 'TIM1_TRGO2',
                    'TIM2_CC2', 'TIM2_TRGO', 'TIM3_TRGO', 'TIM4_TRGO', 'TIM5_CC4', 'TIM5_TRGO',
                    'TIM6_TRGO', 'TIM8_TRGO', 'TIM8_TRGO2', 'TIM15_TRGO', 'LPTIM1_CH1',
                    'TIM3_CC4', 'TIM4_CC4', 'TIM20_TRGO', 'TIM20_TRGO2')),
                f'PLAY1_OUT{regular}': 21},
            'JSQR.JEXTSEL': {
                **_numbered(0, (
                    'EXTI15', 'TIM1_CC4', 'TIM1_TRGO', 'TIM1_TRGO2', 'TIM2_CC1', 'TIM2_TRGO',
                    'TIM3_TRGO', 'TIM4_TRGO', 'TIM3_CC3')),
                **_numbered(10, (
                    'TIM5_CC1', 'TIM5_CC2', 'TIM5_CC3', 'TIM5_TRGO', 'TIM7_TRGO', 'TIM8_CC4',
                    'TIM8_TRGO', 'TIM8_TRGO2', 'TIM12_TRGO', 'TIM15_TRGO')),
                'LPTIM1_CH1': 20, f'PLAY1_OUT{injected}': 20,
                **_numbered(21, ('TIM3_CC1', 'TIM20_CC4', 'TIM20_TRGO', 'TIM20_TRGO2'))}}

    dac = _numbered(0, (
        'SOFTWARE', 'TIM1_TRGO', 'TIM2_TRGO', 'TIM3_TRGO', 'TIM4_TRGO', 'TIM5_TRGO',
        'TIM6_TRGO', 'TIM7_TRGO', 'TIM8_TRGO', 'TIM12_TRGO', 'TIM15_TRGO', 'LPTIM1_CH1',
        'EXTI9', 'TIM20_TRGO'))
    return {
        'ADC1': _adc(11, 13), 'ADC2': _adc(11, 13), 'ADC3': _adc(12, 14),
        'DAC1': {'CR.TSEL': {**dac, 'PLAY1_OUT0': 15}},
        'DAC2': {'CR.TSEL': {**dac, 'PLAY1_OUT1': 15}}}


def _comparators(line):
    """C5J1 to C5Q1, by descriptors of the pack and the LL driver (unverified)"""
    vref = _numbered(0, ('QUARTER_VREF', 'HALF_VREF', 'THREE_QUARTERS_VREF', 'VREF', 'DAC2_CH1'))
    # pins which only C5P1 and C5Q1 have
    big = line in _C5P
    other = {'value': 7, 'description': 'Input of the other comparator, for window mode'}
    second = {'DAC2_CH2': 9}
    low = {
        'NONE': 0, 'TIM1_OC5': 1, 'TIM2_OC3': 2, 'TIM5_OC3': 3, 'TIM5_OC4': 4, 'TIM8_OC5': 5,
        'PLAY1_OUT6': 6}
    high = {
        'NONE': 0, 'TIM1_OC6': 1, 'TIM2_OC4': 2, 'TIM3_OC3': 3, 'TIM3_OC4': 4, 'TIM8_OC6': 5,
        'PLAY1_OUT7': 6}
    dac = {'DAC2_CH2': 4} if big else {'DAC2_CH1': 4}
    return {
        'COMP1': {
            'CSR.INMSEL': {**vref, **_pins(4, INM1='PC4', INM3='PA5'), 'TS': 8, **second},
            'CSR.INPSEL': {
                **_pins(-1, INP1='PA0', INP2='PB0'), 'OPAMP1_OUT': 2, 'DAC2_CH1': 4,
                'WINDOW': other},
            'CSR.BLANKING': low},
        'COMP2': {
            'CSR.INMSEL': {
                **vref, **_pins(4, INM2='PC5', INM3='PA2'), 'DAC1_CH1': 8, **second},
            'CSR.INPSEL': {
                **_pins(-1, INP1='PA3', INP2='PB15', INP3='PC0'), 'OPAMP2_OUT': 3,
                'DAC2_CH1': 4, 'WINDOW': other},
            'CSR.BLANKING': low},
        'COMP3': {
            'CSR.INMSEL': {
                **vref, **_pins(4, INM1='PB12', INM2='PB14', **({'INM3': 'PD8'} if big else {})),
                'DAC1_CH1': 8, **second},
            'CSR.INPSEL': {
                **_pins(-1, INP1='PC5', **({'INP3': 'PD9'} if big else {})), 'OPAMP3_OUT': 3,
                **dac, 'WINDOW': other},
            'CSR.BLANKING': high},
        'COMP4': {
            'CSR.INMSEL': {
                **vref, **(_pins(4, INM2='PD15', INM3='PD10') if big else {}), 'DAC1_CH1': 8,
                **second},
            'CSR.INPSEL': {
                **_pins(-1, INP1='PB13', **({'INP2': 'PD14'} if big else {}), INP3='PB15'),
                **(dac if big else {}), 'WINDOW': other},
            'CSR.BLANKING': high}}


def _amplifiers(line):
    """RM0522 24.6 and table 179, C5J1 to C5Q1 by descriptors of the pack"""
    timers = {
        'NONE': 0, 'TIM1_OC6': 1, 'TIM2_OC4': 2, 'TIM12_OC1': 3, 'TIM15_OC2': 4, 'TIM8_OC6': 5,
        'TIM20_OC6': 6, 'TIM3_OC2': 7}
    if line in _C53:
        timers = dict(list(timers.items())[:5])
        inputs = {**_pins(0, INP0='PA1', INP1='PB0', INP2='PB15'), 'DAC1_CH2': 3}
        gain = {{'TIM12_OC1': 'TIM12_OC2'}.get(name, name): item for name, item in timers.items()}
        return {'OPAMP1': {
            'CSR.VP_SEL': inputs, 'TCMR.VPS_SEL': inputs, 'TCMR.TIMCM_SEL': timers,
            'TCMR.TIMPGA_SEL': gain}}
    result = {}
    for name, pins in (
            ('OPAMP1', ('PA1', 'PB0')), ('OPAMP2', ('PC0', 'PA0')), ('OPAMP3', ('PC5', 'PA5'))):
        inputs = {**_pins(0, INP0=pins[0], INP1=pins[1]), 'DAC2_CH1': 2, 'DAC2_CH2': 3}
        result[name] = {
            'CSR.VP_SEL': inputs, 'TCMR.VPS_SEL': inputs, 'TCMR.TIMCM_SEL': timers,
            'TCMR.TIMPGA_SEL': timers}
    return result


def _timer_triggers(line):
    """External triggers of timers, RM0522 tables 288 and 315

    ETH_PPS is only in descriptors of the pack and in the LL driver.
    """
    if line in _NEW:
        comp = {'GPIO': 0, 'COMP1_OUT': 1, **_numbered(16, ('COMP2_OUT', 'COMP3_OUT', 'COMP4_OUT'))}
    else:
        comp = {'GPIO': 0, 'COMP1_OUT': 1, 'COMP2_OUT': 2}

    def _watchdogs(adc, first=3):
        return _numbered(first, [f'ADC{adc}_AWD{number}' for number in (1, 2, 3)])

    def _others(number):
        return {f'TIM{item}_ETR': 6 + item for item in (2, 3, 4, 5) if item != number}

    # the only one in C53x
    second = 1 if line in _C53 else 2
    result = {
        'TIM1': {**_watchdogs(1), 'PLAY1_OUT6': 23, 'PLAY1_OUT8': 24},
        'TIM2': {
            **_watchdogs(1), 'LSE': 6, 'MCO1': 7, **_others(2), 'ETH_PPS': 14, 'PLAY1_OUT4': 23,
            'PLAY1_OUT2': 24},
        'TIM3': {**_others(3), 'ETH_PPS': 14, 'PLAY1_OUT4': 22, 'PLAY1_OUT13': 23},
        'TIM4': {**_watchdogs(3), **_others(4)},
        'TIM5': _others(5),
        'TIM8': {
            **_watchdogs(second), **_watchdogs(3, 6), 'PLAY1_OUT6': 23, 'PLAY1_OUT10': 24},
        'TIM20': {**_watchdogs(3), 'PLAY1_OUT6': 23, 'PLAY1_OUT14': 24}}
    if line in _NEW:
        result['TIM3'] |= _watchdogs(2)
        result['TIM5'] |= _watchdogs(3)
    return {name: {'AF1.ETRSEL': {**comp, **items}} for name, items in result.items()}


def _timer_inputs(line):
    """Inputs of timers, RM0522 tables 283 to 286, 310 to 313, 336, 337, 347 and 348

    TI2SEL to TI4SEL which aren't here have only the pin.
    """
    comp = {'GPIO': 0, 'COMP1_OUT': 1, 'COMP2_OUT': 2}
    if line in _NEW:
        comp = {'GPIO': 0, 'COMP1_OUT': 1, 'COMP2_OUT': 8, 'COMP3_OUT': 9, 'COMP4_OUT': 10}
    first = {
        'TIM1': {}, 'TIM8': {}, 'TIM20': {}, 'TIM4': {}, 'TIM5': {},
        'TIM2': {
            'ETH_PPS': 2, 'LSI': 3, 'LSE': 4, 'RTC_WKUP': 5, 'TIM5_CH1': 6, 'FDCAN1_RXEOF': 7},
        'TIM3': {'ETH_PPS': 2, 'FDCAN2_RXEOF': 7},
        'TIM12': {'MCO1': 3, 'MCO2': 4, 'HSE_1MHZ': 5, 'I3C1_IBIACK': 7},
        'TIM15': {'LSE': 5, 'FDCAN2_RXEOF': 7},
        'TIM16': {'LSI': 3, 'LSE': 4, 'RTC_WKUP': 5, 'MCO1': 6, 'MCO2': 7},
        'TIM17': {'HSE_1MHZ': 4, 'MCO1': 5, 'MCO2': 6, 'I3C1_IBIACK': 7}}
    result = {name: {'TISEL.TI1SEL': {**comp, **items}} for name, items in first.items()}
    result['TIM2'] |= {
        'TISEL.TI2SEL': {'HSE_1MHZ': 3, 'MCO1': 4, 'MCO2': 5, 'FDCAN1_TXEOF': 7},
        'TISEL.TI3SEL': {'FDCAN2_RXEOF': 7},
        'TISEL.TI4SEL': {'COMP1_OUT': 1, 'FDCAN2_TXEOF': 7}}
    if line in _C53:
        result['TIM2']['TISEL.TI4SEL']['COMP2_OUT'] = 2
    result['TIM3']['TISEL.TI2SEL'] = {'FDCAN2_TXEOF': 7}
    result['TIM15']['TISEL.TI2SEL'] = {'FDCAN2_TXEOF': 7}
    # outputs of PLAY1 at inputs 1 to 4
    play = {
        'TIM1': (0, 2, 1, 8), 'TIM2': (15, 15, 3, 0), 'TIM3': (8, 9, 10, 11),
        'TIM8': (14, 10, 12, 5), 'TIM12': (7, 14), 'TIM15': (4, 5), 'TIM16': (5,),
        'TIM17': (9,), 'TIM20': (3, 7, 8, 9)}
    for name, outputs in play.items():
        for number, output in enumerate(outputs, 1):
            result[name].setdefault(f'TISEL.TI{number}SEL', {})[f'PLAY1_OUT{output}'] = (
                14, 9, 3, 3)[number - 1]
    return {
        name: {field: {'GPIO': 0, **sources} for field, sources in items.items()}
        for name, items in result.items()}


def _timer_clears(line):
    """Sources of OCREF_CLR, RM0522 tables 291, 316 and 351

    12 and 13 are only in descriptors of C5P1 and C5Q1.
    """
    comp = _numbered(0, ('COMP1_OUT', 'COMP2_OUT', 'COMP3_OUT', 'COMP4_OUT'))
    play = {
        'TIM1': (0, 6), 'TIM2': (15, 7), 'TIM3': (3, 2), 'TIM4': (), 'TIM5': (), 'TIM8': (5, 14),
        'TIM15': (7, 8), 'TIM16': (9, 10), 'TIM17': (11, 13), 'TIM20': (12, 1)}
    return {
        name: {'AF2.OCRSEL': {
            **comp, **_numbered(12, [f'PLAY1_OUT{output}' for output in outputs])}}
        for name, outputs in play.items()}


# RM0522 36.4.3 (tables 369 to 373)
_LPTIM = {'LPTIM1': {
    'CFGR.TRIGSEL': {
        'GPIO': 0, 'RTC_ALARMA': 1, 'RTC_ALARMB': 2, 'RTC_TAMP1': 3, 'RTC_TAMP2': 4,
        'LPDMA1_CH1_TC': 5, 'COMP1_OUT': 6, 'EVENTOUT': 7},
    'CFGR2.IN1SEL': {'GPIO': 0, 'COMP1_OUT': 1}, 'CFGR2.IN2SEL': {'GPIO': 0, 'COMP2_OUT': 1},
    'CFGR2.IC1SEL': {'GPIO': 0, 'COMP1_OUT': 1, 'EVENTOUT': 2, 'MCO1': 3},
    'CFGR2.IC2SEL': {'GPIO': 0, 'LSI': 1, 'LSE': 2, 'HSE_1MHZ': 3}}}

# RM0522 table 94, the last ones only in the LL driver. PLAY1_OUT3 is for LPDMA1 and PLAY1_OUT15
# for LPDMA2 by descriptors of the pack.
_LPDMA_TRIGGERS = _numbered(0, (
    *(f'EXTI{number}' for number in range(8)), 'TAMP_TRG1', 'TAMP_TRG2', 'TAMP_TRG3',
    'LPTIM1_CH1', 'LPTIM1_CH2', 'RTC_ALARMA', 'RTC_ALARMB', 'RTC_WKUP', 'TIM2_TRGO',
    'TIM15_TRGO', 'COMP1_OUT', 'EVENTOUT', *(f'LPDMA1_CH{number}_TC' for number in range(8)),
    *(f'LPDMA2_CH{number}_TC' for number in range(8))))


def _lpdma_triggers(line, output):
    result = dict(_LPDMA_TRIGGERS)
    if line in _NEW:
        result |= _numbered(36, ('COMP2_OUT', 'COMP3_OUT', 'COMP4_OUT', f'PLAY1_OUT{output}'))
    return {'CxTR2.TRIGSEL': result}


def _values(line):
    """All constants of an MCU, before the missing sources are left out"""
    result = {
        **_converters(line), **_comparators(line), **_amplifiers(line), **_LPTIM,
        'LPDMA1': _lpdma_triggers(line, 3), 'LPDMA2': _lpdma_triggers(line, 15)}
    for part in (_timer_triggers, _timer_inputs, _timer_clears):
        for name, items in part(line).items():
            result[name] = {**result.get(name, {}), **items}
    return result


def _number(item):
    return item['value'] if isinstance(item, dict) else item


def _existing(values, line):
    """Constants without the ones of missing sources, ordered by number

    Sources which only some MCUs of one silicon have are the last ones, so MCUs with them can
    include the ones without them. Field where only the pin is left has no constants.
    """
    missing = _missing(line)
    result = {}
    for field, items in values.items():
        items = {
            source: item for source, item in sorted(items.items(), key=lambda item: (
                item[0].startswith(('ETH_', 'FDCAN')), _number(item[1])))
            if not source.startswith(missing)}
        if items.keys() - {'GPIO'}:
            result[field] = items
    return result


VALUES = {
    (f'STM32C5{line}', name): _existing(values, line)
    for line in _C5 for name, values in _values(line).items()
    if _is_there(name, line) and _existing(values, line)}

# STCALIB: RM0522 15.2. ROM tables of the core and ETM: RM0522 49. Revision r0p4 is in headers and
# in the pack, CPUID isn't in the manual.
CORES = {
    'c5': ('STM32L476', {
        'block': 'cm33', 'features': ['fpu', 'mpu', 'dsp', 'etm', 'cti'],
        'SCB': {'reset_value': {'CPUID': 0x410FD214}, 'unverified': True},
        'SYSTICK': {'reset_value': {'CALIB': 0x000003E8}}})}


def _clocks(line):
    """There is only one voltage of the core"""
    limit = 200 if line in _NEW else 144
    result = {
        'ref': 'RM0522 6.3.4 (table 20), 9.4',
        'max': {clock: limit for clock in ('SYSCLK', 'HCLK', 'PCLK1', 'PCLK2', 'PCLK3')},
        'flash': [{
            'ACR.LATENCY': [34, 68, 102, 136, 144], 'ACR.WRHIGHFREQ': [68, 136, 144]}]}
    if line in _NEW:
        # descriptors of the pack: latency_max_frequency and programming_delay_max_frequency
        result |= {
            'ref': 'stm32c5xx-dfp, descriptors of peripherals and of clocks', 'unverified': True,
            'flash': [{
                'ACR.LATENCY': [34, 68, 102, 136, 144, 170, 200],
                'ACR.WRHIGHFREQ': [68, 136, 144, 200]}]}
    return result


CLOCKS = {f'STM32C5{line}': _clocks(line) for line in _C5}

HEADER_NAMES = {'c5': {
    # each memory has its own instance in the header
    'RAMCFG_SRAM1': 'RAMCFG', 'RAMCFG_SRAM2': 'RAMCFG', 'USB_DRD_FS': 'USB', 'ETH1': 'ETH',
    **{name: name for name in (
        'COMP1', 'COMP2', 'COMP3', 'COMP4', 'OPAMP1', 'OPAMP2', 'OPAMP3')},
    # and so does each channel
    **{f'LPDMA{number}_CH{channel}': f'LPDMA{number}'
       for number in (1, 2) for channel in range(8)}}}

# COMP1 and COMP2 of the older ones share registers for flags, so they are one peripheral. The
# newer ones have separate ones, so HEADER_NAMES of the series can't say it.
BASES = {(f'STM32C5{line}', 'COMP'): 0x40004000 for line in (*_C53, *_C55, *_C59)}
MISSING = {
    **{f'STM32C5{line}': {'COMP1', 'COMP2', 'COMP12_COMMON', 'EXITHDPLIB_PFUNC'}
       for line in (*_C53, *_C55, *_C59)},
    **{f'STM32C5{line}': {'COMP12_COMMON', 'COMP34_COMMON', 'EXITHDPLIB_PFUNC'} for line in _NEW}}
# Ethernet is in the header and in SVD, but not its interrupts, and RM0522 table 1 doesn't have it
MISSING['STM32C591'] |= {'ETH1'}

# the same interrupts as in other series
IRQ_NAMES = {
    'PWR_PVD': 'PVD', 'ETH1': 'ETH', 'ETH1_WKUP': 'ETH_WKUP',
    **{f'{name}_ERR': f'{name}_ER' for name in ('I2C1', 'I2C2', 'I3C1')},
    **{f'TIM{number}_UPD': f'TIM{number}_UP' for number in (1, 8, 20)},
    **{f'TIM{number}_TRGI_COM_DIR_IDX': f'TIM{number}_TRG_COM_DIR_IDX' for number in (1, 8, 20)}}

# RM0522 15.3 and 16.3, PVD is line 16 of EXTI
IRQ_OWNERS = {
    ('c5', 'PVD'): ('EXTI',), ('c5', 'COMP1'): ('COMP', 'COMP1'), ('c5', 'COMP2'): ('COMP',),
    ('c5', 'COMP12'): ('COMP1', 'COMP2'), ('c5', 'COMP34'): ('COMP3', 'COMP4')}

NOTES = {
    f'STM32C5{line}':
        'This MCU is in no public manual or datasheet. Peripherals, addresses, interrupts and'
        ' memories are by the header and SVD, DMA requests by the LL driver, triggers, wait states'
        ' and pins by descriptors in the pack of ST. What these do not say is only a guess, as in'
        ' the other STM32C5 by RM0522: meanings of fields and values after reset.'
    for line in _NEW}
NOTES['STM32C591'] = (
    'The header and SVD have Ethernet, but not its interrupts, and RM0522 (table 1) says that this'
    ' MCU does not have it, so it is not here.')

"""Rules of STM32G5 by RM0514

There are two silicons: G534 and G544 (DEV_ID 0x44B), G553, G554, G563 and G564 (0x44A). All have
TrustZone. The bus is the one of H5, timers are as in C5, ADC, DAC and comparators are shared with
H7P4 and H7P5. G534 and G544 don't have PLL2, SRAM3 and channels 6 and 7 of DMA, too.

STM32_open_pin_data doesn't have any STM32G5, pins and DEV_ID are from the pack (tools/pack.py).
G533 of DS15281 (G534 without HRTIM1) has no header, so it isn't here.
"""

_SMALL = ('34', '44')
_BIG = ('53', '54', '63', '64')
_G5 = (*_SMALL, *_BIG)
_WITH_HRTIM = (*_SMALL, '54', '64')

_DACS = (1, 2, 5, 6, 7, 8, 9, 10)
_COMPARATORS = range(1, 9)
_GENERAL = (
    'ch1', 'ch2', 'ch34', 'updown', 'index', 'slave', 'etr', 'trgo', 'dma', 'dma_ch2')
_USART = ('uart', 'sync', 'smartcard')


def _is_there(name, line):
    """If the MCU has a peripheral, by its header and RM0514 tables 3 and 4"""
    groups = {
        _BIG: (
            'ADC3', 'ADC3_COMMON', 'CRS', 'DCACHE1', 'DLYB_XSPI1', 'FDCAN2', 'FDCAN3', 'FMAC2',
            'GTZC1_MPCBB3', 'I2C3', 'I2C4', 'OPAMP1', 'OPAMP2', 'OPAMP3', 'PLAY1', 'POSENC1',
            'POSENC2', 'SPI3', 'TIM3', 'TIM4', 'TIM5', 'TIM20', 'UCPD1', 'USART3', 'USB',
            'XSPI1'),
        _WITH_HRTIM: ('HRTIM1',),
        ('44', '63', '64'): ('AES',),
        ('63', '64'): ('SAES', 'CCB', 'OTFDEC1')}
    return next((line in lines for lines, names in groups.items() if name in names), True)


def _system(line):
    """Memories, clocks, DMA and other parts of the system"""
    big = line in _BIG
    # the smaller silicon has own blocks where less channels or lines are
    suffix = '' if big else '_g54x'
    port = 'gpio_v2_l5', ('brr', 'lckr', 'afr')
    return {
        # RM0514 5.6 to 5.8, 6.6, 7.11, 8.7, 9.7, 10.11, 11.8 and 12.7
        'GTZC1_TZSC': ('tzsc_g5', ('xspi',) if big else ()), 'GTZC1_TZIC': ('tzic_g5', ()),
        'GTZC1_MPCBB1': ('mpcbb_v1_2sb', ('priv',)),
        'GTZC1_MPCBB2': ('mpcbb_v1_4sb' if big else 'mpcbb_v1_3sb', ('priv',)),
        'GTZC1_MPCBB3': ('mpcbb_v1_1sb', ('priv',)),
        'RAMCFG': (f'ramcfg_v1_g5{suffix}', ()), 'FLASH': ('flash_g5', ('sram3',) if big else ()),
        'ICACHE': ('icache_v1_g5', ('remap', 'master2') if big else ('remap',)),
        'DCACHE1': ('dcache_v1_g5', ()),
        'PWR': (f'pwr_g5{suffix}', ()), 'RCC': ('rcc_g5', ('pll2',) if big else ()),
        'CRS': ('crs_f0', ()),
        # RM0514 13.4, 14.5, 16.8, 17.8, 19.6, 20.4, 21.4, 22.4, 23.6, 24.7, 25.5 and 60.12
        **{f'GPIO{letter}': port for letter in 'ABCDEFGH'},
        'SBS': ('sbs_h5_g5', ('i2c34',) if big else ()),
        'GPDMA1': (f'gpdma_v1_g5{suffix}', ()), 'GPDMA2': (f'gpdma_v1_g5{suffix}', ()),
        'EXTI': (f'exti_h5_g5{suffix}', ()), 'CRC': ('crc_v3_u0', ()),
        'CORDIC': ('cordic_v1', ()), 'FMAC1': ('fmac_v1', ()), 'FMAC2': ('fmac_v1', ()),
        'PLAY1': ('play_v1', ()), 'XSPI1': ('octospi_v1_h5_h5e5', ('refresh',)),
        'DLYB_XSPI1': ('dlyb_v1', ()), 'DBGMCU': ('dbgmcu_h5_g5', ('dma8',) if big else ()),
        # RM0514 32.7, 33.7, 34.8, 35.8, 36.6, 37.7, 38.7 and 39.6
        'CCB': ('ccb_v1', ()), 'RNG': ('rng_v3_h5', ()), 'AES': ('aes_f4_g5', ()),
        'SAES': ('saes_v1_g5', ()), 'HASH': ('hash_f4_u3', ()),
        'PKA': ('pka_v1_h5_h543' if big else 'pka_v1_wba', ()), 'OTFDEC1': ('otfdec_v1_l5', ())}


def _analog_and_timers(line):
    """RM0514 26.6 to 31.6 and 40.5 to 50.6"""
    big = line in _BIG
    hrtim = ('hrtim',) if line in _WITH_HRTIM else ()
    sources = ('break', 'sbif', 'comp2', 'comp34', *(('tim20', 'play') if big else ()))
    return {
        **{f'ADC{number}': ('adc_h7_h7p', ()) for number in (1, 2, 3)},
        'ADC12_COMMON': ('adc_common_h7_h7p', ('dual',)),
        'ADC3_COMMON': ('adc_common_h7_h7p', ()), 'DTS': ('dts_v1_g5', ('quick',)),
        **{f'DAC{number}': ('dac_g4_g5', ()) for number in _DACS},
        'VREFBUF': ('vrefbuf_u5_h7p', ()),
        **{f'COMP{number}': ('comp_g5', ()) for number in _COMPARATORS},
        **{f'OPAMP{number}': ('opamp_c5_g5', ()) for number in (1, 2, 3)},
        'HRTIM1': ('hrtim_v2', ('dll', 'play') if big else ('dll',)),
        **{f'TIM{number}': ('tim_v4_advanced_h7p', (
            *_GENERAL, 'ch56', *sources, 'break2', *hrtim)) for number in (1, 8, 20)},
        **{f'TIM{number}': ('tim_v4_32b', _GENERAL) for number in (2, 3, 4, 5)},
        **{f'TIM{number}': ('tim_v4_basic', ('trgo', 'dma')) for number in (6, 7, 26, 27)},
        **{f'TIM{number}': ('tim_v4_2ch', ('ch1', 'ch2', 'slave', 'trgo'))
           for number in (9, 12)},
        **{f'TIM{number}': ('tim_v4_1ch', ('ch1',)) for number in (10, 11, 13, 14)},
        'TIM15': ('tim_v4_2ch_break_h7p', (
            'ch1', 'ch2', 'updown', 'slave', 'trgo', 'dma', 'dma_ch2', *sources)),
        **{f'TIM{number}': ('tim_v4_1ch_break_h7p', ('ch1', 'updown', 'dma', *sources))
           for number in (16, 17)},
        'LPTIM1': ('lptim_v2_u5', ('encoder',)), 'IWDG': ('iwdg_v3_c5', ()),
        'WWDG': ('wwdg_v2', ()), 'RTC': ('rtc_v3_g5', ()),
        'TAMP': ('tamp_v1_g5' if big else 'tamp_v1_g5_g54x', ())}


# RM0514 51.9, 52.16, 53.8 (table 614), 54.7, 55.11 (table 634), 56.4, 57.6, 58.6 and 59.8
_COMMUNICATION = {
    **{f'I2C{number}': ('i2c_v2_u5', ('wakeup', 'smbus')) for number in (1, 2, 3, 4)},
    'I3C1': ('i3c_v2_h5e5', ()),
    **{f'USART{number}': ('usart_v3', _USART) for number in (1, 2, 3)},
    **{f'UART{number}': ('usart_v3', ('uart',)) for number in (4, 5, 6)},
    'LPUART1': ('lpuart_v3', ()), 'SPI1': ('spi_v4', ('i2s', 'drds')),
    'SPI2': ('spi_v4', ('i2s', 'drds')), 'SPI3': ('spi_v4', ('drds',)),
    'FDCAN1': ('fdcan_v1', ('ckdiv',)), 'FDCAN2': ('fdcan_v1', ()), 'FDCAN3': ('fdcan_v1', ()),
    'POSENC1': ('posenc_v1', ()), 'POSENC2': ('posenc_v1', ()), 'USB': ('usb_v2_c0', ('host',)),
    'UCPD1': ('ucpd_v1_h5e5', ())}

BLOCKS = {
    (f'STM32G5{line}', name): rule
    for line in _G5
    for name, rule in {**_system(line), **_analog_and_timers(line), **_COMMUNICATION}.items()
    if _is_there(name, line)}


def _reset_values(line):
    """RM0514 13.4, pins which the silicon doesn't have are 0 there"""
    if line in _BIG:
        mode = {
            'A': 0xABFFFFFF, 'B': 0xFFFCFEBF, 'C': 0xFFFFFFFF, 'D': 0xFFFFFFFF, 'E': 0xFFFFFFF0,
            'F': 0xFFFFC3F3, 'G': 0x3FFC0FF0, 'H': 0x00000C0F}
        secure = {
            'B': 0xFEFF, 'E': 0xFFFC, 'F': 0xFF9D, 'G': 0x7E3C, 'H': 0x0023}
    else:
        mode = {
            'A': 0xABFFFFFF, 'B': 0xFFFCFEBF, 'C': 0xFFC3FFFF, 'D': 0x03FF0000, 'E': 0xFC000030,
            'F': 0x003C0330, 'G': 0x000000F0, 'H': 0x0000000F}
        secure = {
            'B': 0xFEFF, 'C': 0xF9FF, 'D': 0x1F00, 'E': 0xE004, 'F': 0x0614, 'G': 0x000C,
            'H': 0x0003}
    result = {f'GPIO{port}': {'MODER': value} for port, value in mode.items()}
    for port, value in secure.items():
        result[f'GPIO{port}']['SECCFGR'] = value
    result['GPIOA'].update(OSPEEDR=0x0C000000, PUPDR=0x64000000)
    result['GPIOB'].update(OSPEEDR=0x000000C0, PUPDR=0x00000100)
    # RM0514 11.8 has only the ones of G564, bits of missing peripherals and memories are reserved
    if line in _SMALL:
        result['RCC'] = {
            'AHB1ENR': 0x84000100, 'AHB1LPENR': 0xA502D103, 'AHB2LPENR': 0x000103F3,
            'AHB4LPENR': 0x0001FE0F if line == '44' else 0x0001FE0E, 'APB1LLPENR': 0x02FA5FF1,
            'APB1HLPENR': 0x00000208, 'APB2LPENR': 0x00077801, 'APB3LPENR': 0xFFC0085A}
        # RM0514 60.12.1
        result['DBGMCU'] = {'IDCODE': 0x0000644B}
    else:
        # all have both registers, so they can include each other
        result['RCC'] = {
            'AHB4LPENR': 0x0011FE0E if line in ('53', '54') else 0x0011FEBF,
            'APB2LPENR': 0x61077809 if line in _WITH_HRTIM else 0x61077808}
    return result


RESET_VALUES = {
    (f'STM32G5{line}', name): values
    for line in _G5 for name, values in _reset_values(line).items()}


def _numbered(names, first=0):
    """Constants {name: number}, _ is a number without a name"""
    return {
        name: number for number, name in enumerate(names.split(), first) if name != '_'}


def _by_option(name, number, other):
    """Trigger which a bit of the option register can replace by another one"""
    return {name: {'value': number, 'description': f'{other} by a bit of OR'}}


def _play(*numbers, first):
    """Outputs of PLAY1 at following numbers"""
    return {f'PLAY1_OUT{output}': number for number, output in enumerate(numbers, first)}


_COMP = {f'COMP{number}_OUT': number for number in _COMPARATORS}
_CLEAR = {f'COMP{number}_OUT': number - 1 for number in _COMPARATORS}
_HRTIM = {f'HRTIM1_ADCTRG{number}': number + 21 for number in range(1, 11)}

# RM0514 table 226, ADC1 and ADC2 have the same triggers
_ADC12 = {
    'CFGR1.EXTSEL': {
        **_numbered('EXTI11 TIM1_CC1 TIM1_CC2 TIM1_CC3 TIM1_TRGO TIM1_TRGO2 TIM2_CC2 TIM2_TRGO'),
        **_by_option('TIM3_CC4', 8, 'TIM4_CC4'), **_by_option('TIM3_TRGO', 9, 'TIM4_TRGO'),
        **_numbered(
            'TIM6_TRGO TIM8_TRGO TIM8_TRGO2 TIM9_TRGO TIM15_TRGO TIM20_CC1 TIM20_CC2 TIM20_TRGO'
            ' TIM20_TRGO2 TIM26_TRGO LPTIM1_CH1 PLAY1_OUT11', 10), **_HRTIM},
    'JSQR.JEXTSEL': {
        **_numbered(
            'EXTI15 TIM1_CC4 TIM1_TRGO TIM1_TRGO2 TIM2_CC1 TIM2_TRGO TIM3_CC1 TIM3_CC3 TIM3_CC4'),
        **_by_option('TIM3_TRGO', 9, 'TIM4_TRGO'),
        **_numbered(
            'TIM7_TRGO TIM8_CC4 TIM8_TRGO TIM8_TRGO2 TIM12_TRGO TIM15_TRGO TIM16_CC1 TIM20_TRGO'
            ' TIM20_TRGO2 TIM27_TRGO LPTIM1_CH2 PLAY1_OUT13', 10), **_HRTIM}}
_ADC3 = {
    'CFGR1.EXTSEL': {
        **_numbered('EXTI2 TIM1_CC3 TIM1_TRGO TIM1_TRGO2 TIM2_CC1 TIM2_CC3 TIM2_TRGO TIM3_CC1'),
        **_by_option('TIM3_CC2', 8, 'TIM4_CC1'), **_by_option('TIM3_TRGO', 9, 'TIM4_TRGO'),
        **_numbered(
            'TIM6_TRGO TIM8_CC1 TIM8_TRGO TIM8_TRGO2 TIM9_TRGO TIM15_TRGO TIM20_CC1 TIM20_TRGO'
            ' TIM20_TRGO2 TIM26_TRGO LPTIM1_CH1 PLAY1_OUT12', 10), **_HRTIM},
    'JSQR.JEXTSEL': {
        **_numbered(
            'EXTI3 TIM1_CC3 TIM1_CC4 TIM1_TRGO TIM1_TRGO2 TIM2_TRGO TIM3_TRGO TIM7_TRGO'),
        **_by_option('TIM8_CC2', 8, 'TIM4_CC3'), **_by_option('TIM8_CC4', 9, 'TIM4_TRGO'),
        **_numbered(
            'TIM8_TRGO TIM8_TRGO2 TIM12_TRGO TIM15_TRGO TIM16_CC1 TIM17_CC1 TIM20_CC2 TIM20_TRGO'
            ' TIM20_TRGO2 TIM27_TRGO LPTIM1_CH2 PLAY1_OUT14', 10), **_HRTIM}}


def _dac(number):
    """RM0514 table 250. TSEL has only 4 bits, the highest one is in another field"""
    index = _DACS.index(number)
    first, second = ('TIM9', 'TIM12') if number in (1, 5, 7, 9) else ('TIM12', 'TIM9')
    general = {1: 2, 7: 2, 2: 3, 8: 3, 5: 4, 9: 4, 6: 5, 10: 5}[number]
    trigger = {
        **_numbered(
            f'SOFTWARE TIM1_TRGO TIM6_TRGO TIM7_TRGO TIM8_TRGO {first}_TRGO TIM15_TRGO TIM20_TRGO'
            ' _ TIM26_TRGO TIM27_TRGO LPTIM1_CH1 EXTI9'),
        **_play(index, first=13), **_numbered(
            'HRTIM1_DACTRG1 HRTIM1_DACTRG2 HRTIM1_DACTRG3 '
            + ' '.join(f'HRTIM1_DAC_RESET_TRG{item}' for item in range(1, 7)), 14)}
    return {
        'CR.TSEL': {name: item for name, item in trigger.items() if item < 16},
        'STMODR.STRSTTRIGSEL': trigger,
        'STMODR.STINCTRIGSEL': {
            **_numbered(
                f'SOFTWARE TIM1_TRGO TIM1_TRGO2 TIM{general}_TRGO TIM6_TRGO TIM7_TRGO TIM8_TRGO'
                f' TIM8_TRGO2 {second}_TRGO TIM15_TRGO TIM20_TRGO TIM20_TRGO2 _ _ TIM26_TRGO'
                ' TIM27_TRGO LPTIM1_CH1 _ EXTI10'),
            **_play(index + 8, first=19), **_numbered(
                ' '.join(f'HRTIM1_DAC_STEP_TRG{item}' for item in range(1, 7)), 20)}}


# RM0514 30.3, INMSEL 4 to 6, the other numbers are the ground
_COMP_DAC = {
    1: {'DAC1_CH1': 4, 'DAC8_CH1': 5}, 2: {'DAC2_CH1': 4, 'DAC9_CH1': 5},
    3: {'DAC9_CH1': 5, 'DAC1_CH1': 6}, 4: {'DAC10_CH1': 5, 'DAC1_CH1': 6},
    5: {'DAC5_CH1': 4, 'DAC2_CH1': 5, 'DAC10_CH1': 6}, 6: {'DAC6_CH1': 4, 'DAC8_CH1': 6},
    7: {'DAC7_CH1': 4, 'DAC6_CH1': 6}, 8: {'DAC8_CH1': 4, 'DAC5_CH1': 6}}


def _comparator(number):
    """RM0514 30.3"""
    other = {'description': 'Input of the other comparator of the pair, for window mode'}
    amplifier = {f'OPAMP{(number + 1) // 2}_OUT': 2} if number < 7 else {}
    channel = 7 if number in (1, 3, 6, 8) else 6
    third = (
        'TIM2_OC3' if number in (1, 2, 5) else 'TIM2_OC4' if number in (3, 6) else 'TIM9_OC1')
    fourth = {4: 'TIM3_OC4', 6: 'TIM9_OC1'}.get(number, 'TIM3_OC3')
    return {
        'CSR.INMSEL': {
            **_numbered('QUARTER_VREF HALF_VREF THREE_QUARTERS_VREF VREF'), **_COMP_DAC[number],
            'INM1': 7, 'INM2': 8, 'WINDOW': {'value': 9, **other}},
        'CSR.INPSEL': {
            **_numbered('INP1 INP2'), **amplifier, 'WINDOW': {'value': 3, **other}},
        'CSR.BLANKING': {
            **_numbered(
                f'NONE TIM1_OC5 TIM1_OC{channel} {third} {fourth} TIM4_OC3 TIM8_OC5'
                f' TIM8_OC{channel} TIM12_OC1 TIM20_OC5 TIM20_OC{channel} TIM15_OC1 TIM15_OC2'),
            **({'TIM9_OC1': 14} if number == 1 else {}), **_play(number + 5, first=15)}}


def _amplifier(pins, last):
    """RM0514 tables 267, 271 and 272, last is the input 3"""
    inputs = {
        **{f'INP{number}': {'value': number, 'description': pin}
           for number, pin in enumerate(pins)}, **last}
    return {
        'CSR.VP_SEL': inputs, 'TCMR.VPS_SEL': inputs,
        'TCMR.TIMCM_SEL': _numbered(
            'NONE TIM1_OC6 TIM2_OC4 TIM8_OC6 TIM12_OC1 TIM15_OC2 TIM20_OC6'),
        'TCMR.TIMPGA_SEL': _numbered(
            'NONE TIM1_OC6 TIM3_OC2 TIM8_OC6 TIM9_OC1 TIM15_OC2 TIM20_OC6')}


def _advanced(adcs, inputs, triggers, clear):
    """RM0514 tables 452 to 460, `adcs` are the ones of watchdogs, the rest outputs of PLAY1"""
    return {
        'TISEL.TI1SEL': {
            **_numbered('GPIO COMP1_OUT COMP2_OUT COMP3_OUT COMP4_OUT'),
            **_play(inputs[0], first=9)},
        'TISEL.TI2SEL': {'GPIO': 0, **_play(inputs[1], first=9)},
        'TISEL.TI3SEL': {'GPIO': 0, **_play(inputs[2], first=3)},
        'TISEL.TI4SEL': {'GPIO': 0, **_play(inputs[3], first=3)},
        'AF1.ETRSEL': {
            'GPIO': 0, **_COMP, **_numbered(' '.join(
                f'ADC{adc}_AWD{number}' for adc in adcs for number in (1, 2, 3)), 17),
            **_play(*triggers, first=23)},
        'AF2.OCRSEL': {**_CLEAR, **_play(*clear, first=12)}}


def _general(number, inputs, triggers, clear):
    """TIM2 to TIM5, RM0514 tables 478 to 484, `inputs` and others are outputs of PLAY1"""
    can, other_can = {2: (1, 2), 3: (2, 3), 4: (3, 1), 5: (1, 2)}[number]
    play = [_play(output, first=first) for output, first in zip(inputs, (9, 9, 3, 3))]
    play += [{}] * (4 - len(play))
    return {
        'TISEL.TI1SEL': {
            **_numbered('GPIO COMP1_OUT COMP3_OUT COMP5_OUT COMP7_OUT'), 'TIM1_TRGO': 7,
            'TIM15_TRGO' if number == 2 else 'TIM2_TRGO': 8, f'FDCAN{can}_RXEOF': 10, **play[0]},
        'TISEL.TI2SEL': {
            **_numbered('GPIO COMP2_OUT COMP4_OUT COMP6_OUT COMP8_OUT'),
            'TIM15_TRGO' if number == 3 else 'TIM3_TRGO': 7, 'TIM8_TRGO': 8,
            f'FDCAN{can}_TXEOF': 10, **play[1]},
        'TISEL.TI3SEL': {
            'GPIO': 0, 'TIM15_TRGO' if number == 4 else 'TIM4_TRGO': 1, 'TIM20_TRGO': 2,
            f'FDCAN{other_can}_RXEOF': 4, **play[2]},
        'TISEL.TI4SEL': {
            'GPIO': 0, 'TIM15_TRGO' if number == 5 else 'TIM5_TRGO': 1,
            f'FDCAN{other_can}_TXEOF': 4, **play[3]},
        'AF1.ETRSEL': {
            'GPIO': 0, **_COMP,
            **{f'TIM{other}_ETR': other + 11 for other in (2, 3, 4, 5) if other != number},
            **({f'ADC{number - 1}_AWD{watchdog}': watchdog + 16 for watchdog in (1, 2, 3)}
               if number < 5 else {}),
            'USB_SOF': 20, **({'LSE': 22} if number == 2 else {}), **_play(*triggers, first=23)},
        'AF2.OCRSEL': {**_CLEAR, **_play(*clear, first=12)}}


# RM0514 tables 504, 505, 516, 517 and 521
_CLOCK_INPUTS = {'MCO1': 2, 'MCO2': 3, 'HSI_DIV1024': 4}
_INPUTS = {
    'TIM9': {
        'TISEL.TI1SEL': {
            'GPIO': 0, 'COMP1_OUT': 1, **_CLOCK_INPUTS, 'USB_SOF': 6, 'TIM1_TRGO': 7,
            'TIM2_TRGO': 8, 'PLAY1_OUT13': 9},
        'TISEL.TI2SEL': {
            'GPIO': 0, 'COMP2_OUT': 1, 'TIM15_TRGO': 6, 'TIM3_TRGO': 7, 'TIM8_TRGO': 8,
            'PLAY1_OUT1': 9}},
    'TIM10': {'TISEL.TI1SEL': {**_numbered('GPIO COMP3_OUT I3C1_IBIACK'), 'PLAY1_OUT10': 9}},
    'TIM11': {'TISEL.TI1SEL': {'GPIO': 0, 'COMP4_OUT': 1, 'PLAY1_OUT11': 9}},
    'TIM12': {
        'TISEL.TI1SEL': {
            'GPIO': 0, 'COMP5_OUT': 1, **_CLOCK_INPUTS, 'USB_SOF': 6, 'TIM4_TRGO': 7,
            'TIM20_TRGO': 8, 'PLAY1_OUT7': 9},
        'TISEL.TI2SEL': {
            'GPIO': 0, 'COMP6_OUT': 1, 'TIM15_TRGO': 6, 'TIM5_TRGO': 7, 'PLAY1_OUT14': 9}},
    'TIM13': {'TISEL.TI1SEL': {**_numbered('GPIO COMP7_OUT I3C1_IBIACK'), 'PLAY1_OUT12': 9}},
    'TIM14': {'TISEL.TI1SEL': {'GPIO': 0, 'COMP8_OUT': 1, 'PLAY1_OUT1': 9}},
    'TIM15': {
        'TISEL.TI1SEL': {
            'GPIO': 0, 'COMP1_OUT': 1, **_CLOCK_INPUTS, 'COMP4_OUT': 6, 'COMP5_OUT': 7,
            'COMP7_OUT': 8, 'PLAY1_OUT4': 9, 'LSE': 10},
        'TISEL.TI2SEL': {
            **_numbered('GPIO COMP2_OUT COMP3_OUT COMP6_OUT COMP8_OUT'), 'PLAY1_OUT5': 9},
        'AF2.OCRSEL': {**_CLEAR, **_play(7, 8, first=12)}},
    'TIM16': {
        'TISEL.TI1SEL': {**_numbered('GPIO COMP6_OUT LSI LSE RTC_WKUP'), 'PLAY1_OUT5': 9},
        'AF2.OCRSEL': {**_CLEAR, **_play(9, 10, first=12)}},
    # the clock of RTC made from HSE
    'TIM17': {
        'TISEL.TI1SEL': {**_numbered('GPIO COMP5_OUT HSE_RTC MCO1'), 'PLAY1_OUT9': 9},
        'AF2.OCRSEL': {**_CLEAR, **_play(11, 13, first=12)}}}


def _dma(number, line):
    """RM0514 tables 155 and 167. The LL driver has also TIM5_TRGO (41), tables don't."""
    channels = 8 if line in _BIG else 6
    return {'CxTR2.TRIGSEL': {
        **_numbered(
            'EXTI0 EXTI1 EXTI2 EXTI3 EXTI4 EXTI5 EXTI6 EXTI7 TAMP_TRG1 TAMP_TRG2 _ LPTIM1_CH1'
            ' LPTIM1_CH2 _ _ RTC_ALARMA RTC_ALARMB RTC_WKUP'),
        **{f'GPDMA{dma}_CH{channel}_TC': 10 + 8 * dma + channel
           for dma in (1, 2) for channel in range(channels)},
        **_numbered('TIM2_TRGO TIM15_TRGO TIM12_TRGO', 34),
        **_play(3 if number == 1 else 15, first=37),
        **_numbered('TIM9_TRGO TIM7_TRGO TIM6_TRGO', 38)}}


# RM0514 tables 538 to 542
_LPTIM = {
    'CFGR.TRIGSEL': _numbered(
        'GPIO RTC_ALARMA RTC_ALARMB RTC_TAMP1 RTC_TAMP2 GPDMA1_CH1_TC COMP2_OUT PLAY1_OUT10'),
    'CFGR2.IN1SEL': _numbered('GPIO COMP1_OUT COMP3_OUT COMP5_OUT'),
    'CFGR2.IN2SEL': _numbered('GPIO COMP2_OUT COMP4_OUT COMP6_OUT'),
    'CFGR2.IC1SEL': _numbered('GPIO COMP1_OUT HSI_DIV1024 PLAY1_OUT8'),
    'CFGR2.IC2SEL': _numbered('GPIO LSI LSE PLAY1_OUT9')}


def _values(line):
    """Constants of one chip, also with sources which it doesn't have"""
    return {
        'ADC1': _ADC12, 'ADC2': _ADC12, 'ADC3': _ADC3,
        **{f'DAC{number}': _dac(number) for number in _DACS},
        **{f'COMP{number}': _comparator(number) for number in _COMPARATORS},
        'OPAMP1': _amplifier(('PA1', 'PA3', 'PA7'), {'DAC5_CH1': 3}),
        'OPAMP2': _amplifier(('PA7', 'PB14', 'PB0', 'PC1'), {}),
        'OPAMP3': _amplifier(('PB0', 'PB13', 'PA1'), {'DAC6_CH1': 3}),
        'TIM1': _advanced((1,), (0, 2, 1, 8), (6, 8), (0, 6)),
        'TIM8': _advanced((2, 3), (14, 10, 12, 5), (6, 10), (5, 14)),
        'TIM20': _advanced((3,), (3, 7, 8, 9), (6, 14), (12, 1)),
        'TIM2': _general(2, (15, 15, 3, 0), (4, 2), (15, 7)),
        'TIM3': _general(3, (8, 9, 10, 11), (4, 13), (3, 2)),
        'TIM4': _general(4, (6, 11, 12), (5, 15), (3, 1)),
        'TIM5': _general(5, (), (), ()),
        **_INPUTS, 'LPTIM1': _LPTIM, 'GPDMA1': _dma(1, line), 'GPDMA2': _dma(2, line)}


def _existing(values, line):
    """Constants without the ones of missing sources, ordered by number

    HRTIM1, which only some MCUs of one silicon have, is the last one, so MCUs with it can include
    the ones without it. Field where only the pin is left has no constants.
    """
    missing = tuple(
        f'{name}_' for name in (
            'ADC3', 'FDCAN2', 'FDCAN3', 'HRTIM1', 'OPAMP1', 'OPAMP2', 'OPAMP3', 'PLAY1', 'TIM3',
            'TIM4', 'TIM5', 'TIM20', 'USB')
        if not _is_there(name, line))
    result = {}
    for field, items in values.items():
        items = {
            source: item for source, item in sorted(items.items(), key=lambda item: (
                item[0].startswith('HRTIM'),
                item[1]['value'] if isinstance(item[1], dict) else item[1]))
            if not source.startswith(missing)}
        if line in _SMALL:
            # nothing can replace the source there, TIM4 is missing
            items = {
                source: item['value'] if 'by a bit of OR' in str(item) else item
                for source, item in items.items()}
        if items.keys() - {'GPIO'}:
            result[field] = items
    return result


VALUES = {
    (f'STM32G5{line}', name): _existing(values, line)
    for line in _G5 for name, values in _values(line).items()
    if _is_there(name, line) and _existing(values, line)}

# STCALIB: RM0514 18.2. Revision r0p4 is in headers and in the pack, CPUID isn't in the manual.
CORES = {
    'g5': ('STM32L476', {
        'block': 'cm33', 'features': ['fpu', 'mpu', 'sau', 'dsp', 'etm', 'cti'],
        'SCB': {'reset_value': {'CPUID': 0x410FD214}, 'unverified': True},
        'SYSTICK': {'reset_value': {'CALIB': 0x000003E8}}})}

# RM0514 7.3.4 (table 39) and datasheets
CLOCKS = {
    f'STM32G5{line}': {
        'ref': f'RM0514 7.3.4 (table 39), 10.11, {tables}',
        'max': {
            name: {'RANGE0': 280, 'RANGE1': 240, 'RANGE2': 170}
            for name in ('SYSCLK', 'HCLK', 'PCLK1', 'PCLK2', 'PCLK3')},
        'scales': {
            'RANGE0': {
                'settings': 'PWR.VOSCR.VOS=RANGE0',
                'description': 'At most 105 °C of the junction'},
            'RANGE1': {'settings': 'PWR.VOSCR.VOS=RANGE1'},
            'RANGE2': {'settings': 'PWR.VOSCR.VOS=RANGE2'}},
        'flash': [
            {'scale': 'RANGE0', 'ACR.LATENCY': [42, 84, 126, 168, 210, 252, 280],
             'ACR.WRHIGHFREQ': [84, 168, 252, 280]},
            {'scale': 'RANGE1', 'ACR.LATENCY': [34, 68, 102, 137, 171, 205, 240],
             'ACR.WRHIGHFREQ': [68, 137, 205, 240]},
            {'scale': 'RANGE2', 'ACR.LATENCY': [30, 60, 90, 120, 150, 170],
             'ACR.WRHIGHFREQ': [60, 120, 170]}]}
    for lines, tables in ((_SMALL, 'DS15281 table 17'), (_BIG, 'DS14920 table 18'))
    for line in lines}

HEADER_NAMES = {'g5': {
    'GTZC1_TZSC1_PERIPH': 'GTZC1_TZSC', 'GTZC1_TZSC1_MPCWM1': 'GTZC1_TZSC',
    'GTZC1_TZIC1': 'GTZC1_TZIC', 'DCACHE': 'DCACHE1', 'CORDIC1': 'CORDIC', 'USB_DRD_FS': 'USB',
    # each memory, region and channel has its own instance in headers, and so does each protocol
    # of POSENC
    **{f'RAMCFG_SRAM{number}': 'RAMCFG' for number in (1, 2, 3)},
    **{f'OTFDEC1_REGION{number}': 'OTFDEC1' for number in (1, 2, 3, 4)},
    **{f'POSENC{number}_{name}': f'POSENC{number}' for number in (1, 2) for name in ('HD', 'ED3')},
    **{f'{dma}_CH{channel}': dma for dma in ('GPDMA1', 'GPDMA2') for channel in range(8)},
    **{f'{name}{number}': f'{name}{number}'
       for name, numbers in (('COMP', _COMPARATORS), ('OPAMP', (1, 2, 3))) for number in numbers}}}

# registers of POSENC are described from its beginning, headers have the common ones at 0x3800
BASES = {
    (f'STM32G5{line}', f'POSENC{number}'): address
    for line in _BIG for number, address in ((1, 0x44010000), (2, 0x44014000))}

# bits which two comparators share have their own instance in headers
MISSING = {
    f'STM32G5{line}': {
        'COMP12_COMMON', 'COMP34_COMMON', 'COMP56_COMMON', 'COMP78_COMMON'}
    for line in _G5}

# RM0514 table 173, PVD and AVD are lines of EXTI
IRQ_OWNERS = {('g5', 'PVD_AVD'): ('EXTI',), ('g5', 'GTZC'): ('GTZC1_TZIC',)}
IRQ_NAMES = {
    'GTZC1': 'GTZC', 'DCACHE': 'DCACHE1', 'CORDIC1': 'CORDIC', 'I2C4_ERR': 'I2C4_ER'}

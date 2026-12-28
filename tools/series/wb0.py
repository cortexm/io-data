"""Rules of STM32WB0 by RM0529 (WB05), RM0530 (WB06 and WB07) and RM0505 (WB09)

There are three silicons: WB05 (die 028), WB06 and WB07 (die 01E, the oldest one) and WB09
(die 032). There is no DEV_ID, only the part number in SYSCFG.JTAG_ID. WB06 has the same manual
and peripherals as WB07, only a half of RAM. It is the same family as STM32WL3, so most blocks are
shared with it, not with other STM32WB.
"""

_LINES = ('05', '06', '07', '09')
_OLD = ('06', '07')
_TIM2 = (
    'ch1', 'ch2', 'ch34', 'updown', 'slave', 'ts5', 'occs', 'etr', 'dma', 'dma_ch2', 'tisel')
_TIM1 = (
    'ch1', 'ch2', 'ch34', 'ch56', 'updown', 'slave', 'occs', 'etr', 'break', 'bkf', 'break2', 'af')
_TIM16 = ('ch1', 'dma', 'break', 'af', 'tisel')
_PORT = ('brr', 'lckr', 'afr')


def _blocks(line):
    """What the MCU has, RM0529 2.2.2, RM0530 2.2.2, RM0505 2.2.2"""
    blocks = {
        'RTC': ('rtc_v2_wl3', ()), 'IWDG': ('iwdg_v2', ()),
        'I2C1': ('i2c_v2', ('smbus',)), 'SPI3': ('spi_v2_f7', ('i2s',)),
        'USART1': ('usart_v3_wl3', ('uart', 'sync', 'smartcard')),
        'CRC': ('crc_v3', ()), 'RADIO_CTRL': ('radio_ctrl_v1', ()), 'WAKEUP': ('wakeup_v1', ()),
        'GPIOA': ('gpio_v2', _PORT), 'GPIOB': ('gpio_v2', _PORT),
        'DMA1': ('bdma_v1_g4', ()), 'DMAMUX1': ('dmamux_wl3', ())}
    if line in _OLD:
        return blocks | {
            'SYSCFG': ('syscfg_wb0_wb07', ()), 'FLASH': ('flash_wb0', ('ram_size',)),
            'PWR': ('pwr_wb0_wb07', ()), 'RCC': ('rcc_wb0_wb07', ()),
            'TIM1': ('tim_v2_advanced_wb0', _TIM1), 'I2C2': ('i2c_v2', ('smbus',)),
            'SPI1': ('spi_v2', ()), 'SPI2': ('spi_v2_f7', ('i2s',)),
            'ADC1': ('adc_wb0_wb07', ('ldo',)), 'PKA': ('pka_wb0_wb07', ()),
            'RNG': ('rng_wl3', ()), 'LPUART1': ('lpuart_v3_wb0_wb07', ()),
            'BLUE': ('blue_v1', ('preempt', 'debug')), 'RRM': ('rrm_v1_wb07', ())}
    blocks |= {
        'SYSCFG': ('syscfg_wb0', ()), 'RCC': ('rcc_wb0', ()),
        'LPUART1': ('lpuart_v3', ()), 'TIM16': ('tim_v2_1ch_break_wb0', _TIM16),
        'TIM17': ('tim_v2_1ch_break_wb0', (*_TIM16, 'or')),
        'BLUE': ('blue_v1', ('cte',)), 'RRM': ('rrm_v1', ())}
    if line == '05':
        return blocks | {
            'FLASH': ('flash_wb0', ()), 'PWR': ('pwr_wb0', ('pvd_in',)),
            'ADC1': ('adc_wl3', ('ldo',)), 'RNG': ('rng_wl3', ()),
            'TIM2': ('tim_v2_wl3', _TIM2), 'PKA': ('pka_v1_wb0', ())}
    return blocks | {
        'FLASH': ('flash_wb0_wb09', ('ram_size',)), 'PWR': ('pwr_wb0', ('sdwn', 'trim')),
        'ADC1': ('adc_wl3', ()), 'RNG': ('rng_wb0_wb09', ()),
        'TIM2': ('tim_v2_wl3', (*_TIM2, 'trgo')), 'PKA': ('pka_v1_wb0_wb09', ())}


# no described chip is of this series, so all peripherals are here
BLOCKS = {
    (f'STM32WB{line}', name): block for line in _LINES for name, block in _blocks(line).items()}

# STM32_open_pin_data has numbers of dies, which no register has
DEV_IDS = {f'STM32WB{line}': None for line in _LINES}

# Revision of the core is only by headers, r0p1 is the one of the core table. SysTick runs only
# from the clock of the core (2.3 of all manuals), so the default of its block (no reference
# clock, no calibration) is a guess.
CORES = {'wb0': ('STM32F072', {
    'block': 'cm0plus', 'features': ['mpu'], 'SYSTICK': {'unverified': True}})}

# only WB05 has its own type for RAM of PKA
HEADER_NAMES = {'wb0': {'PKA_RAM': 'PKA'}}

# Interrupts whose owner can't be known from the name, RM0529 table 6 and 25.2.1. UPCONV and
# RADIO_TIMER_ERROR are reserved in all three manuals, only headers have them. HAL clears the
# second one in BLUE.DEBUGCMDREG. UPCONV is from the converter of the bus between the core and
# the radio, which has no registers in manuals. RCC controls it, so it is there. The name of the
# interrupt of DMA1 is in wl3.py.
IRQ_OWNERS = {
    ('wb0', 'PVD'): ('PWR',), ('wb0', 'ADC'): ('ADC1',), ('wb0', 'UPCONV'): ('RCC',),
    ('wb0', 'RADIO_TXRX'): ('BLUE',), ('wb0', 'RADIO_TXRX_SEQ'): ('BLUE',),
    ('wb0', 'RADIO_TIMER_ERROR'): ('BLUE',), ('wb0', 'RADIO_RRM'): ('RRM', 'RADIO_CTRL'),
    ('wb0', 'RADIO_TIMER_CPU_WKUP'): ('WAKEUP',), ('wb0', 'RADIO_TIMER_TXRX_WKUP'): ('WAKEUP',)}

# the converter of the bus has registers only in the header
MISSING = {f'STM32WB{line}': ('AHBUPCONV',) for line in _OLD}

# One clock CLK_SYS for the core and all buses, no divider of a bus and no voltage scales. It is
# made of 64 MHz (HSI or PLL64M) or of the direct HSE (32 MHz) by RCC.CFGR.CLKSYSDIV. The radio has
# its own clock.
_CLOCKS_REF = {
    '05': 'RM0529 6.2, 9.4.2, DS14591 table 16', '06': 'RM0530 6.2, 9.4.2, DS14676 table 13',
    '07': 'RM0530 6.2, 9.4.2, DS14676 table 13', '09': 'RM0505 6.2, 9.3.2, DS14210 table 13'}
CLOCKS = {
    f'STM32WB{line}': {
        'ref': ref,
        'max': {'SYSCLK': 64, 'HCLK': 64, 'PCLK': 64},
        'flash': [{'CONFIG.WAIT_STATES': [32, 64]}]}
    for line, ref in _CLOCKS_REF.items()}

# only the pin is connected (RM0529 and RM0505 16.4, 17.4), TIM1 has no TISEL
VALUES = {
    (f'STM32WB{line}', name): {
        f'TISEL.TI{number}SEL': {'GPIO': 0} for number in range(1, count + 1)}
    for line in ('05', '09') for name, count in (('TIM2', 4), ('TIM16', 1), ('TIM17', 1))}

# PA2 and PA3 are SWD, all other pins have a pull-up. WB05 and WB09 don't have PA4 to PA7, PA12 to
# PA15 and PB8 to PB11 (7.4.1 to 7.4.8 of all manuals, RM0529 has wrong 0x00555555 for port B).
_PORT_A = {'MODER': 0x000000A0, 'OSPEEDR': 0x00000030}
_PORT_B = {'MODER': 0, 'OSPEEDR': 0}
_SMALL = {
    'GPIOA': _PORT_A | {'PUPDR': 0x00550095}, 'GPIOB': _PORT_B | {'PUPDR': 0x55005555}}
_BIG = {
    'GPIOA': _PORT_A | {'PUPDR': 0x55555595}, 'GPIOB': _PORT_B | {'PUPDR': 0x55555555}}
_IDS = {'JTAG_ID': 0x0201E041, 'DIE_ID': 0x00000120}
RESET_VALUES = {
    **{(f'STM32WB{line}', name): values
       for line in _LINES for name, values in (_BIG if line in _OLD else _SMALL).items()},
    ('STM32WB05', 'ADC1'): {'VERSION_ID': 0x30, 'CONF': 0x00020002},
    ('STM32WB09', 'ADC1'): {'VERSION_ID': 0x21, 'CONF': 0x000A0002},
    ('STM32WB06', 'SYSCFG'): _IDS, ('STM32WB07', 'SYSCFG'): _IDS,
    ('STM32WB09', 'SYSCFG'): {'JTAG_ID': 0x02032041, 'DIE_ID': 0x00000110},
    ('STM32WB09', 'RADIO_CTRL'): {'RADIO_CONTROL_ID': 0x00003000}}

"""Rules of STM32WL3 by RM0511 (WL30, WL31 and WL33), WL3R by its header and SVD

WL30, WL31 and WL33 are one silicon (die 027), WL3R is another one (die 122). There is no DEV_ID,
only the part number in SYSCFG.JTAG_ID. WL30 to WL33 share one header with all peripherals of WL33,
what the smaller ones don't have is in MISSING. WL3R has its own header and isn't in the manual.
It is the same family as STM32WB0, not as other STM32WL.
"""

_LINES = ('30', '31', '33', '3R')
_TIM2 = (
    'ch1', 'ch2', 'ch34', 'updown', 'slave', 'ts5', 'occs', 'etr', 'trgo', 'dma', 'dma_ch2',
    'tisel', 'tde')
_TIM16 = ('ch1', 'dma', 'break', 'af', 'tisel', 'slave', 'ts5', 'trgo', 'or')
_PORT = ('brr', 'lckr', 'afr')


def _blocks(line):
    """What the MCU has, RM0511 2.2.2"""
    is_big = line == '33'
    # comparator is only in WL33, inputs of ADC in all but WL30
    comp = ('comp',) if is_big else ()
    adc = () if line == '30' else ('adc',)
    blocks = {
        'SYSCFG': ('syscfg_wl3', ()), 'FLASH': ('flash_wl3', ()), 'PWR': ('pwr_wl3', ()),
        'RCC': ('rcc_wl3', ()), 'DBGMCU': ('dbgmcu_wl3', ()),
        'TIM2': ('tim_v2_wl3', (*_TIM2, *adc, *comp)),
        'TIM16': ('tim_v2_1ch_break_wl3', (*_TIM16, *comp)),
        'RTC': ('rtc_v2_wl3', ('tamper',)), 'IWDG': ('iwdg_v2', ()),
        'USART1': ('usart_v3_wl3', ('uart', 'sync', 'smartcard')), 'LPUART1': ('lpuart_v3', ()),
        # WL30 has no I2S by the note in RM0511 4 and by DS14855, table 94 has the same for all
        'SPI3': ('spi_v2', ()) if line == '30' else ('spi_v2_f7', ('i2s',)),
        'CRC': ('crc_v3', ()), 'RNG': ('rng_wl3', ()), 'AES': ('aes_f4', ('npblb',)),
        'MR_SUBG': ('mr_subg_v1', ('div12',) if line == '3R' else ()),
        'GPIOA': ('gpio_v2', _PORT), 'GPIOB': ('gpio_v2', _PORT),
        'DMA1': ('bdma_v1_g4', ()), 'DMAMUX1': ('dmamux_wl3', ())}
    if line != '30':
        blocks |= {'ADC1': ('adc_wl3', ()), 'I2C1': ('i2c_v2', ('smbus',))}
    if line in ('31', '33'):
        blocks['SPI1'] = 'spi_v2', ()
    if is_big:
        blocks |= {
            'I2C2': ('i2c_v2', ('smbus',)), 'COMP': ('comp_wl3', ()), 'DAC1': ('dac_wl3', ()),
            'LCD': ('lcd_v1_wl3', ()), 'LCSC': ('lcsc_v1', ()), 'LPAWUR': ('lpawur_v1', ())}
    return blocks


# no described chip is of this series, so all peripherals are here
BLOCKS = {
    (f'STM32WL{line}', name): block for line in _LINES for name, block in _blocks(line).items()}

# STM32_open_pin_data has numbers of dies, which no register has
DEV_IDS = {f'STM32WL{line}': None for line in _LINES}

NOTES = {
    'STM32WL3R':
        'RM0511 is not for this MCU and no other manual is available. Everything is only by its'
        ' header, SVD, DS15018 and the LL driver. What these do not say is only a guess, as in'
        ' STM32WL33 by RM0511: meanings of fields and values after reset.'}

# Revision of the core is only by headers, r0p1 is the one of the core table. SysTick runs only
# from the clock of the core (RM0511 2.3), so the default of its block (no reference clock, no
# calibration) is a guess.
CORES = {'wl3': ('STM32F072', {
    'block': 'cm0plus', 'features': ['mpu'], 'SYSTICK': {'unverified': True}})}

# the radio has one type for each group of registers in headers
HEADER_NAMES = {'wl3': {
    'COMP1': 'COMP', 'MR_SUBG_RADIO': 'MR_SUBG',
    **{f'MR_SUBG_GLOB_{name}': 'MR_SUBG' for name in (
        'STATIC', 'DYNAMIC', 'STATUS', 'MISC', 'RETAINED')}}}

# interrupts whose owner can't be known from the name, RM0511 table 7
IRQ_OWNERS = {
    ('wl3', 'PVD'): ('PWR',), ('wl3', 'ADC'): ('ADC1',), ('wl3', 'DAC'): ('DAC1',),
    ('wl3', 'COMP1'): ('COMP',), ('wl3', 'LCSC_LC_ACTIVITY'): ('LCSC',),
    **{('wl3', name): ('MR_SUBG',) for name in (
        'MRSUBG', 'MRSUBG_BUSY', 'MRSUBG_TX_RX_SEQUENCE', 'MRSUBG_TIMER_CPU_WKUP',
        'MRSUBG_WKUP')}}

# One interrupt for all channels. The table is shared by all series, but only headers of WL3 and
# WB0 have this name.
IRQ_NAMES = {'DMA': 'DMA1'}

# the header is shared with WL33, RM0511 table 3 (notes 1 and 2)
_WL33_ONLY = ('COMP', 'DAC1', 'I2C2', 'LCD', 'LCSC', 'LPAWUR')
MISSING = {
    # names of the header
    chip: tuple('COMP1' if name == 'COMP' else name for name in names)
    for chip, names in (
        ('STM32WL30', (*_WL33_ONLY, 'ADC1', 'I2C1', 'SPI1')), ('STM32WL31', _WL33_ONLY))}
# the same for their interrupts, they have no owner then
_WL33_IRQS = ('COMP1', 'DAC', 'I2C2', 'LCD', 'LCSC', 'LCSC_LC_ACTIVITY', 'LPAWUR')
IRQS = {
    (chip, 'SYSCFG'): dict.fromkeys(names, False)
    for chip, names in (
        ('STM32WL30', (*_WL33_IRQS, 'ADC', 'I2C1', 'SPI1')), ('STM32WL31', _WL33_IRQS))}

# RM0511 6.2, 6.2.1, 9.3.2: there is one clock CLK_SYS for the core and all buses, no divider of a
# bus and no voltage scales. It is made of HSI (64 MHz) or of the direct HSE (48 MHz, WL3 accepts
# 50 MHz, too) by RCC.CFGR.CLKSYSDIV. The radio has its own clock.
CLOCKS = {
    f'STM32WL{line}': {
        'ref': 'DS15018 3.8, table 1' if line == '3R' else 'RM0511 6.2, 6.2.1, 9.3.2',
        'max': {'SYSCLK': 64, 'HCLK': 64, 'PCLK': 64},
        'flash': [{'CONFIG.WAIT_STATES': [32, 64]}]}
    for line in _LINES}

# only the pin is connected, COMP1_OUT of WL33 is in TIM2.OR1 and TIM16.OR (RM0511 20.4.22, 21.4.19)
VALUES = {
    (f'STM32WL{line}', name): {
        f'TISEL.TI{number}SEL': {'GPIO': 0} for number in range(1, count + 1)}
    for line in _LINES for name, count in (('TIM2', 4), ('TIM16', 1))}

# RM0511 7.4.1 to 7.4.8: PA2 and PA3 are SWD, all other pins have a pull-up
RESET_VALUES = {
    (f'STM32WL{line}', name): values for line in _LINES for name, values in (
        ('GPIOA', {'MODER': 0x000000A0, 'OSPEEDR': 0x00000030, 'PUPDR': 0x55555595}),
        ('GPIOB', {'MODER': 0, 'OSPEEDR': 0, 'PUPDR': 0x55555555}))}

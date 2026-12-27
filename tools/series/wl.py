"""Rules of STM32WLE4 and WLE5 by RM0461, and of STM32WL54, WL55 and WL5M by RM0453

All of them are the same silicon (DEV_ID 0x497). WL54, WL55 and WL5M have also Cortex-M0+
and security (GTZC), so each of them is two chips: STM32WL55_CM4 and STM32WL55_CM0P. Both
manuals have the same chapters, only their numbers differ. WL3 is another series.
"""

_WLE = ('WLE4', 'WLE5')
_WL5 = ('WL54', 'WL55', 'WL5M')
_WL5_CM4 = tuple(f'{line}_CM4' for line in _WL5)
_WL5_CM0P = tuple(f'{line}_CM0P' for line in _WL5)
_ALL = (*_WLE, *_WL5_CM4, *_WL5_CM0P)

_TIMER = (
    'updown', 'slave', 'ts5', 'occs', 'etr', 'trgo', 'dma', 'dma_ch2')
_OPTIONS = ('af', 'tisel', 'or', 'comp', 'comp2')
_USART = ('uart', 'sync', 'smartcard')
_GPIO = ('brr', 'lckr', 'afr')

# no described chip is of this series, so all peripherals are here
_PERIPHERALS = {
    # RM0461 3.8, 5.5, 6.4, 7.4, 9.2, 14.6 and 36.11
    'FLASH': ('flash_wl', ()), 'PWR': ('pwr_wl', ()), 'RCC': ('rcc_wl_cm4', ()),
    'HSEM': ('hsem_wl', ()), 'SYSCFG': ('syscfg_wl', ()), 'EXTI': ('exti_wl', ()),
    'DBGMCU': ('dbgmcu_wl', ()),
    # RM0461 8.4 and tables 60 to 63
    **{f'GPIO{port}': ('gpio_v2', _GPIO) for port in 'ABCH'},
    # RM0461 11.6 (table 66), 12.6 (table 71), 15.4, 28.4 and 29.5
    'DMA1': ('bdma_wl', ()), 'DMA2': ('bdma_wl', ()), 'DMAMUX1': ('dmamux_l4r', ()),
    'CRC': ('crc_v3', ()), 'IWDG': ('iwdg_v2', ()), 'WWDG': ('wwdg_v2', ()),
    # RM0461 16.12, 17.7, 18.3 and 19.6
    'ADC1': ('adc_wl', ()), 'ADC1_COMMON': ('adc_common_u0', ()),
    'DAC1': ('dac_h7_u0', ()), 'VREFBUF': ('vrefbuf_l4', ()), 'COMP': ('comp_wl', ()),
    # RM0461 20.7, 21.7 and 22.7
    'RNG': ('rng_v2', ()), 'AES': ('aes_f4_u0', ()), 'PKA': ('pka_v1', ()),
    # RM0461 23.4, 24.4 and 25.4
    'TIM1': ('tim_v2_advanced_wb', (
        'ch1', 'ch2', 'ch34', 'ch56', *_TIMER, 'break', 'bkf', 'break2', 'sbif', *_OPTIONS)),
    'TIM2': ('tim_v2_32b_wb', ('ch1', 'ch2', 'ch34', *_TIMER, *_OPTIONS)),
    **{name: ('tim_v2_1ch_break_wb', ('ch1', 'dma', 'break', *_OPTIONS))
       for name in ('TIM16', 'TIM17')},
    # RM0461 26.7, only LPTIM1 has the encoder mode
    'LPTIM1': ('lptim_v1_l41x', ('encoder', 'rst', 'or')),
    'LPTIM2': ('lptim_v1_l41x', ('rst', 'or')), 'LPTIM3': ('lptim_v1_l41x', ('rst', 'or')),
    # RM0461 30.6, 31.6, 32.9, 33.8 and 34.7
    'RTC': ('rtc_v3_binary', ()), 'TAMP': ('tamp_v1_wl', ()),
    **{f'I2C{number}': ('i2c_v2', ('wakeup', 'smbus')) for number in (1, 2, 3)},
    'USART1': ('usart_v3', _USART), 'USART2': ('usart_v3', _USART),
    'LPUART1': ('lpuart_v3', ()),
    # RM0461 35.9 (table 248), SUBGHZSPI is connected only to the radio
    'SPI1': ('spi_v2_f7', ()), 'SPI2': ('spi_v2_f7', ('i2s',)),
    'SUBGHZSPI': ('spi_v2_f7', ())}

# What WL5x has different, both cores see the same registers
_DUAL_PERIPHERALS = _PERIPHERALS | {
    # RM0453 4.10, 6.6, 7.4, 8.4, 11.2, 16.6 and 38.12, with registers of the second core
    **{name: (_PERIPHERALS[name][0], ('c2',))
       for name in ('FLASH', 'PWR', 'RCC', 'HSEM', 'SYSCFG', 'EXTI', 'DBGMCU')},
    # RM0453 13.6 (table 77), 9.4, 3.5 and 3.6
    'DMA1': ('bdma_wl', ('secure',)), 'DMA2': ('bdma_wl', ('secure',)),
    'IPCC': ('ipcc_v1', ()), 'GTZC_TZSC': ('tzsc_wl', ()), 'GTZC_TZIC': ('tzic_wl', ())}

BLOCKS = {
    **{(f'STM32{chip}', name): item
       for chip in _WLE for name, item in _PERIPHERALS.items()},
    # DBGMCU is on the private bus of Cortex-M4 (RM0453 38.12), the header has it only for it
    **{(f'STM32{chip}', name): item
       for chip in (*_WL5_CM4, *_WL5_CM0P) for name, item in _DUAL_PERIPHERALS.items()
       if name != 'DBGMCU' or chip in _WL5_CM4},
    # the same registers, but each core enables clocks by its own ones (RM0453 7.4)
    **{(f'STM32{chip}', 'RCC'): ('rcc_wl_cm0p', ('c2',)) for chip in _WL5_CM0P}}

# RM0461 tables 60 to 63, RM0453 tables 71 to 74. Port C has pins 0 to 6 and 13 to 15, port H
# only 3.
_GPIO_RESETS = {
    'GPIOA': {'MODER': 0xABFFFFFF, 'OSPEEDR': 0x0C000000, 'PUPDR': 0x64000000},
    'GPIOB': {'MODER': 0xFFFFFEBF, 'OSPEEDR': 0x000000C0, 'PUPDR': 0x00000100},
    'GPIOC': {'MODER': 0xFC003FFF}, 'GPIOH': {'MODER': 0x000000C0}}

RESET_VALUES = {
    (f'STM32{chip}', name): values
    for chip in _ALL for name, values in _GPIO_RESETS.items()}

_GPIO_ONLY = {'GPIO': 0}
_SIGNALS = {
    **{f'EXTI{number}': number for number in range(16)},
    'DMAMUX1_EVT0': 16, 'DMAMUX1_EVT1': 17, 'LPTIM1_OUT': 18, 'LPTIM2_OUT': 19,
    'LPTIM3_OUT': 20}
_ETRSEL = {'OR1': 0, 'COMP1_OUT': 1, 'COMP2_OUT': 2}
_LPTIM_TRIGGERS = {
    'GPIO': 0, 'RTC_ALARMA': 1, 'RTC_ALARMB': 2, 'RTC_TAMP1': 3, 'RTC_TAMP2': 4,
    'RTC_TAMP3': 5, 'COMP1_OUT': 6, 'COMP2_OUT': 7}

# triggers of ADC1 are in its block
_VALUES = {
    # RM0461 tables 73 and 74, RM0453 tables 84 and 85
    'DMAMUX1': {'CxCR.SYNC_ID': _SIGNALS, 'RGxCR.SIG_ID': _SIGNALS},
    # RM0461 table 102, RM0453 table 114
    'DAC1': {'CR.TSEL': {
        'SOFTWARE': 0, 'TIM1_TRGO': 1, 'TIM2_TRGO': 2, 'LPTIM1_OUT': 11,
        'LPTIM2_OUT': 12, 'LPTIM3_OUT': 13, 'EXTI9': 14}},
    # RM0461 23.4.23, 23.4.27 and 23.4.29, RM0453 25.4.23, 25.4.27 and 25.4.29
    'TIM1': {
        'OR1.TI1_RMP': {'GPIO': 0, 'COMP1_OUT': 1},
        'OR1.ETR_ADC1_RMP': {'NONE': 0, 'ADC1_AWD1': 1, 'ADC1_AWD2': 2, 'ADC1_AWD3': 3},
        'AF1.ETRSEL': _ETRSEL,
        **{f'TISEL.TI{number}SEL': _GPIO_ONLY for number in (1, 2, 3, 4)}},
    # RM0461 24.4.22 to 24.4.24, RM0453 26.4.22 to 26.4.24
    'TIM2': {
        'OR1.TI4_RMP': {'GPIO': 0, 'COMP1_OUT': 1, 'COMP2_OUT': 2, 'COMP1_OR_COMP2': 3},
        'AF1.ETRSEL': _ETRSEL,
        **{f'TISEL.TI{number}SEL': _GPIO_ONLY for number in (1, 2)}},
    # RM0461 25.4.17, 25.4.19, 25.4.20 and 25.4.22, RM0453 27.4.17, 27.4.19, 27.4.20 and
    # 27.4.22
    'TIM16': {
        'OR1.TI1_RMP': {'GPIO': 0, 'LSI': 1, 'LSE': 2, 'RTC_WKUP': 3},
        'TISEL.TI1SEL': _GPIO_ONLY},
    'TIM17': {
        'OR1.TI1_RMP': {'GPIO': 0, 'MSI': 1, 'HSE_DIV32': 2, 'MCO': 3},
        'TISEL.TI1SEL': _GPIO_ONLY},
    # RM0461 tables 181 to 183, RM0453 tables 193 to 195
    'LPTIM1': {'CFGR.TRIGSEL': _LPTIM_TRIGGERS},
    'LPTIM2': {'CFGR.TRIGSEL': _LPTIM_TRIGGERS},
    'LPTIM3': {'CFGR.TRIGSEL': {'GPIO': 0, 'LPTIM1_OUT': 1, 'LPTIM2_OUT': 2}}}

VALUES = {
    (f'STM32{chip}', name): values
    for chip in _ALL for name, values in _VALUES.items()}

CORES = {
    # Cortex-M4 r0p1 by headers, as L476, but without FPU and ETM (RM0461 36.3, RM0453 38.3).
    # Manuals don't have the calibration of SysTick.
    'wl': ('STM32L476', {'features': ['mpu'], 'SYSTICK': {}}),
    # Cortex-M0+ r0p1 with MPU by headers, it is the revision in the core table
    **{f'STM32{chip}': ('STM32F072', {
        'block': 'cm0plus', 'features': ['mpu'], 'SYSTICK': {}}) for chip in _WL5_CM0P}}

CLOCKS = {
    # Wait states depend on HCLK3, which has its own divider (RCC.EXTCFGR.SHDHPRE). HCLK2 of
    # Cortex-M0+ has the same limit as HCLK1 of Cortex-M4.
    f'STM32{chip}': {
        'ref': ref,
        'max': {
            clock: {'RANGE1': 48, 'RANGE2': 16}
            for clock in ('SYSCLK', 'HCLK', 'PCLK1', 'PCLK2')},
        'scales': {
            scale: {'settings': f'PWR.CR1.VOS={scale}'} for scale in ('RANGE1', 'RANGE2')},
        'flash': [
            {'scale': 'RANGE1', 'ACR.LATENCY': [18, 36, 48]},
            {'scale': 'RANGE2', 'ACR.LATENCY': [6, 12, 16]}]}
    for chips, ref in (
        (_WLE, 'RM0461 3.3.4 (table 5), 5.1.4, 6.2, 6.2.9'),
        ((*_WL5_CM4, *_WL5_CM0P), 'RM0453 4.3.4 (table 12), 6.1.4, 7.2, 7.2.9'))
    for chip in chips}

# the same names as in other series with these blocks, manuals have ADC and DAC
HEADER_NAMES = {'wl': {
    'ADC': 'ADC1', 'ADC_COMMON': 'ADC1_COMMON', 'COMP1': 'COMP', 'DAC': 'DAC1'}}

# SUBGHZ_RADIO are requests and the busy signal of the radio, their state is in PWR
IRQ_OWNERS = {
    # RM0461 table 78, RM0453 table 89
    ('wl', 'PVD_PVM'): ('PWR',), ('wl', 'TAMP_STAMP_LSECSS_SSRU'): ('RTC', 'TAMP', 'RCC'),
    ('wl', 'ADC'): ('ADC1',), ('wl', 'DAC'): ('DAC1',), ('wl', 'SUBGHZ_RADIO'): ('PWR',),
    # SEV of Cortex-M0+ is there, too
    ('wl', 'C2SEV_PWR_C2H'): ('PWR',),
    # RM0453 table 90, names which only Cortex-M0+ has. SEV of Cortex-M4 is in the third one.
    ('wl', 'TZIC_ILA'): ('GTZC_TZIC',), ('wl', 'RTC_LSECSS'): ('RTC', 'TAMP', 'RCC'),
    ('wl', 'RCC_FLASH_C1SEV'): ('RCC', 'FLASH'),
    ('wl', 'ADC_COMP_DAC'): ('ADC1', 'COMP', 'DAC1')}

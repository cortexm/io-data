"""Rules of STM32L552 and STM32L562 by RM0438

Both are the same silicon (DEV_ID 0x472), only L562 has AES, PKA and OTFDEC. It is the first
series with TrustZone here, addresses of peripherals are the non-secure ones.
"""

_L5 = ('STM32L552', 'STM32L562')

_TIMER = (
    'ch1', 'ch2', 'ch34', 'updown', 'slave', 'etr', 'trgo', 'dma', 'dma_ch2')
_ADVANCED = (
    'tim_v2_advanced_l5',
    ('ch1', 'ch2', 'ch34', 'ch56', 'updown', 'slave', 'etr', 'trgo', 'dma', 'dma_ch2', 'break',
     'bkf', 'break2', 'sbif', 'or'))
_BREAK_1CH = ('tim_v2_1ch_break_l5', ('ch1', 'dma', 'break', 'or'))
_USART = ('uart', 'sync', 'smartcard')

# no described chip is of this series, so all peripherals are here
_PERIPHERALS = {
    # RM0438 6.9, 7.7, 8.6, 9.8, 10.7, 12.3, 17.6 and 52.11
    'FLASH': ('flash_l5', ()), 'ICACHE': ('icache_v1', ('remap',)), 'PWR': ('pwr_l5', ()),
    'RCC': ('rcc_l5', ()), 'CRS': ('crs_f0_7bit', ()), 'SYSCFG': ('syscfg_l5', ()),
    'EXTI': ('exti_l5', ()), 'DBGMCU': ('dbgmcu_l5', ()),
    # 5.5 to 5.7
    'GTZC_TZSC': ('tzsc_l5', ()), 'GTZC_TZIC': ('tzic_l5', ()),
    'GTZC_MPCBB1': ('mpcbb_v1_l5', ()), 'GTZC_MPCBB2': ('mpcbb_v1_l5_sram2', ()),
    # 11.6
    **{f'GPIO{port}': ('gpio_v2_l5', ('brr', 'lckr', 'afr')) for port in 'ABCDEFGH'},
    # 14.6, 15.6, 18.4, 19.6, 19.7 and 20.7
    'DMA1': ('bdma_v1_l5', ()), 'DMA2': ('bdma_v1_l5', ()), 'DMAMUX1': ('dmamux_g4', ()),
    'CRC': ('crc_v3', ()), 'FMC': ('fmc_l4_l4r', ('cscount',)),
    'OCTOSPI1': ('octospi_v1_l5', ('refresh',)),
    # 21.7, 21.8, 22.7, 24.6, 25.5, 26.7, 26.8 and 27.6
    'ADC1': ('adc_l4_l5', ()), 'ADC2': ('adc_l4_l5', ()), 'ADC12_COMMON': ('adc_common_l4', ()),
    'DAC1': ('dac_l4_l4r', ()), 'VREFBUF': ('vrefbuf_l4', ()), 'COMP': ('comp_l5', ()),
    'OPAMP': ('opamp_l4', ()), 'DFSDM1': ('dfsdm_v1_l5', ()), 'TSC': ('tsc_v1', ()),
    # 28.7 and 30.6
    'RNG': ('rng_v2_h7a3', ()), 'HASH': ('hash_f4', ('sha2',)),
    # 33.4, 34.4, 35.5, 35.6 and 36.4
    'TIM1': _ADVANCED, 'TIM8': _ADVANCED,
    'TIM2': ('tim_v2_32b', (*_TIMER, 'or')), 'TIM3': ('tim_v2', (*_TIMER, 'or')),
    'TIM4': ('tim_v2', _TIMER), 'TIM5': ('tim_v2_32b', _TIMER),
    'TIM6': ('tim_v2_basic', ('trgo', 'dma')), 'TIM7': ('tim_v2_basic', ('trgo', 'dma')),
    'TIM15': (
        'tim_v2_2ch_break_l5', ('ch1', 'ch2', 'slave', 'trgo', 'dma', 'break', 'or')),
    'TIM16': _BREAK_1CH, 'TIM17': _BREAK_1CH,
    # 37.3 and 37.7, only LPTIM1 has the encoder mode
    'LPTIM1': ('lptim_v1_l41x', ('encoder', 'rst', 'or')),
    'LPTIM2': ('lptim_v1_l41x', ('rst', 'or')), 'LPTIM3': ('lptim_v1_l41x', ('rst', 'or')),
    # 39.4, 40.5, 41.6 and 42.6. The header has another position of WWDG.CFR.WDGTB.
    'IWDG': ('iwdg_v2', ()), 'WWDG': ('wwdg_v1', ()), 'RTC': ('rtc_v3_l5', ()),
    'TAMP': ('tamp_v1_l5', ()),
    # 43.9, 44.8 (table 346) and 45.7
    **{f'I2C{number}': ('i2c_v2', ('wakeup', 'smbus')) for number in (1, 2, 3, 4)},
    **{f'USART{number}': ('usart_v3', _USART) for number in (1, 2, 3)},
    'UART4': ('usart_v3', ('uart',)), 'UART5': ('usart_v3', ('uart',)),
    'LPUART1': ('lpuart_v3', ()),
    # 46.6, without I2S
    **{f'SPI{number}': ('spi_v2', ()) for number in (1, 2, 3)},
    # 47.6, PDM is only in SAI1 (tables 370 and 373)
    'SAI1': ('sai_h7_l5', ('pdm',)), 'SAI2': ('sai_h7_l5', ()),
    # 48.9, 49.4, 50.6 and 51.8
    'SDMMC1': ('sdmmc_v2', ()), 'FDCAN1': ('fdcan_v1', ('ckdiv',)),
    'USB': ('usb_v1', ('lpm', 'bcd')), 'UCPD1': ('ucpd_v1_g4', ())}

BLOCKS = {
    **{(chip, name): item for chip in _L5 for name, item in _PERIPHERALS.items()},
    # 29.7, 31.6 and 32.7
    ('STM32L562', 'AES'): ('aes_f4_u0', ()), ('STM32L562', 'PKA'): ('pka_v1', ()),
    ('STM32L562', 'OTFDEC1'): ('otfdec_v1_l5', ()),
    ('STM32L562', 'GTZC_TZSC'): ('tzsc_l5', ('crypto',)),
    ('STM32L562', 'GTZC_TZIC'): ('tzic_l5', ('crypto',))}

# 11.6
_GPIO_RESETS = {
    'GPIOA': {'MODER': 0xABFFFFFF, 'OSPEEDR': 0x0C000000, 'PUPDR': 0x64000000},
    'GPIOB': {'MODER': 0xFFFFFEBF, 'PUPDR': 0x00000100},
    'GPIOH': {'MODER': 0x0000000F, 'SECCFGR': 0x0000000B}}

RESET_VALUES = {
    (chip, name): values for chip in _L5 for name, values in _GPIO_RESETS.items()}

_SIGNALS = {
    **{f'EXTI{number}': number for number in range(16)},
    **{f'DMAMUX1_EVT{number}': 16 + number for number in range(4)},
    'LPTIM1_OUT': 20, 'LPTIM2_OUT': 21, 'LPTIM3_OUT': 22}
_COMPARATORS = {'COMP1_OUT': 1, 'COMP2_OUT': 2, 'COMP1_OR_COMP2': 3}
_ETRSEL = {'OR1': 0, 'COMP1_OUT': 1, 'COMP2_OUT': 2}
# tables 169 and 170
_ADC = {
    'CFGR.EXTSEL': {
        'TIM1_CC1': 0, 'TIM1_CC2': 1, 'TIM1_CC3': 2, 'TIM2_CC2': 3, 'TIM3_TRGO': 4,
        'TIM4_CC4': 5, 'EXTI11': 6, 'TIM8_TRGO': 7, 'TIM8_TRGO2': 8, 'TIM1_TRGO': 9,
        'TIM1_TRGO2': 10, 'TIM2_TRGO': 11, 'TIM4_TRGO': 12, 'TIM6_TRGO': 13, 'TIM15_TRGO': 14,
        'TIM3_CC4': 15},
    'JSQR.JEXTSEL': {
        'TIM1_TRGO': 0, 'TIM1_CC4': 1, 'TIM2_TRGO': 2, 'TIM2_CC1': 3, 'TIM3_CC4': 4,
        'TIM4_TRGO': 5, 'EXTI15': 6, 'TIM8_CC4': 7, 'TIM1_TRGO2': 8, 'TIM8_TRGO': 9,
        'TIM8_TRGO2': 10, 'TIM3_CC3': 11, 'TIM3_TRGO': 12, 'TIM3_CC1': 13, 'TIM6_TRGO': 14,
        'TIM15_TRGO': 15}}
# tables 298 to 300
_LPTIM = {'CFGR.TRIGSEL': {
    'GPIO': 0, 'RTC_ALARMA': 1, 'RTC_ALARMB': 2, 'RTC_TAMP1': 3, 'RTC_TAMP2': 4,
    'RTC_TAMP3': 5, 'COMP1_OUT': 6, 'COMP2_OUT': 7}}

_VALUES = {
    # tables 102 and 103
    'DMAMUX1': {'CxCR.SYNC_ID': _SIGNALS, 'RGxCR.SIG_ID': _SIGNALS},
    'ADC1': _ADC, 'ADC2': _ADC,
    # table 186
    'DAC1': {'CR.TSEL': {
        'SOFTWARE': 0, 'TIM1_TRGO': 1, 'TIM2_TRGO': 2, 'TIM4_TRGO': 3, 'TIM5_TRGO': 4,
        'TIM6_TRGO': 5, 'TIM7_TRGO': 6, 'TIM8_TRGO': 7, 'TIM15_TRGO': 8, 'LPTIM1_OUT': 11,
        'LPTIM2_OUT': 12, 'EXTI9': 13}},
    # table 209, 4 to 8 are only in the HAL driver
    'DFSDM1': {'FLTxCR1.JEXTSEL': {
        'TIM1_TRGO': 0, 'TIM1_TRGO2': 1, 'TIM8_TRGO': 2, 'TIM8_TRGO2': 3, 'TIM3_TRGO': 4,
        'TIM4_TRGO': 5, 'TIM16_CC1': 6, 'TIM6_TRGO': 7, 'TIM7_TRGO': 8, 'EXTI11': 24,
        'EXTI15': 25, 'LPTIM1_OUT': 26}},
    # 33.4.23, 33.4.24, 33.4.28 and 33.4.30
    'TIM1': {
        'OR1.TI1_RMP': {'GPIO': 0, 'COMP1_OUT': 1},
        'OR1.ETR_ADC1_RMP': {'NONE': 0, 'ADC1_AWD1': 1, 'ADC1_AWD2': 2, 'ADC1_AWD3': 3},
        'OR2.ETRSEL': _ETRSEL},
    # it doesn't have ETR_ADC1_RMP, the field is only in the shared block
    'TIM8': {
        'OR1.TI1_RMP': {'GPIO': 0, 'COMP2_OUT': 1}, 'OR1.ETR_ADC1_RMP': {'NONE': 0},
        'OR2.ETRSEL': _ETRSEL},
    # 34.4
    'TIM2': {'OR1.TI4_RMP': {'GPIO': 0, **_COMPARATORS}, 'OR2.ETRSEL': _ETRSEL},
    'TIM3': {
        'OR1.TI1_RMP': {'GPIO': 0, **_COMPARATORS}, 'OR2.ETRSEL': {'GPIO': 0, 'COMP1_OUT': 1}},
    # 35.5 and 35.6
    'TIM15': {'OR1.TI1_RMP': {'GPIO': 0, 'LSE': 1}},
    'TIM16': {'OR1.TI1_RMP': {'GPIO': 0, 'LSI': 1, 'LSE': 2, 'RTC_WKUP': 3}},
    'TIM17': {'OR1.TI1_RMP': {'GPIO': 0, 'MSI': 1, 'HSE_DIV32': 2, 'MCO': 3}},
    'LPTIM1': _LPTIM, 'LPTIM2': _LPTIM, 'LPTIM3': _LPTIM}

VALUES = {
    (chip, name): values for chip in _L5 for name, values in _VALUES.items()}

# Debug components are by RM0438 52.4 to 52.10, there is no MTB. Manual has only the reload
# value of SysTick (16.2). Revision is r0p0 by the macro in headers, r0p1 by its comment and
# r0p2 by references of the manual, so CPUID is a guess.
CORES = {
    'l5': ('STM32L476', {
        'block': 'cm33', 'features': ['fpu', 'mpu', 'sau', 'dsp', 'etm', 'cti'],
        'SCB': {'reset_value': {'CPUID': 0x410FD210}, 'unverified': True},
        'SYSTICK': {'reset_value': {'CALIB': 0x000003E8}}})}

CLOCKS = {
    chip: {
        'ref': f'RM0438 6.3.3 (table 34), 8.2.5, 9.3, {datasheet} table 27',
        'max': {
            clock: {'RANGE0': 110, 'RANGE1': 80, 'RANGE2': 26}
            for clock in ('SYSCLK', 'HCLK', 'PCLK1', 'PCLK2')},
        'scales': {
            scale: {'settings': f'PWR.CR1.VOS={scale}'}
            for scale in ('RANGE0', 'RANGE1', 'RANGE2')},
        'flash': [
            {'scale': 'RANGE0', 'ACR.LATENCY': [20, 40, 60, 80, 100, 110]},
            {'scale': 'RANGE1', 'ACR.LATENCY': [20, 40, 60, 80]},
            {'scale': 'RANGE2', 'ACR.LATENCY': [8, 16, 26]}]}
    for chip, datasheet in zip(_L5, ('DS12737', 'DS12736'))}

HEADER_NAMES = {'l5': {
    'COMP1': 'COMP', 'COMP12_COMMON': 'COMP', 'OPAMP1': 'OPAMP', 'OPAMP12_COMMON': 'OPAMP',
    'FDCAN_CONFIG': 'FDCAN1'}}

IRQ_OWNERS = {
    # lines 16 and 35 to 38 of EXTI, table 112
    ('l5', 'PVD_PVM'): ('EXTI',), ('l5', 'GTZC'): ('GTZC_TZIC',),
    ('l5', 'ADC1_2'): ('ADC1', 'ADC2'), ('l5', 'DAC'): ('DAC1',), ('l5', 'COMP'): ('COMP',),
    ('l5', 'USB_FS'): ('USB',)}

IRQ_NAMES = {'DMAMUX1_S': 'DMAMUX1_OVR_S'}

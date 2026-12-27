"""STM32WB by RM0434 (WB55 and WB35), seen by its application core Cortex-M4 (CPU1)

WB0 and WBA are other series. There are two silicons: DEV_ID 0x495 (WB55, module WB5M, WB50,
WB35 and WB30) and 0x494 (WB15, module WB1M and WB10). The manual is only for WB55 and WB35,
what the others have is by their headers, SVD files, HAL and LL drivers and datasheets. Where
these don't say anything, they have the same as WB55.
"""

_WB55 = ('WB55', 'WB5M')
_WB50 = ('WB50', 'WB30')
_WB15 = ('WB15', 'WB1M')
_WB1X = (*_WB15, 'WB10')
# DEV_ID 0x495
_WB5X = (*_WB55, 'WB35', *_WB50)
_FULL = (*_WB55, 'WB35')
_WB = (*_WB5X, *_WB1X)

_TIM2 = (
    'ch1', 'ch2', 'ch34', 'updown', 'slave', 'ts5', 'occs', 'etr', 'trgo', 'dma',
    'dma_ch2', 'af', 'tisel', 'or')
_TIM1 = (*_TIM2, 'ch56', 'break', 'bkf', 'break2', 'sbif')
_TIM16 = ('ch1', 'dma', 'break', 'af', 'tisel', 'or')
_RCC_WB55 = ('pllsai1', 'hsi48', 'smps', 'r802', 'adc_ahb2')

# instances are by headers, features by the manual
BLOCKS = {
    (f'STM32{chip}', name): (block, features)
    for chips, names in (
        # RM0434 8.4, 9.4, 10.5, 13.6, 17.4, 24.7, 25.7, 26.7, 32.4, 33.5, 35.9, 36.8, 38.6
        # and 41.8
        (_WB, {
            'AES2': ('aes_f4', ('npblb',)), 'CRC': ('crc_v3', ()),
            'DBGMCU': ('dbgmcu_wb', ()), 'DMA1': ('bdma_v1', ()),
            'HSEM': ('hsem_wb', ()), 'I2C1': ('i2c_v2', ('wakeup', 'smbus')),
            'IPCC': ('ipcc_v1', ()), 'IWDG': ('iwdg_v2', ()), 'PKA': ('pka_v1', ()),
            'RNG': ('rng_v1', ('ced',)), 'SPI1': ('spi_v2', ()),
            'USART1': ('usart_v3', ('uart', 'sync', 'smartcard')),
            'WWDG': ('wwdg_v2', ()),
            **{f'GPIO{port}': ('gpio_v2', ('brr', 'lckr', 'afr')) for port in 'ABCEH'}}),
        # 3.10, 19.7, 19.8.2
        (_WB5X, {
            'ADC1': ('adc_l4', ()), 'ADC1_COMMON': ('adc_common_l4_1adc', ()),
            'FLASH': ('flash_wb', ())}),
        # another ADC by the header and DS13258 3.14
        (_WB1X, {
            'ADC1': ('adc_wb15', ()), 'ADC1_COMMON': ('adc_common_wb15', ()),
            'DMAMUX1': ('dmamux_g0_7ch', ()), 'FLASH': ('flash_wb_wb15', ()),
            'SYSCFG': ('syscfg_wb_wb15', ())}),
        # 7.7, 13.3.1 (table 57), 14.6, 18.5, 20.5, 21.6, 39.6 and 40.6
        (_FULL, {
            'AES1': ('aes_f4', ('npblb',)), 'COMP': ('comp_wb', ('comp2',)),
            'CRS': ('crs_f0', ()), 'DMA2': ('bdma_v1', ()), 'DMAMUX1': ('dmamux_wb', ()),
            'I2C3': ('i2c_v2', ('wakeup', 'smbus')), 'LPUART1': ('lpuart_v3', ()),
            'QUADSPI': ('quadspi_v1_wb', ()), 'RCC': ('rcc_wb', _RCC_WB55),
            'SAI1': ('sai_h7_wb', ('pdm',)), 'SYSCFG': ('syscfg_wb', ('usb',)),
            'USB': ('usb_v1', ('lpm', 'bcd')), 'VREFBUF': ('vrefbuf_l4', ()),
            # 27.4, 28.4, 29.4, 30.7 and table 186
            'TIM1': ('tim_v2_advanced_wb', (*_TIM1, 'comp', 'comp2')),
            'TIM2': ('tim_v2_32b_wb', (*_TIM2, 'comp', 'comp2', 'usb')),
            'TIM16': ('tim_v2_1ch_break_wb', (*_TIM16, 'comp', 'comp2')),
            'TIM17': ('tim_v2_1ch_break_wb', (*_TIM16, 'comp', 'comp2')),
            'LPTIM1': ('lptim_v1_wb', ('encoder', 'rst', 'or', 'comp2')),
            'LPTIM2': ('lptim_v1_wb', ('rst', 'or', 'comp2'))}),
        # 5.6, 16.6, 22.6, 23.6 and table 197
        (_WB55, {
            'EXTI': ('exti_wb', ('comp1', 'comp2', 'lcd', 'r802')),
            'GPIOD': ('gpio_v2', ('brr', 'lckr', 'afr')), 'LCD': ('lcd_v1', ('bufen',)),
            'PWR': ('pwr_wb', ('pins', 'pb11', 'usb', 'vos', 'r802', 'smps')),
            'RTC': ('rtc_v2_wb', ('tamp13', 'alarm_type')), 'SPI2': ('spi_v2', ()),
            'TSC': ('tsc_v1_7g', ())}),
        (('WB35',), {
            'EXTI': ('exti_wb', ('comp1', 'comp2', 'r802')),
            'PWR': ('pwr_wb', ('usb', 'vos', 'r802', 'smps')), 'RTC': ('rtc_v2_wb', ())}),
        (_WB50, {
            'DMAMUX1': ('dmamux_g0_7ch', ()), 'EXTI': ('exti_wb', ('r802',)),
            'PWR': ('pwr_wb', ('r802',)), 'RCC': ('rcc_wb', ('hsi48', 'r802', 'adc_ahb2')),
            'SYSCFG': ('syscfg_wb', ()), 'TIM16': ('tim_v2_1ch_break_wb', _TIM16),
            'TIM17': ('tim_v2_1ch_break_wb', _TIM16)}),
        (_WB15, {
            'COMP': ('comp_wb', ()), 'EXTI': ('exti_wb', ('comp1',)),
            'LPTIM1': ('lptim_v1_wb', ('encoder', 'rst', 'or')),
            'LPTIM2': ('lptim_v1_wb', ('rst', 'or')), 'LPUART1': ('lpuart_v3', ()),
            'PWR': ('pwr_wb', ('pb11', 'smps')), 'RCC': ('rcc_wb', ('smps', 'adc_apb2')),
            'TIM1': ('tim_v2_advanced_wb', (*_TIM1, 'comp')),
            'TIM2': ('tim_v2_32b_wb', (*_TIM2, 'comp'))}),
        (('WB10',), {
            'EXTI': ('exti_wb', ()), 'PWR': ('pwr_wb', ('pb11',)),
            'RCC': ('rcc_wb', ('adc_apb2',))}),
        (_WB1X, {'RTC': ('rtc_v2_wb', ()), 'TSC': ('tsc_v1_7g', ())}),
        (_WB50, {'RTC': ('rtc_v2_wb', ())}),
        # without comparators
        ((*_WB50, 'WB10'), {
            'LPTIM1': ('lptim_v1_wb', ('encoder', 'rst')),
            'LPTIM2': ('lptim_v1_wb', ('rst',)), 'TIM1': ('tim_v2_advanced_wb', _TIM1),
            'TIM2': ('tim_v2_32b_wb', _TIM2)}))
    for chip in chips for name, (block, features) in names.items()}


def _numbered(names):
    """Constants {name: number}, _ is a number without a name"""
    return {
        name: number for number, name in enumerate(names.split()) if name != '_'}


def _values(chip):
    """Constants of one MCU: {peripheral: {field: constants}}, by RM0434"""
    comparators = {'WB15': 1, 'WB1M': 1, 'WB10': 0, 'WB50': 0, 'WB30': 0}.get(chip, 2)
    outputs = {
        f'COMP{number}_OUT': number for number in range(1, comparators + 1)}
    gpio = {'GPIO': 0}
    # tables 65 and 66, the LL driver has them the same for all MCUs
    signals = _numbered(' '.join(
        [*(f'EXTI{number}' for number in range(16)), 'DMAMUX1_EVT0', 'DMAMUX1_EVT1',
         'LPTIM1_OUT', 'LPTIM2_OUT']))
    # 27.4.23 and 27.4.27 to 27.4.29. ADC of WB1x has only one watchdog
    watchdogs = 1 if chip in _WB1X else 3
    tim1 = {
        'OR1.ETR_ADC1_RMP': {'NONE': 0} | {
            f'ADC1_AWD{number}': number for number in range(1, watchdogs + 1)},
        'AF1.ETRSEL': {'OR1': 0} | outputs,
        **{f'TISEL.TI{number}SEL': gpio for number in range(1, 5)}}
    # 28.4.22 to 28.4.24
    tim2 = {
        'AF1.ETRSEL': {'OR1': 0} | outputs, 'TISEL.TI1SEL': gpio, 'TISEL.TI2SEL': gpio}
    if comparators:
        tim1['OR1.TI1_RMP'] = gpio | {'COMP1_OUT': 1}
        tim2['OR1.TI4_RMP'] = gpio | outputs | (
            {'COMP1_OR_COMP2': 3} if comparators == 2 else {})
    # tables 187 to 189, tampers 1 and 3 are only in WB55
    tampers = (
        {'RTC_TAMP1': 3, 'RTC_TAMP2': 4, 'RTC_TAMP3': 5} if chip in _WB55
        else {'RTC_TAMP2': 4})
    lptim = {'CFGR.TRIGSEL': gpio | {'RTC_ALARMA': 1, 'RTC_ALARMB': 2} | tampers | {
        name: number + 5 for name, number in outputs.items()}}
    result = {
        'DMAMUX1': {'CxCR.SYNC_ID': signals, 'RGxCR.SIG_ID': signals},
        'TIM1': tim1, 'TIM2': tim2, 'LPTIM1': lptim, 'LPTIM2': lptim}
    if chip in _WB5X:
        # tables 92 and 93, triggers of the other ADC are in its block
        result['ADC1'] = {
            'CFGR.EXTSEL': _numbered(
                'TIM1_CC1 TIM1_CC2 TIM1_CC3 TIM2_CC2 _ _ EXTI11 _ _ TIM1_TRGO TIM1_TRGO2'
                ' TIM2_TRGO'),
            'JSQR.JEXTSEL': _numbered(
                'TIM1_TRGO TIM1_CC4 TIM2_TRGO TIM2_CC1 _ _ EXTI15 _ TIM1_TRGO2')}
        # 29.4.17 and 29.4.20
        for name, inputs in (
                ('TIM16', 'GPIO LSI LSE RTC_WKUP'), ('TIM17', 'GPIO MSI HSE_DIV32 MCO')):
            result[name] = {'OR1.TI1_RMP': _numbered(inputs), 'TISEL.TI1SEL': gpio}
    return result


VALUES = {
    (f'STM32{chip}', name): values
    for chip in _WB for name, values in _values(chip).items()}

RESET_VALUES = {
    # 10.5, all pins are analog, except of the debugger, PB4 and PH3. The manual has pins of
    # WB55 there, ports C, E and H of MCUs with less pins may have other values.
    **{(f'STM32{chip}', f'GPIO{port}'): values
       for chip in _WB
       for port, values in (
           ('A', {'MODER': 0xABFFFFFF, 'OSPEEDR': 0x0C000000, 'PUPDR': 0x64000000}),
           ('B', {'MODER': 0xFFFFFEBF, 'OSPEEDR': 0x000000C0, 'PUPDR': 0x00000100}),
           ('C', {'MODER': 0xFFFFFFFF}), ('D', {'MODER': 0xFFFFFFFF}),
           ('E', {'MODER': 0x000003FF}), ('H', {'MODER': 0x000000CF}))
       if port != 'D' or chip in _WB55},
    # DEV_ID is only by STM32_open_pin_data, reserved bits 15:12 are a guess by WB55
    **{(f'STM32{chip}', 'DBGMCU'): {'IDCODE': 0x6494} for chip in _WB1X}}

# r0p1 by headers, as L476. RM0434 doesn't have the calibration of SysTick, only that its
# external clock exists (HCLK1 / 8): TENMS is 0 (not known), SKEW and NOREF are as in L476.
_CORE = {'SYSTICK': {'reset_value': {'CALIB': 0x40000000}, 'unverified': True}}
CORES = {
    'wb': ('STM32L476', {'features': ['fpu', 'mpu'], **_CORE}),
    # ETM is only in WB55 by RM0434 41.1, WB5M has the same silicon
    **{chip: ('STM32L476', _CORE) for chip in _WB55}}

_CLOCKS = ('SYSCLK', 'HCLK', 'PCLK1', 'PCLK2')
CLOCKS = {
    # HCLK is HCLK1 of CPU1, wait states depend on HCLK4, which has an own divider
    **{f'STM32{chip}': {
        'ref': 'RM0434 3.3.4 (table 4), 5.1.6, 6.2',
        'max': {clock: {'RANGE1': 64, 'RANGE2': 16} for clock in _CLOCKS},
        'scales': {
            scale: {'settings': f'PWR.CR1.VOS={scale}'} for scale in ('RANGE1', 'RANGE2')},
        'flash': [
            {'scale': 'RANGE1', 'ACR.LATENCY': [18, 36, 54, 64]},
            {'scale': 'RANGE2', 'ACR.LATENCY': [6, 12, 16]}]}
       for chip in _FULL},
    # there is no VOS in headers
    **{f'STM32{chip}': {
        'ref': ref, 'max': {clock: 64 for clock in _CLOCKS},
        'flash': [{'ACR.LATENCY': [18, 36, 54, 64]}]}
       for chip, ref in (
           *((chip, 'stm32wbxx_ll_utils.c') for chip in (*_WB50, 'WB1M')),
           ('WB15', 'DS13258 table 21, stm32wbxx_ll_utils.c'),
           ('WB10', 'DS13259, stm32wbxx_ll_utils.c'))}}

# RM0434 15.4 (table 72), tampers are in RTC
IRQ_OWNERS = {('wb', 'TAMP_STAMP_LSECSS'): ('RTC', 'RCC')}

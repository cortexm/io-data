"""STM32F1 by RM0008 (F101, F102, F103, F105 and F107) and RM0041 (F100)

The manuals divide it to densities: low (x6), medium (xB), high (xE), XL (xG), and
connectivity line (F105 and F107).
"""

_F100 = ('F100xB', 'F100xE')
_F101 = ('F101x6', 'F101xB', 'F101xE', 'F101xG')
_F102 = ('F102x6', 'F102xB')
_F103 = ('F103x6', 'F103xB', 'F103xE', 'F103xG')
_F105 = ('F105', 'F107')
_RM0008 = (*_F101, *_F102, *_F103, *_F105)
_F1 = (*_F100, *_RM0008)
_HIGH = ('F101xE', 'F101xG', 'F103xE', 'F103xG')

_FULL = ('ch1', 'ch2', 'ch34', 'updown', 'slave', 'etr', 'trgo', 'dma', 'dma_ch2')

# instances are by headers, features by the manuals
BLOCKS = {
    (f'STM32{chip}', name): (block, features)
    for chips, names in (
        # RM0008 4.4, 5.4, 9.2, 13.4, 19.4, 20.6 and 31.16.3, RM0041 3.4, 4.4, 7.2, 9.4,
        # 18.4, 19.6 and 25.15
        (_F1, {
            'CRC': ('crc_v1', ()), 'DBGMCU': ('dbgmcu_f1', ()), 'DMA1': ('bdma_v1', ()),
            'DMA2': ('bdma_v1_5ch', ()), 'IWDG': ('iwdg_v1', ()), 'PWR': ('pwr_f1', ()),
            'WWDG': ('wwdg_v1', ()),
            **{f'GPIO{port}': ('gpio_v1', ()) for port in 'ABCDEFG'}}),
        # RM0041 5.4, 6.3, 7.4 and 8.3
        (_F100, {
            'EXTI': ('exti_f1', ()), 'FLASH': ('flash_f1_f100', ()),
            'RCC': ('rcc_f1_f100', ())}),
        (('F100xB',), {'AFIO': ('afio_f1', ('mapr2', 'tim_dma')), 'BKP': ('bkp_v1', ())}),
        # 20 data registers by the manual, the header has 42 of them
        (('F100xE',), {
            'AFIO': ('afio_f1', ('mapr2', 'tim_dma', 'misc')), 'BKP': ('bkp_v1_20dr', ())}),
        # RM0008 6.4, 7.3, 9.4 and 10.3
        ((*_F101, *_F102, *_F103), {
            'EXTI': ('exti_f1', ('line18',)), 'RCC': ('rcc_f1', ())}),
        (_RM0008, {'FLASH': ('flash_f1', ())}),
        (('F101x6', 'F101xB', *_F102, 'F103x6', 'F103xB'), {
            'AFIO': ('afio_f1', ()), 'BKP': ('bkp_v1', ())}),
        (_HIGH, {'BKP': ('bkp_v1', ('dr42',))}),
        (('F101xE', 'F101xG'), {'AFIO': ('afio_f1', ('mapr2',))}),
        (('F103xE', 'F103xG'), {'AFIO': ('afio_f1', ('mapr2', 'adc_etrg'))}),
        (('F101xG', 'F103xG'), {'FLASH': ('flash_f1', ('bank2',))}),
        # RM0008 8.3
        (_F105, {
            'AFIO': ('afio_f1', ('spi3_remap',)), 'BKP': ('bkp_v1', ('dr42',)),
            'EXTI': ('exti_f1', ('line18', 'line19')), 'RCC': ('rcc_f1_f105', ())}),
        (_F1, {
            'I2C1': ('i2c_v1', ()), 'I2C2': ('i2c_v1', ()), 'RTC': ('rtc_v1', ()),
            'SPI1': ('spi_v1_f1', ()),
            # RM0008 14.4, RM0041 12.4
            'TIM1': ('tim_v1_advanced', (*_FULL, 'break')),
            # RM0008 17.4, RM0041 16.4
            'TIM6': ('tim_v1_basic', ('trgo', 'dma')),
            'TIM7': ('tim_v1_basic', ('trgo', 'dma'))}),
        (_RM0008, {
            # RM0008 15.4
            **{f'TIM{number}': ('tim_v1_f1', _FULL) for number in (2, 3, 4, 5)},
            # RM0008 27.6 and table 197
            **{f'USART{number}': ('usart_v1_f1', ('sync', 'smartcard', 'flow'))
               for number in (1, 2, 3)},
            'UART4': ('usart_v1_f1', ()), 'UART5': ('usart_v1_f1', ())}),
        (_F100, {
            'ADC1': ('adc_f1', ('tsvref',)), 'CEC': ('cec_v1', ()),
            'DAC': ('dac_v1', ()), 'SPI2': ('spi_v1_f1', ()), 'SPI3': ('spi_v1_f1', ()),
            # OCCS only in RM0041 13.4.3
            **{f'TIM{number}': ('tim_v1_f1', (*_FULL, 'occs')) for number in (2, 3, 4, 5)},
            'TIM12': ('tim_v1_2ch_f1', ('ch1', 'ch2', 'slave', 'trgo')),
            'TIM13': ('tim_v1_1ch', ('ch1',)), 'TIM14': ('tim_v1_1ch', ('ch1',)),
            'TIM15': ('tim_v1_2ch_break', (
                'ch1', 'ch2', 'slave', 'trgo', 'dma', 'dma_ch2', 'break')),
            'TIM16': ('tim_v1_1ch_break_f1', ('ch1', 'dma', 'break')),
            'TIM17': ('tim_v1_1ch_break_f1', ('ch1', 'dma', 'break')),
            # RM0041 23.6 and table 133
            **{f'USART{number}': ('usart_v1', ('sync', 'smartcard', 'flow'))
               for number in (1, 2, 3)},
            'UART4': ('usart_v1', ()), 'UART5': ('usart_v1', ())}),
        # RM0041 20.5.6, only SRAM and NOR
        (('F100xE',), {'FSMC': ('fsmc_l1', ())}),
        # RM0008 25.4, also IS_I2S_ALL_INSTANCE in headers
        ((*_HIGH, *_F105), {
            'DAC': ('dac_v1_f1', ()), 'SPI2': ('spi_v1_f1', ('i2s',)),
            'SPI3': ('spi_v1_f1', ('i2s',))}),
        (('F101xB', 'F102xB', 'F103xB'), {'SPI2': ('spi_v1_f1', ())}),
        ((*_F101, *_F102), {'ADC1': ('adc_f1', ('tsvref',))}),
        ((*_F103, *_F105), {
            'ADC1': ('adc_f1', ('dual', 'tsvref')), 'ADC2': ('adc_f1', ())}),
        ((*_F102, *_F103), {'USB': ('usb_v1', ())}),
        (_F103, {'CAN1': ('can_v1', ())}),
        (_HIGH, {'FSMC': ('fsmc_f4', ())}),
        (('F103xE', 'F103xG'), {
            'ADC3': ('adc_f1', ()), 'SDIO': ('sdio_v1', ()),
            'TIM8': ('tim_v1_advanced', (*_FULL, 'break'))}),
        # RM0008 16.4 and 16.5
        (('F101xG', 'F103xG'), {
            'TIM9': ('tim_v1_2ch_f1', ('ch1', 'ch2', 'slave')),
            'TIM12': ('tim_v1_2ch_f1', ('ch1', 'ch2', 'slave')),
            **{f'TIM{number}': ('tim_v1_1ch', ('ch1',)) for number in (10, 11, 13, 14)}}),
        # RM0008 24.9 and 28.16
        (_F105, {
            'CAN1': ('can_v1_28f', ('filters',)), 'CAN2': ('can_v1_28f', ()),
            'OTG_FS': ('otg_fs_f1', ())}),
        (('F107',), {'ETH': ('eth_v1_f1', ())}))
    for chip in chips for name, (block, features) in names.items()}

_NO_TIM1 = (*_F101, *_F102)
_NO_TIM4 = ('F101x6', 'F102x6', 'F103x6')


def _adc_values(chip):
    """RM0008 11.12.3, tables 67 to 70, and RM0041 10.11.3, tables 59 and 60

    One table is for all MCUs in the manuals, timers which the MCU doesn't have are left
    out.
    """
    with_tim8 = chip in ('F103xE', 'F103xG')
    regular = {
        'TIM1_CC1': 0, 'TIM1_CC2': 1, 'TIM1_CC3': 2, 'TIM2_CC2': 3, 'TIM3_TRGO': 4,
        'TIM4_CC4': 5}
    injected = {
        'TIM1_TRGO': 0, 'TIM1_CC4': 1, 'TIM2_TRGO': 2, 'TIM2_CC1': 3, 'TIM3_CC4': 4,
        'TIM4_TRGO': 5}
    missing = (
        *(['TIM1'] if chip in _NO_TIM1 else []), *(['TIM4'] if chip in _NO_TIM4 else []))
    result = {
        field: {
            name: value for name, value in values.items()
            if name.partition('_')[0] not in missing}
        for field, values in (('CR2.EXTSEL', regular), ('CR2.JEXTSEL', injected))}
    result['CR2.EXTSEL'] |= {
        'EXTI11_TIM8_TRGO': {
            'value': 6, 'description': 'TIM8_TRGO by AFIO.MAPR.ADCx_ETRGREG_REMAP'},
        'SOFTWARE': 7} if with_tim8 else {'EXTI11': 6, 'SOFTWARE': 7}
    result['CR2.JEXTSEL'] |= {
        'EXTI15_TIM8_CC4': {
            'value': 6, 'description': 'TIM8_CC4 by AFIO.MAPR.ADCx_ETRGINJ_REMAP'},
        'SOFTWARE': 7} if with_tim8 else {'EXTI15': 6, 'SOFTWARE': 7}
    return result


def _dac_values(chip):
    """RM0008 12.5.1 (table 74) and RM0041 11.5.1 (table 64)"""
    second = {'TIM8_TRGO': 1} if chip in ('F103xE', 'F103xG') else {'TIM3_TRGO': 1}
    fourth = {
        'F100xB': {'TIM15_TRGO': 3},
        'F100xE': {'TIM5_TIM15_TRGO': {
            'value': 3, 'description': 'TIM15 by AFIO.MAPR2.MISC_REMAP'}},
    }.get(chip, {'TIM5_TRGO': 3})
    return {'CR.TSEL': {
        'TIM6_TRGO': 0, **({} if chip in ('F101xE', 'F101xG') else second),
        'TIM7_TRGO': 2, **fourth, 'TIM2_TRGO': 4, 'TIM4_TRGO': 5, 'EXTI9': 6,
        'SOFTWARE': 7}}


VALUES = {
    **{(f'STM32{chip}', name): _adc_values(chip)
       for chips, name in ((_F1, 'ADC1'), ((*_F103, *_F105), 'ADC2')) for chip in chips},
    # RM0008 tables 69 and 70
    **{(f'STM32{chip}', 'ADC3'): {
        'CR2.EXTSEL': {
            'TIM3_CC1': 0, 'TIM2_CC3': 1, 'TIM1_CC3': 2, 'TIM8_CC1': 3, 'TIM8_TRGO': 4,
            'TIM5_CC1': 5, 'TIM5_CC3': 6, 'SOFTWARE': 7},
        'CR2.JEXTSEL': {
            'TIM1_TRGO': 0, 'TIM1_CC4': 1, 'TIM4_CC3': 2, 'TIM8_CC2': 3, 'TIM8_CC4': 4,
            'TIM5_TRGO': 5, 'TIM5_CC4': 6, 'SOFTWARE': 7}}
       for chip in ('F103xE', 'F103xG')},
    **{(f'STM32{chip}', 'DAC'): _dac_values(chip)
       for chip in (*_F100, *_HIGH, *_F105)}}

# RM0008 31.6.1 and RM0041 25.6.1, STM32_open_pin_data has the same ones
RESET_VALUES = {
    (f'STM32{chip}', 'DBGMCU'): {'IDCODE': value}
    for chips, value in (
        (('F101x6', 'F102x6', 'F103x6'), 0x412), (('F101xE', 'F103xE'), 0x414),
        (('F101xG', 'F103xG'), 0x430), (_F105, 0x418), (('F100xB',), 0x420),
        (('F100xE',), 0x428))
    for chip in chips}

CORES = {
    # r1p1 by RM0008 31.2 and RM0041 25.2, headers have r2p0. CPUID is made of it by
    # DDI0403E B3.2.3. 9000 by RM0008 10.1.1 and RM0041 8.1.1, bits SKEW and NOREF are as
    # in L1. Only xG has MPU, by headers.
    'f1': ('STM32L152xE', {
        'SCB': {'reset_value': {'CPUID': 0x411FC231}},
        'SYSTICK': {'reset_value': {'CALIB': 0x00002328}}})}

CLOCKS = {
    # there are no wait states
    **{f'STM32{chip}': {
        'ref': 'RM0041 2.3.3, 6.2, DocID16455 table 8, DS5944 table 9',
        'max': {'SYSCLK': 24, 'HCLK': 24, 'PCLK1': 24, 'PCLK2': 24}}
       for chip in _F100},
    # the datasheet isn't available, buses can't be faster than HCLK
    **{f'STM32{chip}': {
        'ref': 'STM32_open_pin_data, RM0008 3.3.3',
        'max': {'SYSCLK': 36, 'HCLK': 36, 'PCLK1': 36, 'PCLK2': 36},
        'flash': [{'ACR.LATENCY': [24, 36]}]}
       for chip in _F101},
    # RM0008 7.2 has 36 MHz of PCLK1 for all MCUs, so the limit of F102 isn't known
    **{f'STM32{chip}': {
        'ref': 'STM32_open_pin_data, RM0008 3.3.3',
        'max': {'SYSCLK': 48, 'HCLK': 48, 'PCLK2': 48},
        'flash': [{'ACR.LATENCY': [24, 48]}]}
       for chip in _F102},
    **{f'STM32{chip}': {
        'ref': 'RM0008 3.3.3, 7.2, 8.2',
        'max': {'SYSCLK': 72, 'HCLK': 72, 'PCLK1': 36, 'PCLK2': 72},
        'flash': [{'ACR.LATENCY': [24, 48, 72]}]}
       for chip in (*_F103, *_F105)}}

HEADER_NAMES = {'f1': {'DAC': 'DAC', 'DAC1': 'DAC', 'USB_OTG_FS': 'OTG_FS'}}
# SVD files have names of other series
IRQ_OWNERS = {
    ('f1', 'TAMPER'): ('BKP',), ('f1', 'RTC'): ('RTC',),
    ('f1', 'ADC1_2'): ('ADC1', 'ADC2')}
# RM0041 8.1.2 (table 50)
IRQS = {('STM32F100xE', 'FSMC'): {'FSMC': 48}}

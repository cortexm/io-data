"""Rules of STM32U5 by RM0456

There are four silicons: U535 and U545 (DEV_ID 0x455), U575 and U585 (0x482), U59x and U5Ax
(0x481), U5Fx and U5Gx (0x476). Addresses of peripherals are the non-secure ones, as in L5.
Which MCU has AES, SAES, PKA and OTFDEC is only by headers and datasheets, tables 4 and 6 of the
manual have them in all.
"""

_SMALL = ('35', '45')
_MID = ('75', '85')
_BIG = ('95', '99', 'A5', 'A9')
_NEWEST = ('F7', 'F9', 'G7', 'G9')
_U5 = (*_SMALL, *_MID, *_BIG, *_NEWEST)
_CRYPTO = ('45', '85', 'A5', 'A9', 'G7', 'G9')
_LTDC = ('99', 'A9', *_NEWEST)
_DSI = ('99', 'A9', 'F9', 'G9')


def _of_silicon(line, small, mid, big, newest=None):
    """What is right for the silicon of a line, the last two are often the same"""
    if line in _SMALL:
        return small
    if line in _MID:
        return mid
    return big if line in _BIG or newest is None else newest


def _timers(line):
    """RM0456 54.6, 55.5 (table 556), 56.7, 56.8 and 57.4"""
    comp = ('comp1',) if line in _SMALL else ('comp1', 'comp2')
    general = (
        'ch1', 'ch2', 'ch34', 'updown', 'slave', 'etr', 'trgo', 'dma', 'dma_ch2', 'occs', *comp)
    advanced = 'tim_v3_advanced_u5', (*general, 'ch56', 'break', 'break2', 'sbif', 'mdf')
    one_channel = 'tim_v3_1ch_break_u5', ('ch1', 'dma', 'break', 'occs', *comp)
    return {
        'TIM1': advanced, 'TIM8': advanced,
        **{f'TIM{number}': ('tim_v3_32b_u5', general) for number in (2, 3, 4, 5)},
        **{f'TIM{number}': ('tim_v3_basic_g4', ('trgo', 'dma')) for number in (6, 7)},
        'TIM15': (
            'tim_v3_2ch_break_u5',
            ('ch1', 'ch2', 'slave', 'trgo', 'dma', 'break', 'occs', *comp)),
        'TIM16': one_channel, 'TIM17': one_channel}


def _communication(line):
    """Peripherals for communication, MCU without some of them has no rule in use"""
    usart = 'usart_v3_u5', ('uart', 'sync', 'smartcard')
    uart = 'usart_v3_u5', ('uart',)
    return {
        # 65.9, 66.8 (tables 673 and 674), 67.7 and 68.8 (table 696)
        **{f'I2C{number}': ('i2c_v2_u5', ('wakeup', 'smbus', 'autocr'))
           for number in range(1, 7)},
        'USART1': usart, 'USART2': usart, 'USART3': usart, 'UART4': uart, 'UART5': uart,
        'USART6': usart, 'LPUART1': ('lpuart_v3_u5', ()),
        'SPI1': ('spi_v4', ('autocr',)), 'SPI2': ('spi_v4', ('autocr',)),
        'SPI3': ('spi_v4_limited', ('autocr',)),
        # 69.6, 70.4, 71.6, 72.15, 73.14 and 74.8
        'SAI1': ('sai_h7_h7a3', ('pdm',)), 'SAI2': ('sai_h7_h7a3', ()),
        'FDCAN1': ('fdcan_v1', ('ckdiv',)), 'USB': ('usb_v2_u5', ()),
        'OTG_FS': ('otg_fs_f7', ('bcd',)), 'OTG_HS': ('otg_hs_u5', ()),
        'UCPD1': ('ucpd_v1_u5', ()),
        # 28.7, 29.5 (table 249), 30.7, 27.7, 31.10 and 32.5
        'OCTOSPI1': ('octospi_v1', ('refresh', 'maxtran')),
        'OCTOSPI2': ('octospi_v1', ('refresh', 'maxtran')),
        'OCTOSPIM': ('octospim_v1', ('mux',)), 'HSPI1': ('hspi_v1', ()),
        'FMC': ('fmc_l4_u5', ()), 'SDMMC1': ('sdmmc_v3', ()), 'SDMMC2': ('sdmmc_v3', ()),
        **{f'DLYB_{name}': ('dlyb_v1', ())
           for name in ('SDMMC1', 'SDMMC2', 'OCTOSPI1', 'OCTOSPI2')}}


def _analog(line):
    """RM0456 33 to 40 and 47"""
    return {
        # 33.6, 33.7, 34.7 and 35.7
        'ADC1': ('adc_h7_u5', ()), 'ADC2': ('adc_h7_u5', ()),
        'ADC12_COMMON': ('adc_common_h7_u5', _of_silicon(line, (), (), ('dual',))),
        'ADC4': ('adc_g0_u5', ()), 'DAC1': ('dac_g4_u5', ('autocr',)),
        # 36.5, 37.7 (tables 353 to 359) and 38.5
        'VREFBUF': ('vrefbuf_u5', ()),
        'COMP': ('comp_g0_u5', _of_silicon(line, ('inp6',), ('comp2',), ('comp2',))),
        'OPAMP': (_of_silicon(line, 'opamp_l4_u5_1amp', 'opamp_l4_u5', 'opamp_l4_u5'), ()),
        # 39.8 (table 367), 40.8 and 47.6
        'MDF1': (_of_silicon(line, 'mdf_v1_2flt', 'mdf_v1', 'mdf_v1'), ()),
        'ADF1': ('adf_v1', ()), 'TSC': (_of_silicon(line, 'tsc_v1_7g', 'tsc_v1', 'tsc_v1'), ())}


def _system(line):
    """Memories, clocks, DMA, TrustZone and other parts of the system"""
    return {
        # 5.6 to 5.11, MPCBB has a register for each 16 KB of its memory
        'GTZC1_TZSC': ('tzsc_u5', _of_silicon(line, (), ('fmc',), ('fmc', 'hspi'))),
        'GTZC1_TZIC': ('tzic_u5', ()),
        'GTZC1_MPCBB1': (
            _of_silicon(line, 'mpcbb_v1_12sb', 'mpcbb_v1_12sb', 'mpcbb_v1_48sb'), ('priv',)),
        'GTZC1_MPCBB2': ('mpcbb_v1_4sb', ('priv',)),
        'GTZC1_MPCBB3': (
            _of_silicon(line, None, 'mpcbb_v1', 'mpcbb_v1_52sb'), ('priv',)),
        'GTZC1_MPCBB5': ('mpcbb_v1_52sb', ('priv',)), 'GTZC1_MPCBB6': ('mpcbb_v1', ('priv',)),
        'GTZC2_TZSC': ('tzsc_u5_gtzc2', ()), 'GTZC2_TZIC': ('tzic_u5_gtzc2', ()),
        'GTZC2_MPCBB4': ('mpcbb_v1_1sb', ('priv',)),
        # 6.6, 7.9, 8.7, 9.7, 10.10, 11.8 and 12.7. CRS of the newer ones has no USB as its
        # source
        'RAMCFG': (_of_silicon(
            line, 'ramcfg_v1_u535', 'ramcfg_v1_u575', 'ramcfg_v1_u59x', 'ramcfg_v1'), ()),
        'FLASH': ('flash_u5', ()), 'ICACHE': ('icache_v1', ('remap',)),
        'DCACHE1': ('dcache_v1', ()), 'DCACHE2': ('dcache_v1', ()),
        'PWR': ('pwr_u5', _of_silicon(
            line, (), ('pins', 'ucpd'), ('pins', 'pins_j', 'ucpd', 'sram5'),
            ('pins', 'pins_j', 'ucpd', 'sram5', 'sram6'))),
        'RCC': ('rcc_u5', ()),
        'CRS': (_of_silicon(line, 'crs_f0_7bit', 'crs_f0_7bit', 'crs_h7_u59x'), ()),
        # 13.4, 14.4, 15.3, 17.8, 18.8, 23.6, 24.4 and 75.12.4
        **{f'GPIO{port}': ('gpio_v2_u5', ('brr', 'lckr', 'afr')) for port in 'ABCDEFGHIJ'},
        'LPGPIO1': ('lpgpio_v1', ()),
        'SYSCFG': ('syscfg_u5', _of_silicon(line, (), (), ('otg_hs',))),
        'GPDMA1': ('gpdma_v1', ()), 'LPDMA1': ('lpdma_v1', ()),
        'EXTI': ('exti_u5', _of_silicon(line, ('iwdg',), ('comp2',), ('comp2', 'iwdg'))),
        'CRC': ('crc_v3', ()), 'DBGMCU': ('dbgmcu_u5', ()),
        # 58.7 (tables 599 and 606), 61.7, 62.6, 63.6 and 64.7
        'LPTIM1': ('lptim_v2_u5', ('encoder',)), 'LPTIM2': ('lptim_v2_u5', ('encoder',)),
        'LPTIM3': ('lptim_v2_u5', ()), 'LPTIM4': ('lptim_v2_basic_u5', ()),
        'IWDG': ('iwdg_v3_u5', ()), 'WWDG': ('wwdg_v2', ()), 'RTC': ('rtc_v3_u5', ()),
        'TAMP': ('tamp_v1_u5', ())}


def _computing(line):
    """Graphics, cryptography and mathematics"""
    return {
        # 19.5 and 20.5, 21.6 (table 183), 41.5, 42.5, 43.7, 44.15 to 44.18, 46.5 and 59.5
        'DMA2D': (_of_silicon(
            line, None, 'dma2d_h7_l4r', 'dma2d_h7_l4r', 'dma2d_h7'), ()),
        'GFXMMU': (
            _of_silicon(line, None, None, 'gfxmmu_v1_u5'),
            _of_silicon(line, (), (), ('cache',), ('address_cache',))),
        'DCMI': ('dcmi_v1', ('subsampling',)), 'PSSI': ('pssi_v1', ()),
        'LTDC': ('ltdc_v1', ()), 'DSI': ('dsi_f4_u5', ()), 'JPEG': ('jpeg_v1_u5', ()),
        'GFXTIM': ('gfxtim_v1', ()),
        # table 6, the manual has no registers of it
        'GPU2D': ('gpu2d_v1', ()),
        # 25.4, 26.4, 48.7, 49.7, 50.7, 51.6, 52.6 and 53.7
        'CORDIC': ('cordic_v1', ()), 'FMAC': ('fmac_v1', ()), 'RNG': ('rng_v2_u5', ()),
        'AES': ('aes_f4_u5', ()), 'SAES': ('saes_v1', ()), 'HASH': ('hash_f4_u5', ()),
        'OTFDEC1': ('otfdec_v1_l5', ()), 'OTFDEC2': ('otfdec_v1_l5', ()),
        'PKA': ('pka_v1_u5', ())}


# no described chip is of this series, so all peripherals are here. Which of them an MCU has is
# by its header.
BLOCKS = {
    (f'STM32U5{line}', name): item for line in _U5
    for part in (_timers, _communication, _analog, _system, _computing)
    for name, item in part(line).items() if item[0]}

# Table 6. Headers have the common part of ADC only from its CCR in MCUs with one ADC, and GPU2D
# has no type there.
BASES = {
    **{(f'STM32U5{line}', 'ADC12_COMMON'): 0x42028300 for line in (*_SMALL, *_MID)},
    **{(f'STM32U5{line}', 'GPU2D'): 0x4002F000 for line in _LTDC}}


def _gpio_resets(line):
    """RM0456 13.4"""
    return {
        'GPIOA': {'MODER': 0xABFFFFFF, 'OSPEEDR': 0x0C000000, 'PUPDR': 0x64000000},
        'GPIOB': {'MODER': 0xFFFFFEBF, 'OSPEEDR': 0x000000C0, 'PUPDR': 0x00000100},
        **{f'GPIO{port}': {'MODER': 0xFFFFFFFF} for port in 'CDEFGHI'},
        'GPIOJ': {'MODER': 0x00FFFFFF, 'SECCFGR': 0x00000FFF},
        **_of_silicon(line, {
            'GPIOG': {'MODER': 0xFFFFFFF0, 'SECCFGR': 0x0000FFFC},
            'GPIOH': {'MODER': 0x000000CF, 'SECCFGR': 0x0000000B}}, {
            'GPIOI': {'MODER': 0x0000FFFF, 'SECCFGR': 0x000000FF}}, {})}


def _resets(line):
    """What the block has different, RCC has the values of U5Fx and U5Gx"""
    syscfg = {'CFGR1': 0x10000000, 'CCCSR': 0x0000002A, 'CCCR': 0x00787878}
    return {
        **_gpio_resets(line),
        # 11.8
        'RCC': _of_silicon(line, {
            'CFGR2': 0, 'AHB1ENR': 0xD0000100, 'AHB2ENR1': 0x40000000, 'AHB2ENR2': 0}, {
            'CFGR2': 0, 'AHB1ENR': 0xD0000100, 'AHB2ENR2': 0}, {'AHB2ENR2': 0x80000000}, {}),
        # 15.3
        'SYSCFG': _of_silicon(
            line, {}, {}, syscfg, syscfg | {'OTGHSPHYTUNER2': 0x81CD06B2}),
        # 72.15
        'OTG_FS': {'CID': 0x00003000}}


RESET_VALUES = {
    **{(f'STM32U5{line}', name): values
       for line in _U5 for name, values in _resets(line).items() if values},
    # 75.12.4, reserved bits 15:12 are 6
    **{(f'STM32U5{line}', 'DBGMCU'): {
        'IDCODE': _of_silicon(line, 0x6455, 0x6482, 0x6481, 0x6476)}
       for line in _U5}}


def _numbered(first, names):
    """Sources with consecutive numbers"""
    return {name: first + index for index, name in enumerate(names)}


def _autonomous(dma, exti, lptim):
    """Triggers of the autonomous mode, tables 657, 658, 677, 689, 699 and 700"""
    return {'AUTOCR.TRIGSEL': {
        **_numbered(0, [f'{dma}_CH{number}_TC' for number in range(4)]),
        f'EXTI{exti[0]}': 4, f'EXTI{exti[1]}': 5, 'LPTIM1_CH1': 6, f'LPTIM{lptim}_CH1': 7,
        'COMP1_OUT': 8, 'COMP2_OUT': 9, 'RTC_ALARMA': 10, 'RTC_WKUP': 11}}


_COMP = {'GPIO': 0, 'COMP1_OUT': 1, 'COMP2_OUT': 2}
_ALARMS = {'GPIO': 0, 'RTC_ALARMA': 1, 'RTC_ALARMB': 2}
# tables 604 to 610
_LPTIM_VALUES = {
    'LPTIM1': {
        'CFGR.TRIGSEL': {
            **_ALARMS, 'RTC_TAMP1': 3, 'RTC_TAMP2': 4, 'LPDMA1_CH2_TC': 5, 'COMP1_OUT': 6,
            'COMP2_OUT': 7},
        'CFGR2.IN1SEL': {'GPIO': 0, 'COMP1_OUT': 1},
        'CFGR2.IN2SEL': {'GPIO': 0, 'COMP2_OUT': 1},
        'CFGR2.IC1SEL': _COMP, 'CFGR2.IC2SEL': {'GPIO': 0, 'LSI': 1, 'LSE': 2}},
    'LPTIM2': {
        'CFGR.TRIGSEL': {
            **_ALARMS, 'RTC_TAMP1': 3, 'GPDMA1_CH0_TC': 4, 'GPDMA1_CH4_TC': 5, 'COMP1_OUT': 6,
            'COMP2_OUT': 7},
        'CFGR2.IN1SEL': {'GPIO': 0, 'COMP1_OUT': 1},
        'CFGR2.IN2SEL': {'GPIO': 0, 'COMP2_OUT': 1},
        'CFGR2.IC1SEL': _COMP,
        'CFGR2.IC2SEL': {'GPIO': 0, 'HSI_DIV256': 1, 'MSIS_DIV1024': 2, 'MSIS_DIV4': 3}},
    'LPTIM3': {
        'CFGR.TRIGSEL': {
            **_ALARMS, 'RTC_TAMP1': 3, 'LPDMA1_CH1_TC': 4, 'RTC_TAMP3': 5, 'COMP1_OUT': 6,
            'COMP2_OUT': 7},
        'CFGR2.IN1SEL': {'GPIO': 0, 'COMP1_OUT': 1}, 'CFGR2.IC1SEL': _COMP,
        'CFGR2.IC2SEL': {'GPIO': 0}},
    'LPTIM4': {
        'CFGR.TRIGSEL': {
            **_ALARMS, 'LPDMA1_CH0_TC': 3, 'RTC_TAMP2': 4, 'RTC_TAMP3': 5, 'COMP1_OUT': 6,
            'COMP2_OUT': 7},
        'CFGR2.IN1SEL': {'GPIO': 0, 'COMP1_OUT': 1}}}

_CLOCKS_OF_ETR = {**_COMP, 'MSIK': 3, 'HSI': 4, 'MSIS': 5}
_ADC1_AWD = {f'ADC1_AWD{number}': 7 + number for number in (1, 2, 3)}
_ADC4_AWD = {f'ADC4_AWD{number}': 10 + number for number in (1, 2, 3)}


def _timer_values(line):
    """RM0456 tables 534 to 540, 559 to 565, 578 and 579

    TI2SEL to TI4SEL which aren't here have only the pin.
    """
    is_bigger = line in (*_BIG, *_NEWEST)
    # U59x and newer ones have also signals of the camera and of the display
    video = {
        'DCMI_VSYNC': 6, 'LTDC_VSYNC': 7, 'DSI_TE': 10, 'DCMI_HSYNC': 14,
        'LTDC_HSYNC': 15} if is_bigger else {}
    advanced = {
        'TISEL.TI1SEL': _COMP,
        'AF1.ETRSEL': {
            **_CLOCKS_OF_ETR, **_ADC1_AWD, **_ADC4_AWD,
            **({'ADC2_AWD2': 6, 'ADC2_AWD3': 7, 'ADC2_AWD1': 14} if is_bigger else {})}}
    tim16 = {'TISEL.TI1SEL': {
        'GPIO': 0, 'MCO': 2, 'HSE_DIV32': 3, 'RTC_WKUP': 4, 'LSE': 5, 'LSI': 6,
        'MSIS_DIV1024': 7, 'MSIS_DIV4': 8, 'HSI_DIV256': 9}}
    return {
        'TIM1': advanced, 'TIM8': advanced,
        'TIM2': {
            'TISEL.TI1SEL': _COMP, 'TISEL.TI2SEL': _COMP, 'TISEL.TI4SEL': _COMP,
            'AF1.ETRSEL': {
                **_CLOCKS_OF_ETR, **video, 'TIM3_ETR': 8, 'TIM4_ETR': 9, 'TIM5_ETR': 10,
                'LSE': 11, **({'DSI_TE': 13} if is_bigger else {})}},
        'TIM3': {
            'TISEL.TI1SEL': _COMP, 'TISEL.TI2SEL': _COMP,
            'AF1.ETRSEL': {
                **_CLOCKS_OF_ETR, **video, 'TIM2_ETR': 8, 'TIM4_ETR': 9, 'ADC1_AWD1': 11,
                'ADC1_AWD2': 12, 'ADC1_AWD3': 13}},
        'TIM4': {
            'TISEL.TI1SEL': _COMP, 'TISEL.TI2SEL': _COMP,
            'AF1.ETRSEL': {
                **_CLOCKS_OF_ETR, **video, 'TIM3_ETR': 8, 'TIM5_ETR': 9,
                **({'ADC2_AWD1': 11, 'ADC2_AWD2': 12, 'ADC2_AWD3': 13} if is_bigger else {})}},
        'TIM5': {
            'TISEL.TI1SEL': {
                'GPIO': 0, 'LSI': 1, 'LSE': 2, 'RTC_WKUP': 3, 'COMP1_OUT': 4, 'COMP2_OUT': 5},
            'TISEL.TI2SEL': _COMP,
            'AF1.ETRSEL': {**_CLOCKS_OF_ETR, **video, 'TIM2_ETR': 8, 'TIM3_ETR': 9}},
        'TIM15': {
            'TISEL.TI1SEL': {'GPIO': 0, 'LSE': 1, 'COMP1_OUT': 2, 'COMP2_OUT': 3},
            'TISEL.TI2SEL': {'GPIO': 0, 'COMP2_OUT': 1}},
        'TIM16': tim16, 'TIM17': tim16}


# tables 307 and 308, triggers of ADC4 are in its block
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
# tables 370 and 391, TRGO is the software trigger of the peripheral itself and OLD the event of
# the filter
_MDF_TRIGGERS = {
    'TRGO': 0, 'TIM1_TRGO': 2, 'TIM1_TRGO2': 3, 'TIM8_TRGO': 4, 'TIM8_TRGO2': 5, 'TIM3_TRGO': 6,
    'TIM4_TRGO': 7, 'TIM16_CC1': 8, 'TIM6_TRGO': 9, 'TIM7_TRGO': 10, 'ADF1_SAD_DET': 11,
    'EXTI11': 12, 'EXTI15': 13, 'LPTIM1_CH1': 14, 'ADF1_TRGO': 15}
_ADF_TRIGGERS = {'TRGO': 0, 'EXTI15': 2}
# tables 139 and 150
_GPDMA_TRIGGERS = {
    **_numbered(0, (
        *(f'EXTI{number}' for number in range(8)), 'TAMP_TRG1', 'TAMP_TRG2', 'TAMP_TRG3',
        'LPTIM1_CH1', 'LPTIM1_CH2', 'LPTIM2_CH1', 'LPTIM2_CH2', 'LPTIM4_OUT', 'COMP1_OUT',
        'COMP2_OUT', 'RTC_ALARMA', 'RTC_ALARMB', 'RTC_WKUP')),
    **_numbered(22, (
        *(f'GPDMA1_CH{number}_TC' for number in range(16)),
        *(f'LPDMA1_CH{number}_TC' for number in range(4)),
        'TIM2_TRGO', 'TIM15_TRGO', 'TIM3_TRGO', 'TIM4_TRGO', 'TIM5_TRGO', 'LTDC_LI', 'DSI_TE',
        'DSI_ER', 'DMA2D_TC', 'DMA2D_CTC', 'DMA2D_TW', 'GPU2D_FLAG0', 'GPU2D_FLAG1',
        'GPU2D_FLAG2', 'GPU2D_FLAG3', 'ADC4_AWD1', 'ADC1_AWD1', 'GFXTIM_EV4', 'GFXTIM_EV3',
        'GFXTIM_EV2', 'GFXTIM_EV1', 'JPEG_EOC', 'JPEG_IFNF', 'JPEG_IFT', 'JPEG_OFNE',
        'JPEG_OFT'))}
_LPDMA_TRIGGERS = _numbered(0, (
    *(f'EXTI{number}' for number in range(5)), 'TAMP_TRG1', 'TAMP_TRG2', 'TAMP_TRG3',
    'LPTIM1_CH1', 'LPTIM1_CH2', 'LPTIM3_CH1', 'LPTIM4_OUT', 'COMP1_OUT', 'COMP2_OUT',
    'RTC_ALARMA', 'RTC_ALARMB', 'RTC_WKUP', 'ADC4_AWD1',
    *(f'LPDMA1_CH{number}_TC' for number in range(4)),
    *(f'GPDMA1_CH{number}_TC' for number in (0, 1, 4, 5, 6, 7, 12, 13)),
    'TIM2_TRGO', 'TIM15_TRGO'))

_VALUES = {
    **{f'SPI{number}': _autonomous('GPDMA1', (4, 9), 2) for number in (1, 2)},
    'SPI3': _autonomous('LPDMA1', (4, 8), 3),
    **{f'I2C{number}': _autonomous('GPDMA1', (5, 9), 2) for number in (1, 2, 4, 5, 6)},
    'I2C3': _autonomous('LPDMA1', (5, 8), 3),
    **{name: _autonomous('GPDMA1', (6, 9), 2)
       for name in ('USART1', 'USART2', 'USART3', 'UART4', 'UART5', 'USART6')},
    'LPUART1': _autonomous('LPDMA1', (6, 8), 3),
    **_LPTIM_VALUES, 'ADC1': _ADC_VALUES, 'ADC2': _ADC_VALUES,
    # table 342
    'DAC1': {'CR.TSEL': {
        'SOFTWARE': 0, 'TIM1_TRGO': 1, 'TIM2_TRGO': 2, 'TIM4_TRGO': 3, 'TIM5_TRGO': 4,
        'TIM6_TRGO': 5, 'TIM7_TRGO': 6, 'TIM8_TRGO': 7, 'TIM15_TRGO': 8, 'LPTIM1_CH1': 11,
        'LPTIM3_CH1': 12, 'EXTI9': 13}},
    'MDF1': {'CKGCR.TRGSRC': _MDF_TRIGGERS, 'DFLTxCR.TRGSRC': {**_MDF_TRIGGERS, 'OLD': 1}},
    'ADF1': {'CKGCR.TRGSRC': _ADF_TRIGGERS, 'DFLTxCR.TRGSRC': _ADF_TRIGGERS},
    'GPDMA1': {'CxTR2.TRIGSEL': _GPDMA_TRIGGERS},
    'LPDMA1': {'CxTR2.TRIGSEL': _LPDMA_TRIGGERS}}


def _missing(line):
    """Prefixes of sources which the MCU doesn't have"""
    return (
        *(('COMP2_', 'DMA2D_') if line in _SMALL else ()),
        *(('LTDC_', 'GPU2D_') if line not in _LTDC else ()),
        *(('DSI_',) if line not in _DSI else ()),
        *(('GFXTIM_', 'JPEG_') if line not in _NEWEST else ()))


def _existing(values, line):
    """Constants of a peripheral without the ones of missing sources, ordered by number"""
    return {
        field: {
            name: number
            for name, number in sorted(items.items(), key=lambda item: item[1])
            if not name.startswith(_missing(line))}
        for field, items in values.items()}


def _is_there(name, line):
    """If the MCU has a peripheral with constants, headers say the same"""
    return name not in _of_silicon(
        line, ('ADC2', 'I2C5', 'I2C6', 'USART2', 'USART6'), ('ADC2', 'I2C5', 'I2C6', 'USART6'),
        ())


VALUES = {
    (f'STM32U5{line}', name): _existing(values, line)
    for line in _U5 for name, values in (_VALUES | _timer_values(line)).items()
    if _is_there(name, line)}

# 22.2, debug components are by 75.9 and 75.11, without MTB. Revision is r0p0 by the macro in
# headers and r0p1 by its comment, the manual refers to r0p2, so CPUID is a guess.
CORES = {
    'u5': ('STM32L476', {
        'block': 'cm33', 'features': ['fpu', 'mpu', 'sau', 'dsp', 'etm', 'cti'],
        'SCB': {'reset_value': {'CPUID': 0x410FD210}, 'unverified': True},
        'SYSTICK': {'reset_value': {'CALIB': 0x000003E8}}})}

# Wait states are without the low-power read mode of FLASH. Above 55 MHz also the booster must be
# on (PWR.VOSR.BOOSTEN).
CLOCKS = {
    f'STM32U5{line}': {
        'ref': 'RM0456 7.3.3 (table 54), 10.5.4, 11.4.9 (table 114)',
        'max': {
            clock: {'RANGE1': 160, 'RANGE2': 110, 'RANGE3': 55, 'RANGE4': 25}
            for clock in ('SYSCLK', 'HCLK', 'PCLK1', 'PCLK2', 'PCLK3')},
        'scales': {
            f'RANGE{number}': {'settings': f'PWR.VOSR.VOS=RANGE{number}'}
            for number in range(1, 5)},
        'flash': [
            {'scale': 'RANGE1', 'ACR.LATENCY': [32, 64, 96, 128, 160]},
            {'scale': 'RANGE2', 'ACR.LATENCY': [30, 60, 90, 110]},
            {'scale': 'RANGE3', 'ACR.LATENCY': [24, 48, 55]},
            {'scale': 'RANGE4', 'ACR.LATENCY': [12, 25]}]}
    for line in _U5}

HEADER_NAMES = {'u5': {
    **{f'GTZC_{name}{number}': f'GTZC{number}_{name}'
       for name in ('TZSC', 'TZIC') for number in (1, 2)},
    **{f'GTZC_MPCBB{number}': f'GTZC1_MPCBB{number}' for number in (1, 2, 3, 5, 6)},
    'GTZC_MPCBB4': 'GTZC2_MPCBB4',
    # each memory has its own instance in the header
    'RAMCFG_BKPRAM': 'RAMCFG',
    **{f'RAMCFG_SRAM{number}': 'RAMCFG' for number in range(1, 7)},
    'USB_DRD_FS': 'USB', 'USB_OTG_FS': 'OTG_FS', 'USB_OTG_HS': 'OTG_HS',
    'COMP1': 'COMP', 'COMP12': 'COMP', 'COMP12_COMMON': 'COMP', 'OPAMP1': 'OPAMP',
    'OPAMP12_COMMON': 'OPAMP', 'ADC4_COMMON': 'ADC4'}}

# notes of tables 4 and 6, DS14395 and STM32_open_pin_data
MISSING = {chip: {'FDCAN1'} for chip in ('STM32U5F7', 'STM32U5F9')}

# they belong to FDCAN1, too, which only the header has
IRQS = {
    (chip, 'RCC'): {'FDCAN1_IT0': False, 'FDCAN1_IT1': False} for chip in MISSING}

IRQ_OWNERS = {
    # table 186: lines 16 and 19 to 22 of EXTI, the wake up from Stop 3 and LSECSS
    ('u5', 'PVD_PVM'): ('EXTI',), ('u5', 'PWR_S3WU'): ('PWR',), ('u5', 'LSECSSD'): ('RCC',),
    ('u5', 'GTZC'): ('GTZC1_TZIC', 'GTZC2_TZIC'), ('u5', 'ADC1_2'): ('ADC1', 'ADC2'),
    ('u5', 'DCMI_PSSI'): ('DCMI', 'PSSI')}

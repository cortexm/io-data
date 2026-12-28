"""Rules of STM32N645, N647, N655 and N657 by RM0486, one silicon (DEV_ID 0x486)

It is the first Cortex-M55. There is no FLASH, programs run from RAM or from external memories, so
the code of its size in names is 0. TrustZone has RIF (RIFSC, RISAF, IAC) instead of GTZC.

N6x7 have the NPU, its cache (CACHEAXI) and RISAF4, RISAF5 and RISAF15, N65x have CRYP, SAES, PKA
and MCE1 to MCE4 (DS14791 tables 2 to 5). The NPU has no registers in any source, so it is only the
feature `npu` of RCC and DBGMCU, and its interrupts are at CACHEAXI. VENC has registers, but ST
doesn't say what is in them.
"""

_N6 = ('N645', 'N647', 'N655', 'N657')
_NPU = ('N647', 'N657')
_CRYPTO = ('N655', 'N657')

_GENERAL = (
    'ch1', 'ch2', 'ch34', 'updown', 'slave', 'etr', 'trgo', 'dma', 'dma_ch2', 'occs', 'adsync')
_ADVANCED = (
    'ch1', 'ch2', 'ch34', 'ch56', 'updown', 'slave', 'etr', 'trgo', 'dma', 'dma_ch2', 'break',
    'break2', 'sbif', 'adsync')
_USART = ('uart', 'sync', 'smartcard')
_PORT = ('brr', 'lckr', 'afr')

# no described chip is of this series, so all peripherals are here
BLOCKS = {
    (f'STM32{chip}', name): (block, features)
    for chips, names in (
        # RM0486 4.5, 6.4, 7.5, 8.6, 10.6, 13.9, 15.4, 16.1, 18.8, 19.8, 25.7, 26.4 and 77.4,
        # numbers of regions of RISAF by table 24
        (_N6, {
            'BSEC': ('bsec_v1', ()), 'RIFSC': ('rifsc_v1', ()), 'IAC': ('iac_v1', ()),
            **{f'RISAF{number}': ('risaf_v1', ())
               for number in (1, 2, 3, 7, 8, 9, 11, 12, 13, 14, 21, 22)},
            'RISAF6': ('risaf_v1_11reg', ()), 'RISAF23': ('risaf_v1_3reg', ()),
            'PWR': ('pwr_n6', ()), 'RAMCFG': ('ramcfg_v1_n6', ()), 'SYSCFG': ('syscfg_n6', ()),
            'HDP': ('hdp_v1', ()), 'EXTI': ('exti_n6', ()), 'CRC': ('crc_v3_u0', ()),
            **{f'GPIO{port}': ('gpio_v2_n6', _PORT) for port in 'ABCDEFGHNOPQ'},
            'GPDMA1': ('gpdma_v1_n6', ()), 'HPDMA1': ('hpdma_v1_n6', ())}),
        # RM0486 12.7, 14.10 and 78.12
        (('N645', 'N655'), {'RCC': ('rcc_n6', ()), 'DBGMCU': ('dbgmcu_n6', ())}),
        (_NPU, {
            'RCC': ('rcc_n6', ('npu',)), 'DBGMCU': ('dbgmcu_n6', ('npu',)),
            'CACHEAXI': ('cacheaxi_v1', ()), 'RISAF4': ('risaf_v1_11reg', ()),
            'RISAF5': ('risaf_v1_11reg', ()), 'RISAF15': ('risaf_v1_2reg', ())}),
        # RM0486 32.6, 32.7, 33.5, 34.6, 35.8 and 36.8, only ADC2 can measure VDDCORE
        (_N6, {
            'ADC1': ('adc_h7_n6', ()), 'ADC2': ('adc_h7_n6', ('vddcore',)),
            'ADC12_COMMON': ('adc_common_h7_n6', ('dual',)), 'DTS': ('dts_v2', ()),
            'VREFBUF': ('vrefbuf_h7_h7rs', ()), 'MDF1': ('mdf_v1', ()), 'ADF1': ('adf_v1', ())}),
        # RM0486 53.6, 54.5, 55.4, 56.7, 56.8, 57.7, 57.8, 58.7 (table 554), 59.7, 60.6, 61.6, 62.6
        (_N6, {
            'TIM1': ('tim_v3_advanced_u5', _ADVANCED), 'TIM8': ('tim_v3_advanced_u5', _ADVANCED),
            **{f'TIM{number}': ('tim_v3_32b_u5', _GENERAL) for number in (2, 3, 4, 5)},
            **{f'TIM{number}': ('tim_v3_basic_u3', ('trgo', 'dma', 'adsync'))
               for number in (6, 7, 18)},
            **{f'TIM{number}': ('tim_v3_2ch_h5', ('ch1', 'ch2', 'slave', 'trgo', 'adsync'))
               for number in (9, 12)},
            **{f'TIM{number}': ('tim_v3_1ch_h5', ('ch1',)) for number in (10, 11, 13, 14)},
            'TIM15': ('tim_v3_2ch_break_u5', (
                'ch1', 'ch2', 'slave', 'trgo', 'dma', 'dma_ch2', 'break', 'adsync')),
            'TIM16': ('tim_v3_1ch_break_h5', ('ch1', 'dma', 'break')),
            'TIM17': ('tim_v3_1ch_break_h5', ('ch1', 'dma', 'break')),
            **{f'LPTIM{number}': ('lptim_v2_u5', ('encoder',)) for number in (1, 2, 3)},
            **{f'LPTIM{number}': ('lptim_v2_basic_u5', ()) for number in (4, 5)},
            'WWDG': ('wwdg_v2', ()), 'IWDG': ('iwdg_v3_c5', ()), 'RTC': ('rtc_v3_u5', ()),
            'TAMP': ('tamp_v1_n6', ())}),
        # RM0486 63.9, 64.16, 65.8, 66.7, 67.11 and 68.6, tables 603, 636, 657 and 668
        (_N6, {
            **{f'I2C{number}': ('i2c_v2_u5', ('wakeup', 'smbus')) for number in (1, 2, 3, 4)},
            'I3C1': ('i3c_v1', ()), 'I3C2': ('i3c_v1', ()),
            **{f'USART{number}': ('usart_v3', _USART) for number in (1, 2, 3, 6, 10)},
            **{f'UART{number}': ('usart_v3', ('uart',)) for number in (4, 5, 7, 8, 9)},
            'LPUART1': ('lpuart_v3', ()),
            **{f'SPI{number}': ('spi_v4', ('i2s',)) for number in (1, 2, 3, 6)},
            **{f'SPI{number}': ('spi_v4_16b', ()) for number in (4, 5)},
            'SAI1': ('sai_h7_l5', ('pdm',)), 'SAI2': ('sai_h7_l5', ())}),
        # RM0486 27.8.6, 27.9.9, 27.10.5, 28.7, 29.6, 30.10, 31.5, 69.5, 70.4, 71.3, 71.5, 71.7,
        # 73.14, 74.5, 75.8 and 76.11, only FDCAN1 is time triggered
        (_N6, {
            'SPDIFRX': ('spdifrx_h7_h72x', ()), 'MDIOS': ('mdios_v1', ()),
            'FDCAN1': ('fdcan_h7', ('tt',)), 'FDCAN2': ('fdcan_h7', ()),
            'FDCAN3': ('fdcan_h7', ()), 'FDCAN_CCU': ('fdcan_ccu_h7', ()),
            'UCPD1': ('ucpd_v1_n6', ()), 'ETH': ('eth_h7_n6', ()),
            'SDMMC1': ('sdmmc_v3_n6', ()), 'SDMMC2': ('sdmmc_v3_n6', ()),
            'DLYB_SDMMC1': ('dlyb_v2', ()), 'DLYB_SDMMC2': ('dlyb_v2', ()),
            'USB1_OTG_HS': ('otg_hs_n6', ()), 'USB2_OTG_HS': ('otg_hs_n6', ()),
            'USB1_HS_PHYC': ('usbphyc_n6', ()), 'USB2_HS_PHYC': ('usbphyc_n6', ('otgphy2',)),
            'XSPI1': ('xspi_v1_n6', ()), 'XSPI2': ('xspi_v1_n6', ()),
            'XSPI3': ('xspi_v1_n6', ()), 'XSPIM': ('octospim_v2', ()), 'FMC': ('fmc_v2', ())}),
        # RM0486 11.7, 21.5, 22.5, 23.5, 38.5, 39.14, 40.9, 40.10, 41.5, 43.7, 45.7 and 46.5, the
        # manual has no registers of GPU2D
        (_N6, {
            'LTDC': ('ltdc_v2', ()), 'DMA2D': ('dma2d_h7', ()), 'JPEG': ('jpeg_v1_u5', ()),
            'GFXMMU': ('gfxmmu_v1_h7rs', ()), 'GFXTIM': ('gfxtim_v1', ()),
            'GPU2D': ('gpu2d_v1', ()), 'ICACHE': ('icache_v1', ()), 'VENC': ('venc_v1', ()),
            'DCMIPP': ('dcmipp_v1_n6', ()), 'CSI': ('csi_v1', ()),
            'DCMI': ('dcmi_v1', ('subsampling',)), 'PSSI': ('pssi_v1_h7rs', ())}),
        # RM0486 47.7, 48.8, 49.8, 50.6, 51.6 and 52.7, RNG and HASH are in all of them
        (_N6, {'RNG': ('rng_v2_n6', ()), 'HASH': ('hash_f4_u3', ())}),
        (_CRYPTO, {
            'CRYP': ('cryp_f4_h7rs', ('gcm', 'npblb')), 'SAES': ('saes_v1_n6', ()),
            'PKA': ('pka_v1_wba', ()),
            **{f'MCE{number}': ('mce_v2', ()) for number in (1, 2, 3, 4)}}))
    for chip in chips for name, (block, features) in names.items()}

# RM0486 15.4 and 78.12, IDCODE is only DEV_ID and bits 15:12. MODER of GPIOA is by the manual,
# SVD has 0xABFFFFFF. SVD has 0xFFFF in SECCFGR and PRIVCFGR also in ports with less pins.
RESET_VALUES = {
    (f'STM32{chip}', name): values
    for chip in _N6 for name, values in {
        'DBGMCU': {'IDCODE': 0x00006486},
        'GPIOA': {'MODER': 0xABFFEFFF, 'OSPEEDR': 0x0C000000, 'PUPDR': 0x64000000},
        'GPIOB': {'MODER': 0xFFFFFAFF, 'OSPEEDR': 0x00000C00, 'PUPDR': 0x00000100},
        **{f'GPIO{port}': {'MODER': 0xFFFFFFFF} for port in 'CDEFGP'},
        **{f'GPIO{port}': {'MODER': 0xFFFFFFFF, 'SECCFGR': pins, 'PRIVCFGR': pins}
           for port, pins in (('H', 0x03FF), ('N', 0x1FFF), ('O', 0x003F), ('Q', 0x00FF))},
    }.items()}


def _numbered(names, first=0):
    """Constants {name: number}, _ is a number without a name"""
    return {
        name: number for number, name in enumerate(names.split(), first) if name != '_'}


# RM0486 table 241, the same for both ADC
_ADC = {
    'CFGR1.EXTSEL': _numbered(
        'EXTI11 TIM1_CC1 TIM1_CC2 TIM1_CC3 TIM1_TRGO TIM1_TRGO2 TIM2_CC2 TIM2_TRGO _ _ TIM3_CC4'
        ' TIM3_TRGO TIM4_CC4 TIM4_TRGO TIM5_TRGO TIM6_TRGO TIM7_TRGO TIM8_TRGO TIM8_TRGO2'
        ' TIM9_CC1 TIM9_TRGO TIM12_TRGO TIM15_TRGO TIM18_TRGO LPTIM1_CH1 LPTIM2_CH1 LPTIM3_CH1'),
    'JSQR.JEXTSEL': _numbered(
        'EXTI15 TIM1_CC4 _ _ TIM1_TRGO TIM1_TRGO2 TIM2_CC1 TIM2_TRGO TIM3_CC1 TIM3_CC3 TIM3_CC4'
        ' TIM3_TRGO _ TIM4_TRGO TIM5_TRGO TIM6_TRGO TIM7_TRGO TIM8_TRGO TIM8_TRGO2 TIM9_CC2'
        ' TIM9_TRGO TIM12_TRGO TIM15_TRGO TIM18_TRGO LPTIM1_CH2 LPTIM2_CH2 LPTIM3_CH2')}

# RM0486 tables 90 and 102, both DMA have the same numbers. Numbers 0 to 3 are of pipe 0, the
# manual has pipe 1 there twice, the LL driver has pipe 0.
_DMA = {'CxTR2.TRIGSEL': _numbered(
    ' '.join(
        f'DCMIPP_P{pipe}FRAME DCMIPP_P{pipe}LINE DCMIPP_P{pipe}HSYNC DCMIPP_P{pipe}VSYNC'
        for pipe in range(3))
    + ' DMA2D_CTC DMA2D_TC DMA2D_TW JPEG_EOC JPEG_IFNF JPEG_IFT JPEG_OFNE JPEG_OFT LTDC_LI'
    ' GPU2D_FLAG0 GPU2D_FLAG1 GPU2D_FLAG2 GPU2D_FLAG3 GFXTIM_EV4 GFXTIM_EV3 GFXTIM_EV2 GFXTIM_EV1'
    ' _ LPTIM1_CH1 LPTIM1_CH2 LPTIM2_CH1 LPTIM2_CH2 LPTIM3_CH1 LPTIM3_CH2 LPTIM4_OUT LPTIM5_OUT'
    ' _ RTC_WKUP LPUART1_RX_WKUP LPUART1_TX_WKUP SPI6_IT _ TIM1_TRGO TIM1_TRGO2 TIM2_TRGO'
    ' TIM3_TRGO TIM4_TRGO TIM5_TRGO TIM6_TRGO TIM7_TRGO TIM8_TRGO TIM8_TRGO2 _ _ _ TIM12_TRGO'
    ' TIM15_TRGO _ '
    + ' '.join(f'HPDMA1_CH{number}_TC' for number in range(16)) + ' '
    + ' '.join(f'GPDMA1_CH{number}_TC' for number in range(16)) + ' _ '
    + ' '.join(f'EXTI{number}' for number in range(16)))}

# RM0486 table 277 and descriptions of the fields in 35.8, 0 and 1 are the same
_MDF_TRIGGERS = _numbered(
    'TRGO _ EXTI15 EXTI11 TIM1_TRGO TIM1_TRGO2 TIM3_TRGO TIM4_TRGO TIM6_TRGO TIM7_TRGO TIM8_TRGO'
    ' TIM8_TRGO2 TIM15_TRGO LPTIM1_CH1 ADF1_SAD_DET ADF1_TRGO')
# RM0486 table 297
_ADF_TRIGGERS = {'TRGO': 0, 'EXTI15': 2}

# RM0486 tables 487, 505, 510, 528, 540 and 541. Inputs 4 and 5 of TIM2 are SAI2 in the manual,
# SAI1 in the LL driver. TIM17 has also HSE_DIV1024 = 2 and TIM16 LSI = 1 and LSE = 2, but only in
# the LL driver.
_VALUES = {
    'ADC1': _ADC, 'ADC2': _ADC, 'GPDMA1': _DMA, 'HPDMA1': _DMA,
    'MDF1': {'CKGCR.TRGSRC': _MDF_TRIGGERS, 'DFLTxCR.TRGSRC': _MDF_TRIGGERS},
    'ADF1': {'CKGCR.TRGSRC': _ADF_TRIGGERS, 'DFLTxCR.TRGSRC': _ADF_TRIGGERS},
    'TIM1': {'AF1.ETRSEL': _numbered(
        'GPIO _ _ ADC1_AWD1 ADC1_AWD2 ADC1_AWD3 ADC2_AWD1 ADC2_AWD2 ADC2_AWD3')},
    'TIM8': {'AF1.ETRSEL': _numbered('GPIO _ _ ADC2_AWD1 ADC2_AWD2 ADC2_AWD3')},
    'TIM2': {
        'TISEL.TI1SEL': _numbered('GPIO ETH_PPS'),
        'AF1.ETRSEL': _numbered(
            'GPIO DCMIPP_HSYNC LTDC_HSYNC _ SAI2_FS_A SAI2_FS_B GFXTIM_TE DCMIPP_VSYNC LTDC_VSYNC'
            ' _ TIM3_ETR TIM4_ETR TIM5_ETR ETH_PPS USB1_OTG_HS_SOF USB2_OTG_HS_SOF')},
    'TIM3': {
        'TISEL.TI1SEL': _numbered('GPIO ETH_PPS FDCAN_RTP FDCAN_TMP FDCAN_SOC'),
        'AF1.ETRSEL': _numbered(
            'GPIO DCMIPP_HSYNC LTDC_HSYNC _ _ _ GFXTIM_TE DCMIPP_VSYNC LTDC_VSYNC TIM2_ETR _'
            ' TIM4_ETR TIM5_ETR ETH_PPS')},
    'TIM4': {'AF1.ETRSEL': _numbered(
        'GPIO DCMIPP_HSYNC LTDC_HSYNC _ _ _ GFXTIM_TE DCMIPP_VSYNC LTDC_VSYNC TIM2_ETR TIM3_ETR'
        ' _ TIM5_ETR')},
    'TIM5': {
        'TISEL.TI1SEL': _numbered('GPIO _ FDCAN_RTP FDCAN_TMP'),
        'AF1.ETRSEL': _numbered(
            'GPIO SAI2_FS_A SAI2_FS_B DCMIPP_HSYNC LTDC_HSYNC _ GFXTIM_TE DCMIPP_VSYNC'
            ' LTDC_VSYNC TIM2_ETR TIM3_ETR TIM4_ETR _ _ USB1_OTG_HS_SOF USB2_OTG_HS_SOF')},
    'TIM9': {'TISEL.TI1SEL': {'GPIO': 0, 'MCO1': 4, 'MCO2': 5}},
    'TIM12': {'TISEL.TI1SEL': _numbered(
        'GPIO SPDIFRX_FRAME_SYNC HSI_DIV1024 MSI_DIV128 MCO1 MCO2')},
    **{f'TIM{number}': {'TISEL.TI1SEL': _numbered(f'GPIO I3C{i3c}_IBI')}
       for number, i3c in ((10, 1), (11, 2), (13, 1), (14, 2))},
    'TIM15': {
        'TISEL.TI1SEL': _numbered('GPIO TIM2_CH1 TIM3_CH1 TIM4_CH1 MCO1 MCO2'),
        'TISEL.TI2SEL': _numbered('GPIO TIM2_CH2 TIM3_CH2 TIM4_CH2')},
    'TIM16': {'TISEL.TI1SEL': {'GPIO': 0, 'RTC_WKUP': 3}},
    'TIM17': {'TISEL.TI1SEL': _numbered('GPIO SPDIFRX_FRAME_SYNC')},
    # RM0486 tables 559 to 565
    'LPTIM1': {
        'CFGR.TRIGSEL': _numbered('GPIO RTC_ALARMA RTC_ALARMB RTC_TAMP1 RTC_TAMP2 RTC_TAMP3'),
        'CFGR2.IC2SEL': _numbered('GPIO LSI LSE')},
    'LPTIM2': {
        'CFGR.TRIGSEL': _numbered('GPIO RTC_ALARMA RTC_ALARMB RTC_TAMP1 RTC_TAMP2 RTC_TAMP3'),
        'CFGR2.IC1SEL': _numbered('GPIO I3C1_IBI'),
        'CFGR2.IC2SEL': _numbered('GPIO HSI_DIV1024 MSI_DIV128 I3C2_IBI')},
    'LPTIM3': {
        'CFGR.TRIGSEL': _numbered(
            'GPIO LPTIM2_CH1 _ LPTIM4_OUT LPTIM5_OUT SAI1_FS_A SAI1_FS_B'),
        'CFGR2.IC1SEL': _numbered('GPIO I3C2_IBI'),
        'CFGR2.IC2SEL': {'GPIO': 0, 'I3C1_IBI': 3}},
    'LPTIM4': {'CFGR.TRIGSEL': _numbered(
        'GPIO LPTIM2_CH1 LPTIM3_CH1 _ LPTIM5_OUT SAI2_FS_A SAI2_FS_B')},
    'LPTIM5': {'CFGR.TRIGSEL': _numbered('GPIO LPTIM2_CH1 LPTIM3_CH1 LPTIM4_OUT')}}
VALUES = {
    (f'STM32{chip}', name): values for chip in _N6 for name, values in _VALUES.items()}

# No described chip has a Cortex-M55, only changes are used here. r1p1 is by headers and it is the
# one of the core table. Table 873 of RM0486 has neither TPIU nor PMC-100 (they are elsewhere or
# missing), what is there says nothing about EWIC and coprocessors, so these features are left out.
# Caches have 32 KB each (DS14791 3.1). SysTick is by RM0486 24.1.1.
CORES = {
    'n6': ('STM32H563', {
        'block': 'cm55',
        'features': [
            'fpu', 'mve', 'mpu', 'sau', 'icache', 'dcache', 'ecc', 'cti', 'etm'],
        'SCB': {'reset_value': {'CPUID': 0x411FD221}, 'unverified': True},
        'SYSTICK': {'reset_value': {'CALIB': 0x000003E8}},
        'missing': ('TPIU',)})}

# RM0486 table 134. PVD_PVM are lines of EXTI as in U5, errors of the core are in SYSCFG, NPU has
# no registers and CACHEAXI is its cache, CTI_INT are of the trace and debug subsystem.
IRQ_OWNERS = {
    ('n6', name): owners for name, owners in {
        'PVD_PVM': ('EXTI',), 'WKUP': ('PWR',), 'LOCKUP': ('SYSCFG',), 'CACHE_ECC': ('SYSCFG',),
        'TCM_ECC': ('SYSCFG',), 'PAHB_ERR': ('SYSCFG',), 'BKP_ECC': ('RAMCFG',),
        'RIFSC_TAMPER': ('RIFSC',), 'SPDIF': ('SPDIFRX',), 'ADC1_2': ('ADC1', 'ADC2'),
        'FDCAN_CAL': ('FDCAN_CCU',), 'CTI_INT0': ('DBGMCU',), 'CTI_INT1': ('DBGMCU',),
        **{f'NPU{number}': ('CACHEAXI',) for number in range(4)}}.items()}
IRQ_NAMES = {'FDCAN_CU': 'FDCAN_CAL', 'SPDIFRX1': 'SPDIF'}

# PKA is in headers of all of them, but only N65x have it (DS14791 tables 2 to 5,
# STM32_open_pin_data)
MISSING = {f'STM32{chip}': ('PKA',) for chip in ('N645', 'N647')}
IRQS = {(f'STM32{chip}', 'HASH'): {'PKA': False} for chip in ('N645', 'N647')}

# RM0486 table 3, headers have only macros of these addresses and no instances. ETH1 has one, but
# its type has arrays of nested structures, which tools/header.py can't read.
BASES = {
    (f'STM32{chip}', name): base for chip in _N6 for name, base in {
        'IAC': 0x44025000, 'HDP': 0x46000800, 'VENC': 0x48005000, 'GPU2D': 0x48034000,
        'XSPIM': 0x4802B400, 'ETH': 0x48036000, 'USB1_HS_PHYC': 0x4803FC00,
        'USB2_HS_PHYC': 0x480C0000}.items()}

# headers have an instance for each memory of RAMCFG and sensor of DTS, and for regions and
# contexts of MCE
HEADER_NAMES = {'n6': {
    'DTS_Sensor0': 'DTS', 'DTS_Sensor1': 'DTS',
    **{f'RAMCFG_{name}': 'RAMCFG' for name in (
        *(f'SRAM{number}_AXI' for number in range(1, 7)), 'SRAM1_AHB', 'SRAM2_AHB', 'VENC_RAM',
        'BKPSRAM', 'FLEXRAM')},
    **{f'MCE{number}_REGION1': f'MCE{number}' for number in (1, 2, 3, 4)},
    **{f'MCE{number}_CONTEXT1': f'MCE{number}' for number in (1, 2, 3, 4)}}}

# STM32_open_pin_data has no frequency. SYSCLK is the clock of the core (sys_cpu_ck), the one of
# buses (sys_bus_ck) is another one, at most 400 MHz. HCLK is AHB, there is no other divider of it
# for AXI. PCLK5 can't be in the format, it has the same limit. No FLASH, so no wait states.
CLOCKS = {
    f'STM32{chip}': {
        'ref': 'DS14791 table 25, RM0486 14.8.4 (table 76)',
        'max': {
            'SYSCLK': {'HIGH': 800, 'LOW': 600}, 'HCLK': 200, 'PCLK1': 200, 'PCLK2': 200,
            'PCLK4': 200},
        'scales': {
            'HIGH': {
                'settings': 'PWR.VOSCR.VOS=HIGH', 'description': (
                    'Overdrive, TCM bigger than after delivery needs one wait state')},
            'LOW': {'settings': 'PWR.VOSCR.VOS=LOW'}}}
    for chip in _N6}

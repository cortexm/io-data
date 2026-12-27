"""STM32H745, H747, H755 and H757 by RM0399, one silicon (DEV_ID 0x450)

It is STM32H743 with Cortex-M4 added, so each of them is two chips: STM32H745_CM7 and
STM32H745_CM4. Both cores see all peripherals at the same addresses, also watchdogs and
interrupt masks of the other one. Only interrupts, some memories, and registers of RCC at
0xD0 to 0x11C differ. Most peripherals are found by the importer itself, only what is
different from H743 is here, by comparison of RM0399 with RM0433.
"""

_LINES = ('H745', 'H747', 'H755', 'H757')
_DSI = ('H747', 'H757')
_CRYPTO = ('H755', 'H757')
_CORES = ('CM7', 'CM4')


def _chips(lines, cores=_CORES):
    """Names of chips of all these cores"""
    return tuple(f'STM32{line}_{core}' for line in lines for core in cores)


BLOCKS = {
    (chip, name): (block, features)
    for chips, names in (
        # RM0399 2.2.4, 4.9, 6.4, 7.8, 11.4, 13.3, 21.6 and 54.6
        (_chips(_LINES), {
            'ART': ('art_h7', ()), 'AXI': ('axi_h7_h745', ()),
            'EXTI': ('exti_h7_h745', ()), 'FLASH': ('flash_h7_h745', ()),
            'HSEM': ('hsem_h7_h745', ()), 'PWR': ('pwr_h7_h745', ()),
            'SYSCFG': ('syscfg_h7_h745', ()),
            'SAI1': ('sai_h7_h745', ('pdm',)), 'SAI2': ('sai_h7_h745', ()),
            'SAI3': ('sai_h7_h745', ()), 'SAI4': ('sai_h7_h745', ('pdm',)),
            # RM0399 47.5 and 48.4, the same as WWDG1 and IWDG1
            'WWDG2': ('wwdg_v2', ()), 'IWDG2': ('iwdg_v2', ())}),
        # RM0399 9.7 and 63.5.8, registers with `role` are the ones of the core
        (_chips(_LINES, ('CM7',)), {
            'RCC': ('rcc_h7_h745', ('cm7',)),
            'DBGMCU': ('dbgmcu_h7_h745_cm7', ())}),
        (_chips(_LINES, ('CM4',)), {
            'RCC': ('rcc_h7_h745', ('cm4',)),
            'DBGMCU': ('dbgmcu_h7_h745_cm4', ())}),
        # RM0399 34.15 and 34.16, all registers are as in F469
        (_chips(_DSI), {'DSI': ('dsi_f4', ())}),
        (_chips(_CRYPTO), {
            'CRYP': ('cryp_f4', ('gcm', 'npblb')), 'HASH': ('hash_f4', ('sha2',))}))
    for chip in chips for name, (block, features) in names.items()}

# RCC_C1 and RCC_C2 of headers are only parts of RCC
MISSING = {chip: {'RCC_C1', 'RCC_C2'} for chip in _chips(_LINES)}

# Cortex-M7 is as in H743, it is found by the importer. Cortex-M4 r0p1 is by headers, with the
# same calibration of SysTick as Cortex-M7 (RM0399 20.1.1).
CORES = {
    chip: ('STM32L476', {'SYSTICK': {'reset_value': {'CALIB': 0x000003E8}}})
    for chip in _chips(_LINES, ('CM4',))}

# RM0399 20.1.2 (table 151). Headers have one list for both cores and names which don't say
# whose watchdog it is. Lines of HSEM are numbered from 0, as in H743, no other header has
# HSEM2.
IRQ_OWNERS = {('h7', 'HOLD_CORE'): ('PWR',)}
IRQ_NAMES = {'HSEM2': 'HSEM1'}

IRQS = {
    (chip, name): irq
    for core, names in (
        ('CM7', {
            'WWDG1': {'WWDG1': 0}, 'WWDG2': {'WWDG2_RST': 143},
            'EXTI': {'CM4_SEV': 65, 'CM7_SEV': False},
            'HSEM': {'HSEM0': 125, 'HSEM1': False}}),
        ('CM4', {
            'WWDG2': {'WWDG2': 0}, 'WWDG1': {'WWDG1_RST': 143},
            'EXTI': {'CM7_SEV': 64, 'CM4_SEV': False},
            'HSEM': {'HSEM1': 126, 'HSEM0': False}}))
    for chip in _chips(_LINES, (core,)) for name, irq in names.items()}

# SYSCLK is the clock of the whole MCU, Cortex-M4 runs from HCLK. SCALE0 can't be used with
# SMPS supplying the core, only STM32H757XIH6A has 480 MHz also in SCALE1 with SMPS.
CLOCKS = {
    chip: {
        'ref': f'RM0399 4.3.8 (table 16), 7.6.2, {datasheet} tables 13 and 14',
        'max': {
            'SYSCLK': {'SCALE0': 480, 'SCALE1': 400, 'SCALE2': 300, 'SCALE3': 200},
            'HCLK': {'SCALE0': 240, 'SCALE1': 200, 'SCALE2': 150, 'SCALE3': 100},
            **{f'PCLK{bus}': {'SCALE0': 120, 'SCALE1': 100, 'SCALE2': 75, 'SCALE3': 50}
               for bus in range(1, 5)}},
        'scales': {
            'SCALE0': {
                'settings': 'PWR.D3CR.VOS=SCALE1, SYSCFG.PWRCR.ODEN=1', 'vdd': 1700,
                'description': 'Only with LDO and at most 105 °C of the junction'},
            **{f'SCALE{scale}': {
                'settings': f'PWR.D3CR.VOS=SCALE{scale}, SYSCFG.PWRCR.ODEN=0'}
               for scale in (1, 2, 3)}},
        # by the clock of AXI, which is HCLK
        'flash': [
            {'scale': 'SCALE0', 'ACR.LATENCY': [70, 140, 210, 225, 240],
             'ACR.WRHIGHFREQ': [70, 185, 240]},
            {'scale': 'SCALE1', 'ACR.LATENCY': [70, 140, 210, 225],
             'ACR.WRHIGHFREQ': [70, 185, 225]},
            {'scale': 'SCALE2', 'ACR.LATENCY': [55, 110, 165, 225],
             'ACR.WRHIGHFREQ': [55, 165, 225]},
            {'scale': 'SCALE3', 'ACR.LATENCY': [45, 90, 135, 180, 225],
             'ACR.WRHIGHFREQ': [45, 135, 225]}]}
    for line, datasheet in (
        ('H745', 'DS12923'), ('H747', 'DS12930'), ('H755', 'DS12919'),
        ('H757', 'DS12931'))
    for chip in _chips((line,))}

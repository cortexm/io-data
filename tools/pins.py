"""Tables of pins and their functions from STM32_open_pin_data

CubeMX has one table of alternate functions for each silicon and a list of signals
of pins for each package. We have one table of pins for each silicon, in
io_data/data/stm32/pins, and chips say what they don't have. Names of signals are
changed to the ones of our peripherals and of manuals. F1 has fields of AFIO instead
of numbers, CubeMX has macros of the HAL driver for them. The newest series (C5) are only
in packs of ST, tools/pack.py reads them in the same form.

Usage:
    python3 -m tools.pins                   write tables of all described chips
    python3 -m tools.pins --chip STM32F407  print [pins] of a chip, for chips
                                            described by hand
    python3 -m tools.pins --datasheet ../_doc/stm32/DS8626_F407.pdf STM32F407
                                            compare a chip with its datasheet
    python3 -m tools.pins --datasheet ../_doc/stm32/DS11929_WB55.pdf --pages 77 78
        STM32WB35                           only these pages, it has two tables

Only tables with `imported = true` are written again. New series needs its chips
first, then tables, and then the import of chips once more, to refer to them.

Datasheets are read by `pdftotext -bbox` (poppler), functions belong to the nearest
pin and column.
"""

import argparse
import collections
import fnmatch
import functools
import html
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

from io_data import pin as _pin
from io_data import reader as _reader
from tools import pack as _pack

_XMLNS = '{http://dummy.com}'
_DIRECTORY = _reader.DATA_DIR / 'stm32' / 'pins'
_LICENSE = """\
# SPDX-License-Identifier: BSD-3-Clause AND MIT
#
# Derived from {source} of
# STMicroelectronics (BSD-3-Clause), changed: names are the ones of our peripherals,
# analog functions don't have any number.
#
# {compared}
#
# Written by tools/pins.py. Who fixes something here must remove imported, then it
# isn't written again.

imported = true

"""
# datasheets with which tables were compared by --datasheet, all differences are
# explained in this file or they are only other names
_COMPARED = {
    'f031': 'DocID025743 and DS9773', 'f051': 'DocID022265 and DS9773',
    'f052': 'DS9826', 'f091': 'DS9773 (only F030xC)',
    # names of PG10 and PG12 to PG15 are broken in tables of the last two, they were read by eye
    'c53x': 'DS15125 and DS15135', 'c55x': 'DS14927 and DS14928',
    'c59x': 'DS15136 and DS15137',
    'u37x': 'DS14830 and DS14861', 'u3bx': 'DS15096 and DS15097',
    'f302': 'DS9895 and DS9896', 'f303': 'DS9118 and DS9911',
    'f217': 'DS6329 and DocID17050',
    'f303e': 'DocID026900', 'f417': 'DS8626', 'f469': 'DS11118 and DS11189',
    # PB14 and PB15 of F723 and F733 are pins of the high speed PHY, datasheets have
    # their functions of F722 and F732. FMC_INT at PG11 is only in DS11853
    'f72x': 'DS11853, DS11854 and DS12536',
    'f746': 'DS10915, DS10916 and DS12535', 'f76x': 'DS11243 and DS11532',
    # PWR_CSTOP at PA5 and PWR_CSLEEP at PA7 aren't in DS14053
    'h50': 'DS14053', 'h52x': 'DS14539 and DS14540', 'h56x': 'DS14121 and DS14258',
    'h54x': 'DS15167 and DS15168', 'h5ex': 'DS14971 and DS14972',
    # SAI1_D1 at PC1 isn't in DS13315, others have it
    'h723': 'DS13311, DS13312, DS13313, DS13314 and DS13315',
    'h747': 'DS12110, DS12117, DS12556, DS12919, DS12923, DS12930 and DS12931',
    # datasheets count inputs of SPDIFRX from 0. FMC at PG12 to PG15 and USART10_CK at PG15
    # are only in their tables of pins, not in the ones of alternate functions
    'h7a3': 'DS13139, DS13195 and DS13196',
    # inputs of SPDIFRX are from 0, too. PH0 and PH1 have TRACED0 and TRACED1 at AF15 only in
    # tables of alternate functions, in the ones of pins it is EVENTOUT
    'h7rs': 'DS14359 and DS14360',
    # OTG_FS_ID at PA10 isn't there, the pack has it without a number
    'h7p': 'DS15208',
    # HRTIM1_CHE1L and _CHE2L at PA11 and PA12 aren't there, only the pack has them
    'g54x': 'DS14970 and DS15281', 'g56x': 'DS14920 and DS15237',
    'l152x8': 'DocID17659 and DocID024295',
    'l15xxa': 'DocID024330 and DocID025966', 'l162xd': 'DS8576 and DS8669',
    'l162xe': 'DS10002, DocID027267 and DocID027268', 'l47x': 'DS10198',
    'l4p': 'DS12902 and DS12903', 'l4rx': 'DS12023 and DS12024',
    'l55x': 'DS12736 and DS12737',
    # SAI2 at PQ2, PQ5, PQ6 and PQ7 is AF9 there, AF10 in CubeMX and in the HAL driver as at all
    # other pins. Inputs of SPDIFRX are from 0. RNG_S1 at PF7 and RNG_S2 at PB1 (AF13) are only
    # there, in brackets
    'n6': 'DS14791',
    # USB_DM and USB_DP of U535 and U545 have AF10 only in the tables of alternate functions,
    # in the ones of pins they are additional functions
    'u53x': 'DS14216 and DS14217', 'u5x': 'DS13086 and DS13737',
    'u59x': 'DS13543 and DS13633', 'u5fg': 'DS14102 and DS14395',
    # DS13252 (WB5M) and DS14096 (WB1M) have no numbers
    'wb05': 'DS14591', 'wb07': 'DS14676', 'wb09': 'DS14210',
    'wb15': 'DS13258 and DS13259', 'wb35': 'DS11929 and DS13047',
    # TSC_G3_IO1 at PA15 is only in the table of pins of DS11929
    'wb55': 'DS11929 and DS13047 (only WB50)',
    # DS14801 (WBA5M) has no numbers. TSC_G4_IO4 at PA2 of WBA50 isn't in DS14688
    'wba2': 'DS15003', 'wba5': 'DS14127 and DS14688', 'wba6': 'DS14736',
    # I2C1_SDA at PA15 in DS14084 is an error, others have I2C2_SDA
    'wl': 'DS13105, DS13293 and DS14084',
    'wl33': 'DS14221, DS14836 and DS14855', 'wl3r': 'DS15018'}

_VERSION = re.compile(r'STM32([\w()-]+?)_gpio_v\d+_\d+')
# names in CubeMX which don't say the MCU, the second one is by DEV_ID. The one with the name
# of WB35 is for WB10 and WB15, and WB5M has the silicon of WB55. Packs have only DEV_ID.
_TABLE_NAMES = {
    'c0xx': 'c011', 'c0xx_453': 'c031', 'c051xx': 'c051', 'c071xx': 'c071',
    'c091xx': 'c091', 'die44e': 'c55x', 'die44f': 'c53x', 'die45a': 'c59x', 'die45c': 'c5jx',
    'die45e': 'c5px', 'die44a': 'g56x', 'die44b': 'g54x', 'die47b': 'h7p',
    'h5(4-5)3x': 'h54x', 'h5(e-f)x': 'h5ex', 'h72': 'h723', 'h7a2': 'h7a3',
    'u3(3-4)5x': 'u33x', 'u3(5-6)6x': 'u35x', 'u375x': 'u37x', 'u3(b-c)x': 'u3bx',
    'wb05x': 'wb05', 'wb07x': 'wb07', 'wb09x': 'wb09',
    'wb35x': 'wb15', 'wb3x': 'wb35', 'wb55x': 'wb55', 'wb5mx': 'wb55',
    'wbax': 'wba5'}
_PIN_NAME = re.compile(r'P[A-Q]\d+(?=OSC|\W|$)')
_NUMBER = re.compile(r'GPIO_AF(\d+)')
# F1 has fields of AFIO instead of numbers: macros of the HAL driver and our constants
_REMAP_MACRO = re.compile(r'__HAL_AFIO_REMAP_([A-Z0-9]+)_(\w+)')
_REMAPS = {
    'ENABLE': 'FULL', 'PARTIAL': 'PARTIAL', 'PARTIAL_1': 'PARTIAL1',
    'PARTIAL_2': 'PARTIAL2'}
_CAN_REMAPS = {'2': 'PARTIAL', '3': 'FULL'}
_REMAP_FIELDS = {'I2S3': 'SPI3', 'CAN': 'CAN1'}
# the pin itself, and other names of functions which are at the same pin, too
_SKIPPED = re.compile(
    r'GPIO|\w*EXTI\d+|(LP)?US?ART\d+_DE|FS?MC_(DA\d+|ALE|CLE)|TIM\d+_IC\d|\w*BOOT0')

# names of CubeMX without 'SYS_' and 'DEBUG_', the ones of peripherals are by rules
_NAMES = {
    'JTMS-SWDIO': ('JTMS', 'SWDIO'),
    'JTCK-SWCLK': ('JTCK', 'SWCLK'),
    'JTDO-SWO': ('JTDO', 'TRACESWO'),
    'JTDO-TRACESWO': ('JTDO', 'TRACESWO'),
    'JTRST': ('NJTRST',),
    # H7P
    'DBTRGI': ('TRGIN',),
    'DBTRGO': ('TRGOUT',),
    'DBTRGIO': ('TRGIO',),
    # G5, brackets are an error in the pack of G534 and G544
    'HRTIM[1_CHE1L]': ('HRTIM1_CHE1L',),
    'HRTIM[1_CHE2L]': ('HRTIM1_CHE2L',),
    # WB
    'TRIG_INOUT': ('TRGIO',),
    'TRACECK': ('TRACECLK',),
    'V_REF_OUT': ('VREF_OUT',),
    # SYSCFG selects one of the pins (L0)
    'VREF_OUT_PB0': ('VREF_OUT',),
    'VREF_OUT_PB1': ('VREF_OUT',),
    'PVD_IN': ('PWR_PVD_IN',),
    # H5, RM0481 62.4.1 has the name of other series
    'UCPD1_DB1': ('UCPD1_DBCC1',),
    'UCPD1_DB2': ('UCPD1_DBCC2',),
    # U5, clock of SAI, MDF and ADF, it is a signal of RCC (RM0456 table 112)
    'AUDIOCLK': ('RCC_AUDIOCLK',),
    # WBA, PTACONV drives them (RM0493 10.3)
    **{f'PTA_{name}': (f'PTACONV_{name}',) for name in (
        'ACTIVE', 'GRANT', 'PRIORITY', 'STATUS')},
    # WL, the supply of TCXO is turned on by RCC, others are for debugging of the radio
    'VDDTCXO': ('RCC_VDDTCXO',),
    **{f'{owner}-{name}': (f'{owner}_{name}',) for owner, names in (
        ('PWR', ('REGLP1S', 'REGLP2S', 'LDORDY')),
        ('RF', ('BUSY', 'DTB1', 'HSE32RDY', 'LDORDY', 'NRESET', 'SMPSRDY')),
        ('SUBGHZSPI', ('MISOOUT', 'MOSIOUT', 'NSSOUT', 'SCKOUT'))) for name in names},
    # WL3, manuals have them without the name of the radio or with SUBG
    **{f'MRSUBG_{name}': (f'MR_SUBG_{name}',) for name in (
        'ANTENNA_SWITCH', 'RX_CLOCK', 'RX_DATA', 'RX_SEQUENCE', 'TX_CLOCK', 'TX_DATA',
        'TX_SEQUENCE')},
    # WB0, the radio is more peripherals, so they have the same prefix as in WB and WL
    **{f'RADIO_{name}': (f'RF_{name}',) for name in (
        'ACTIVITY', 'RX_SEQUENCE', 'TX_SEQUENCE',
        *(f'ANTENNA_ID_{number}' for number in range(7)))},
    # one pin, RTC selects what is there
    'RTC_OUT_ALARM': ('RTC_OUT',),
    'RTC_OUT_CALIB': ('RTC_OUT',),
    # F1, it is controlled by BKP
    'RTC_TAMPER': ('BKP_TAMPER',),
    # full names as in manuals, some signals are in both interfaces
    **{f'ETH_{name}': (f'ETH_MII_{name}',) for name in (
        'COL', 'CRS', 'RX_CLK', 'RX_DV', 'RX_ER', 'RXD2', 'RXD3', 'TX_CLK',
        'TXD2', 'TXD3')},
    **{f'ETH_{name}': (f'ETH_MII_{name}', f'ETH_RMII_{name}') for name in (
        'RXD0', 'RXD1', 'TX_EN', 'TXD0', 'TXD1')},
    'ETH_REF_CLK': ('ETH_RMII_REF_CLK',),
    'ETH_CRS_DV': ('ETH_RMII_CRS_DV',),
    # N6, it has only one, too
    **{f'ETH1_{name}': (f'ETH_{name}',) for name in (
        'CLK', 'MDC', 'MDIO', 'PHY_INTN', 'PPS_OUT', 'TX_ER', 'RGMII_CLK125',
        'RGMII_GTX_CLK', 'RMII_CRS_DV', 'RMII_REF_CLK', 'MII_COL', 'MII_CRS', 'MII_RX_DV',
        'MII_RX_ER', 'MII_TX_CLK', 'RGMII_RX_CTL', 'RGMII_TX_CTL', 'MII_TX_EN', 'RMII_TX_EN',
        *(f'{interface}_RX_CLK' for interface in ('MII', 'RGMII')),
        *(f'{interface}_{direction}XD{number}' for interface in ('MII', 'RGMII')
          for direction in 'RT' for number in range(4)),
        *(f'RMII_{direction}XD{number}' for direction in 'RT' for number in range(2)))}}
# H7, both comparators are one input (DS12110 table 10, DS13313 table 8, DS13195 table 8)
_COMPARATORS = {
    f'TIM{timer}_{name}_COMP{number}': f'TIM{timer}_{name}_COMP12'
    for timer in (1, 8) for name in ('BKIN', 'BKIN2') for number in (1, 2)}
# states of the core and of domains in RM0433 table 47 and RM0468 table 43. RM0455 table 45
# has the ones of CubeMX
_POWER_STATES = {'PWR_CSTOP': 'PWR_CDSLEEP', 'PWR_NDSTOP2': 'PWR_D2PWREN'}
# RM0434 34.3 has one name for both pins, as in L4
_RTC_OUTPUTS = {'RTC_OUT1': 'RTC_OUT', 'RTC_OUT2': 'RTC_OUT'}
# WL3 and WB0, names of other series
_BREAKS = {f'TIM{timer}_BRK': f'TIM{timer}_BKIN' for timer in (16, 17)}
_I2S_CLOCKS = {f'I2S{number}_SCK': f'I2S{number}_CK' for number in (2, 3)}
# names in manuals which only some silicons have
_NAMES_BY_MANUAL = {
    'wl33': _BREAKS, 'wl3r': _BREAKS, 'wb05': _I2S_CLOCKS, 'wb07': _I2S_CLOCKS,
    'wb09': _I2S_CLOCKS,
    'h723': _COMPARATORS | _POWER_STATES, 'h747': _COMPARATORS | _POWER_STATES,
    'h7a3': _COMPARATORS, 'wb35': _RTC_OUTPUTS, 'wb55': _RTC_OUTPUTS,
    # only one bank of NAND (RM0351 16.7, RM0390 11.7)
    'l47x': {'FMC_NCE3': 'FMC_NCE', 'FMC_INT3': 'FMC_INT'},
    'f446': {'FMC_NCE3': 'FMC_NCE', 'FMC_INT3': 'FMC_INT'}}
# the same at one pin: {(table, pin, name): name in the manual}
_PIN_NAMES_BY_MANUAL = {
    # LCD_CAPA in RM0367 10.2.2
    ('l071', 'PB12', 'LCD_VLCD2'): 'LCD_VLCD1',
    # RM0455 50.3.2 and 50.3.3, RTC is newer than in other H7
    ('h7a3', 'PC13', 'RTC_OUT'): 'RTC_OUT1',
    ('h7a3', 'PB2', 'RTC_OUT'): 'RTC_OUT2',
    ('h7a3', 'PI8', 'RTC_OUT'): 'RTC_OUT2',
    # RM0530 5.7.3 and 5.7.12, CubeMX has there also the ones of PB8 to PB11
    **{('wb07', f'PA{number}', f'PWR_WKUP{number + 12}'): f'PWR_WKUP{number}'
       for number in range(8, 12)},
    # RM0529 table 7 and DS14210 table 8, I2C1_SDA in CubeMX is an error
    ('wb05', 'PB14', 'I2C1_SDA'): 'I2C1_SMBA', ('wb09', 'PB14', 'I2C1_SDA'): 'I2C1_SMBA',
    # DS14791 tables 18, 20 and 21, these pins don't have any alternate function, only the one of
    # the oscillator, which is there twice then
    ('n6', 'PH0', 'EVENTOUT'): 'RCC_OSC_IN', ('n6', 'PH1', 'EVENTOUT'): 'RCC_OSC_OUT'}

# functions without any number, although CubeMX has 0 or 14 (L1) for some of them
_ANALOG = re.compile(
    r'(SD)?ADC\d*_\w+|COMP\d_IN[PM]\w*|DAC\d?_OUT\d|OPAMP\d_V\w+'
    r'|RCC_(OSC\w+|CK_IN|LSCO|VDDTCXO)|PWR_(WKUP\d{0,2}|PVD_IN)'
    r'|RTC_(TAMP\d|TS|AF\d)|TAMP_OUT\d|VREF_OUT|\w+_VBUS|LCD_VLCD\d|UCPD\d_(DB)?CC\d'
    # WL3
    r'|DAC\d_VCMBUFF|LCSC_LC[ABT]')
# functions which have a number only in some silicons, or only at some pins
_SOMETIMES_ANALOG = re.compile(
    r'USB_D[PM]|(USB1_)?OTG_[FH]S_D[PM]|SWPMI1_IO|RTC_OUT\d?|RCC_LCO')
_ANALOG_IN_SERIES = {
    # touch sensing is only by analog switches of RI
    'l1': re.compile(r'TS_G\d+_IO\d|RTC_(REFIN|OUT)'),
    # AF0 of PB15 is SPI_MOSI
    'f0': re.compile(r'RTC_(REFIN|OUT)')}

# pins without EVENTOUT, by the table of pins or by the series
_WITHOUT_EVENTOUT = {
    # DS8626 table 9
    'f417': ('PC13', 'PC14', 'PC15', 'PI8'),
    # DS10002, DS8576 and DS8669 tables of alternate functions
    'l1': ('PH0', 'PH1', 'PH2'),
    # WB0 and WL3 have only AF0 to AF7, tables in their manuals don't have it at any pin
    **{table: tuple(f'P{port}{number}' for port in 'AB' for number in range(16))
       for table in ('wb05', 'wb07', 'wb09', 'wl33', 'wl3r')}}

# L4+ and L5 have them at the same pins as L476 (DS12023, DS12903, DS12737), CubeMX has only
# the ones with a comparator
_BREAK_INPUTS = {
    ('PA6', 'TIM1_BKIN'): 1, ('PA6', 'TIM8_BKIN'): 3, ('PA11', 'TIM1_BKIN2'): 2,
    ('PB6', 'TIM8_BKIN2'): 3, ('PB7', 'TIM8_BKIN'): 3, ('PB12', 'TIM1_BKIN'): 1,
    ('PC9', 'TIM8_BKIN2'): 1, ('PE14', 'TIM1_BKIN2'): 2, ('PE15', 'TIM1_BKIN'): 1}
# RM0041 7.3.8, CubeMX has it only at PB10 and without the field
_CEC_F100 = {
    ('PB8', 'CEC'): ('CEC_REMAP=NONE',), ('PB10', 'CEC'): ('CEC_REMAP=FULL',)}
# WB and WL, CubeMX has only the higher number of each pin
_BREAK_TWICE = {
    ('PA6', 'TIM1_BKIN'): (1, 12), ('PA11', 'TIM1_BKIN2'): (2, 12),
    ('PB12', 'TIM1_BKIN'): (1, 3)}
# tables of alternate functions in all datasheets of U5, CubeMX doesn't have any of them
_LPGPIO_PINS = {
    (pin, f'LPGPIO1_P{number}'): 11 for number, pin in enumerate((
        'PA1', 'PA3', 'PA6', 'PB1', 'PB10', 'PC2', 'PD13', 'PD2', 'PC10', 'PB0', 'PC12',
        'PB3', 'PB4', 'PE0', 'PE2', 'PE3'))}
# functions of peripherals which our data don't have: I3C1 of H7R and H7S has the address of I2C1.
# BOOT1 of N6 is only read by the boot ROM, as BOOT0 of others.
_LEFT_OUT = {'h7rs': re.compile(r'I3C1_\w+'), 'n6': re.compile(r'BOOT1')}
# numbers which CubeMX doesn't have, a tuple when the pin has the function at more of them
_FUNCTIONS_BY_MANUAL = {
    'f100x8': _CEC_F100, 'f100xc': _CEC_F100,
    # DS13293 and DS13105 table 21
    'wl': {
        ('PB4', 'NJTRST'): 0, ('PA2', 'RCC_LSCO'): 0, ('PA4', 'RTC_OUT2'): 0,
        ('PB3', 'RF_IRQ0'): 6, ('PB5', 'RF_IRQ1'): 6, ('PB8', 'RF_IRQ2'): 6,
        **_BREAK_TWICE},
    # DS11929 table 18
    'wb55': {
        ('PA2', 'RCC_LSCO'): 0, ('PC12', 'RCC_LSCO'): 6, ('PH3', 'RCC_LSCO'): 0,
        ('PB2', 'RTC_OUT'): 0, ('PD10', 'TRGIO'): 0, **_BREAK_TWICE},
    # DS11929 table 19 and DS13047 table 15, these MCUs don't have PB12
    'wb35': {
        ('PA2', 'RCC_LSCO'): 0, ('PH3', 'RCC_LSCO'): 0, ('PB2', 'RTC_OUT'): 0,
        ('PB0', 'RF_TX_MOD_EXT_PA'): 6, **_BREAK_TWICE},
    # DS13258 table 16 and DS13259 table 15, CubeMX has TSC_G3_IO1 only in WB15
    'wb15': {
        ('PA2', 'RCC_LSCO'): 0, ('PH3', 'RCC_LSCO'): 0, ('PA15', 'TSC_G3_IO1'): 9},
    # DS13313 table 8, CubeMX has other names of PC2, PC3 and PA5
    'h723': {
        ('PA4', 'PWR_D1PWREN'): 0, ('PA5', 'PWR_D2PWREN'): 0,
        ('PC2', 'PWR_CDSLEEP'): 0, ('PC3', 'PWR_CSLEEP'): 0,
        ('PC4', 'PWR_CDSLEEP'): 0, ('PC5', 'PWR_CSLEEP'): 0},
    # DS13195 table 9, at PI8 it is without a number
    'h7a3': {('PB2', 'RTC_OUT2'): 0},
    # DS14359 table 22 and DS14360 table 20, A16 and A17 are at another number there
    'h7rs': {('PF5', 'FMC_CLE'): 10, ('PF6', 'FMC_ALE'): 10},
    # ports without AFRL and AFRH have only AF0: DS9773 table 16, DocID022265
    # table 13
    'f031': {
        ('PF6', 'I2C1_SCL'): 0, ('PF7', 'I2C1_SDA'): 0, ('PA13', 'SWDIO'): 0},
    'f051': {
        ('PF6', 'I2C2_SCL'): 0, ('PF7', 'I2C2_SDA'): 0, ('PA13', 'SWDIO'): 0,
        ('PC5', 'TSC_G3_IO1'): 0},
    # GPIO_AF5_I2C1 in the HAL driver
    'f042': {('PB13', 'I2C1_SCL'): 5, ('PB14', 'I2C1_SDA'): 5},
    # DS12110 table 10, D2PWREN is there with another name in CubeMX
    'h747': {
        ('PB4', 'NJTRST'): 0, ('PC2', 'PWR_CDSLEEP'): 0,
        ('PC3', 'PWR_CSLEEP'): 0, ('PA4', 'PWR_D1PWREN'): 0,
        ('PA5', 'PWR_D2PWREN'): 0},
    # DS10002 table 9
    'l162xe': {('PF6', 'TIM5_ETR'): 2},
    # table of alternate functions in DS12903
    'l4p': {
        ('PA12', 'OCTOSPIM_P2_NCS'): 6, ('PB2', 'RTC_OUT2'): 0,
        **_BREAK_INPUTS},
    'l4rx': _BREAK_INPUTS,
    # DS14540 tables 14 and 15, DS14539 tables 15 and 16. These pins have ALE and CLE of NAND
    # without A17 and A16
    'h52x': {('PC7', 'TRGIO'): 0, ('PC8', 'FMC_ALE'): 11, ('PC9', 'FMC_CLE'): 11},
    # DS14258 table 16 and DS14121 table 17
    'h56x': {('PC8', 'FMC_ALE'): 11, ('PC9', 'FMC_CLE'): 11},
    # tables of alternate functions in DS15168 and DS15167, neither RM0481 nor CubeMX has 10BT1S
    'h54x': {
        ('PC8', 'FMC_ALE'): 11, ('PC9', 'FMC_CLE'): 11,
        ('PA0', 'ETH_10BT1S_ED'): 12, ('PD5', 'ETH_10BT1S_ED'): 11,
        ('PD10', 'ETH_10BT1S_ED'): 10, ('PB2', 'ETH_10BT1S_RX'): 8,
        ('PC4', 'ETH_10BT1S_RX'): 10, ('PD8', 'ETH_10BT1S_RX'): 10,
        ('PE4', 'ETH_10BT1S_RX'): 7, ('PA5', 'ETH_10BT1S_TX'): 12,
        ('PD3', 'ETH_10BT1S_TX'): 11, ('PD9', 'ETH_10BT1S_TX'): 10,
        ('PG7', 'ETH_10BT1S_TX'): 10},
    # DS12737 and DS12736 tables 22 and 23
    'l55x': {
        ('PB5', 'UART5_CTS'): 8, ('PB7', 'UART4_CTS'): 8,
        ('PC2', 'TSC_G3_IO1'): 9, ('PC3', 'TSC_G1_IO4'): 9, **_BREAK_INPUTS},
    # DS14217 tables 26 and 28, DS14216 tables 27 and 29
    'u53x': {
        ('PG15', 'DCMI_D13'): 10, ('PG15', 'PSSI_D13'): 10, **_LPGPIO_PINS},
    # DS13737 tables 26 and 28, DS13086 tables 27 and 29: pins of USB are additional functions
    'u5x': {
        ('PA11', 'OTG_FS_DM'): None, ('PA12', 'OTG_FS_DP'): None, **_LPGPIO_PINS},
    'u59x': _LPGPIO_PINS, 'u5fg': _LPGPIO_PINS,
    # DS14830 and DS14861 table 23, CubeMX has it only at PC9
    'u37x': {('PA13', 'USB_NOE'): 10},
    # DS14791 table 21, CubeMX doesn't have this signal of NAND at all
    'n6': {('PA7', 'FMC_RNB'): 12, ('PC2', 'FMC_RNB'): 14, ('PE4', 'FMC_RNB'): 12}}
# WB0 and WL3, CubeMX has only one number of SWD. RTC_OUT at PA8 is AF1 in RM0529 and RM0505
# table 7 and in the HAL driver, datasheets have it as an additional function. RCC_LCO at PA10
# is turned on in RCC, it isn't an alternate function
_WB05_BY_MANUAL = {
    ('PA2', 'SWDIO'): (0, 5, 7), ('PA3', 'SWCLK'): (0, 5, 7), ('PA8', 'RTC_OUT'): 1,
    ('PA10', 'RCC_LCO'): None, ('PB14', 'I2C1_SMBA'): 0}
# RM0511 tables 8 and 9, DS15018 tables 5 and 6
_WL3_BY_MANUAL = {
    ('PA2', 'SWDIO'): (0, 5), ('PA3', 'SWCLK'): (0, 5), ('PA8', 'RTC_OUT'): 0,
    ('PA8', 'RTC_TAMP1'): 0, ('PA8', 'RTC_TS'): 0, ('PA9', 'RTC_OUT'): 2,
    ('PA10', 'RCC_LCO'): None}
_FUNCTIONS_BY_MANUAL |= {
    'wb05': _WB05_BY_MANUAL, 'wb09': _WB05_BY_MANUAL,
    # RM0530 tables 7 and 8. Functions without a number are selected by PWR.IOXCFG (5.7.15)
    'wb07': {
        ('PA2', 'SWDIO'): (0, 5, 7), ('PA3', 'SWCLK'): (0, 5, 7), ('PA12', 'SWDIO'): 1,
        ('PA13', 'SWCLK'): 1, ('PA2', 'TIM1_BKIN'): 2, ('PA14', 'TIM1_BKIN'): 4,
        ('PB12', 'TIM1_BKIN'): 3, ('PB11', 'TIM1_CH4N'): 4, ('PB15', 'TIM1_CH4N'): 3,
        ('PB1', 'ADC1_PDM_CLK'): 1, ('PB2', 'ADC1_PDM_DATA'): 1, ('PB4', 'ADC1_PDM_DATA'): 3,
        ('PB5', 'ADC1_PDM_CLK'): 3, ('PB12', 'ADC1_PDM_DATA'): 2, ('PB13', 'ADC1_PDM_CLK'): 2,
        ('PA4', 'RTC_OUT'): None, ('PA5', 'RCC_LCO'): None, ('PA6', 'RCC_LCO'): None,
        ('PA9', 'RCC_LCO'): None},
    # LC_ACTIVITY isn't in CubeMX, and I2S isn't there in WL31
    'wl33': {
        **_WL3_BY_MANUAL, ('PB11', 'LCSC_ACTIVITY'): 2,
        ('PA2', 'I2S3_MCK'): 3, ('PA3', 'I2S3_CK'): 3, ('PA9', 'I2S3_WS'): 3,
        ('PA10', 'I2S3_MCK'): 3, ('PA11', 'I2S3_SD'): 3, ('PB5', 'I2S3_WS'): 3,
        ('PB6', 'I2S3_CK'): 3, ('PB7', 'I2S3_SD'): 3},
    'wl3r': _WL3_BY_MANUAL}
# the same, but only in MCUs with two cores. State of Cortex-M4 of H745, DS12923 table 10
_FUNCTIONS_OF_TWO_CORES = {
    'h747': {('PC4', 'PWR_C2DSLEEP'): 0, ('PC5', 'PWR_C2SLEEP'): 0}}


def _version(mcu):
    """Version of GPIO in CubeMX, the last one when packages differ

    Packages of one MCU can have two of them (L151xC), but with the same numbers.
    """
    return max(
        item.get('Version') for tree in mcu.pin_trees
        for item in tree.iter(f'{_XMLNS}IP') if item.get('Name') == 'GPIO')


def table_name(mcu):
    """Name of the table of pins which the MCU uses"""
    version = _version(mcu)
    name = (version if mcu.pack else _VERSION.fullmatch(version)[1]).lower()
    return _TABLE_NAMES.get(name, name)


def _signal(name):
    """Signal of CubeMX, FRSTX of UCPD has a number of CC only in some of its files"""
    return re.sub(r'(_FRSTX)\d$', r'\1', name)


def _spdif_from_zero(numbers):
    """Numbers with inputs of SPDIFRX from 0, as all lists of packages have them

    Only the file of H7A3 has them from 1.
    """
    inputs = {key for key in numbers if re.fullmatch(r'SPDIFRX1?_IN\d', key[1])}
    if any(signal.endswith('0') for _, signal in inputs):
        return numbers
    return {
        (key[0], f'{key[1][:-1]}{int(key[1][-1]) - 1}') if key in inputs else key:
        number for key, number in numbers.items()}


def _find(numbers, pin, signal):
    """Number of a signal, some pins of H72x have it with another name"""
    for theirs, other in (
            ('', ''), ('USB_OTG_', 'OTG_'), ('ETH_', 'ETH_MII_')):
        key = pin, other + signal.removeprefix(theirs)
        if signal.startswith(theirs) and key in numbers:
            return numbers[key]
    return None


@functools.cache
def _numbers(directory, version):
    """Dict {(pin, signal of CubeMX): number}, and the same with comparators

    TIM1_BKIN of L4+ has GPIO_AF12_TIM1_COMP1, the input is TIM1_BKIN_COMP1 in L476.
    """
    result = {}
    comparators = {}
    root = ET.parse(directory / 'IP' / f'GPIO-{version}_Modes.xml').getroot()
    for pin in root.iter(f'{_XMLNS}GPIO_Pin'):
        name = _PIN_NAME.match(pin.get('Name'))
        for signal in pin.iter(f'{_XMLNS}PinSignal'):
            for item in signal.iter(f'{_XMLNS}SpecificParameter'):
                if item.get('Name') != 'GPIO_AF' or not name:
                    continue
                for value in item.iter(f'{_XMLNS}PossibleValue'):
                    key = name[0], _signal(signal.get('Name'))
                    result[key] = int(_NUMBER.match(value.text)[1])
                    comparator = re.search(r'_TIM\d+(_COMP\d)$', value.text)
                    if comparator and re.search(r'_BKIN2?$', key[1]):
                        comparators[key] = comparator[1]
    return _spdif_from_zero(result), comparators


@functools.cache
def _remaps(directory, version):
    """Dict {(pin, signal of CubeMX): list of settings FIELD=CONSTANT}, only F1

    Macros of the HAL driver say which value it is, names like TIM1_REMAP2 have only
    the order. Pins after reset don't have any macro.
    """
    result = {}
    root = ET.parse(directory / 'IP' / f'GPIO-{version}_Modes.xml').getroot()
    for pin in root.iter(f'{_XMLNS}GPIO_Pin'):
        name = _PIN_NAME.match(pin.get('Name'))
        for signal in pin.iter(f'{_XMLNS}PinSignal'):
            for block in signal.iter(f'{_XMLNS}RemapBlock'):
                macros = [
                    item.text for item in block.iter(f'{_XMLNS}PossibleValue')]
                if macros:
                    field, value = _REMAP_MACRO.fullmatch(macros[0]).groups()
                    # CAN is the first one of two
                    is_can = field == 'CAN1'
                    value = (_CAN_REMAPS if is_can else _REMAPS)[value]
                else:
                    field, value = block.get('Name').partition('_')[0], 'NONE'
                    field = _REMAP_FIELDS.get(field, field)
                result.setdefault((name[0], signal.get('Name')), []).append(
                    f'{field}_REMAP={value}')
    return result


def _remap_fields(peripherals):
    """Fields of AFIO which the MCU has, without the ones of missing peripherals"""
    if 'AFIO' not in peripherals:
        return set()
    afio = peripherals['AFIO']
    return {
        field.name for register in afio.block.select(afio.features)
        for field in register.fields}


def _remapped(settings, fields):
    """Settings of one function as in a table of pins, or None without any field

    Function which a missing field would move there isn't at the pin, it is False.
    SPI3 of F103 can't be moved, although CubeMX has it.
    """
    known = [item for item in settings if item.partition('=')[0] in fields]
    if known:
        return tuple(known)
    return None if any(item.endswith('=NONE') for item in settings) else False


def _names(signal, table, peripherals):
    """Our names of a signal of CubeMX, most of them have only one"""
    name = re.sub(r'^(SYS|DEBUG)_', '', signal)
    if table.startswith('u0') and name.startswith('JT'):
        # Cortex-M0+ has only SWD
        return tuple(
            item for item in _NAMES.get(name, ())
            if not item.startswith(('JT', 'TRACE')))
    if name in _NAMES:
        return _NAMES[name]
    name = re.sub(r'^(WKUP\d*)$', r'PWR_\1', name)
    name = re.sub(r'^RCC_MCO_(\d)$', r'RCC_MCO\1', name)
    # only G0 has them so, RM0444 has BKIN in 21.3 and other series, too
    name = re.sub(r'^(TIM\d+)_BK(2?)$', r'\1_BKIN\2', name)
    name = re.sub(r'^(RTC_)?TAMP_IN(\d)$', r'RTC_TAMP\2', name)
    name = name.replace('CRS1_', 'CRS_')
    name = name.replace('_ext_', 'EXT_').upper()
    # SPDIFRX_IN1 to IN4 in RM0390 and RM0433, inputs from 0 in CubeMX
    match = re.fullmatch(r'SPDIFRX1?_IN(\d)', name)
    if match:
        name = f'SPDIFRX_IN{int(match[1]) + 1}'
    for theirs, ours in (
            ('DSIHOST', 'DSI'), ('USB_OTG_HS', 'USB1_OTG_HS'),
            ('USB_OTG_HS', 'OTG_HS'), ('USB_OTG_FS', 'USB2_OTG_FS'),
            ('USB_OTG_FS', 'OTG_FS'), ('ADC', 'ADC1'), ('DAC', 'DAC1'),
            ('DAC1', 'DAC'), ('HRTIM', 'HRTIM1'), ('QUADSPI1', 'QUADSPI'),
            ('CAN', 'CAN1')):
        if (name.startswith(f'{theirs}_') and theirs not in peripherals
                and ours in peripherals):
            name = ours + name.removeprefix(theirs)
            break
    return (_NAMES_BY_MANUAL.get(table, {}).get(name, name),)


def _number(function, number, series):
    """Number of the function, None when it doesn't have any"""
    analog = _ANALOG_IN_SERIES.get(series)
    if _ANALOG.fullmatch(function) or analog and analog.fullmatch(function):
        return None
    return number


def functions(mcu, peripherals):
    """Dict {pin: {function: number or None}} of all packages of one MCU

    Peripherals are the ones of our chip. Pin with one function at more numbers in
    CubeMX is an error. Only WB and WL have it (TIM1_BKIN) and only by datasheets, it is
    a tuple of numbers. F1 has a tuple of settings instead of the number.
    """
    table = table_name(mcu)
    left_out = _LEFT_OUT.get(table)
    is_f1 = mcu.series == 'f1'
    fields = _remap_fields(peripherals) if is_f1 else set()
    result = {}
    for tree in mcu.pin_trees:
        version = next(
            item.get('Version') for item in tree.iter(f'{_XMLNS}IP')
            if item.get('Name') == 'GPIO')
        if is_f1:
            comparators = {}
            numbers = {
                key: _remapped(settings, fields) for key, settings
                in _remaps(mcu.pin_directory, version).items()}
        elif mcu.pack:
            comparators = {}
            numbers = {
                (pin, _signal(name)): number for (pin, name), number
                in _pack.numbers(tree, _PIN_NAME).items()}
        else:
            numbers, comparators = _numbers(mcu.pin_directory, version)
        for item in tree.iter(f'{_XMLNS}Pin'):
            match = _PIN_NAME.match(item.get('Name'))
            if not match:
                continue
            pin = result.setdefault(match[0], {})
            # it isn't in lists of packages
            signals = {'EVENTOUT'} if (match[0], 'EVENTOUT') in numbers else set()
            signals.update(
                _signal(signal.get('Name')) for signal in item.iter(f'{_XMLNS}Signal'))
            for signal in sorted(signals):
                if (_SKIPPED.fullmatch(signal)
                        or left_out and left_out.fullmatch(signal)
                        or numbers.get((match[0], signal)) is False):
                    continue
                for name in _names(signal, table, peripherals):
                    name = _PIN_NAMES_BY_MANUAL.get(
                        (table, match[0], name), name)
                    name += comparators.get((match[0], signal), '')
                    number = _number(
                        name, _find(numbers, match[0], signal), mcu.series)
                    if pin.setdefault(name, number) != number:
                        # RTC_OUT has it only at some pins
                        if None not in (pin[name], number):
                            raise ValueError(
                                f"{mcu.name}: {match[0]} has {name} twice")
                        pin[name] = max(
                            pin[name], number, key=lambda item: item is None)
    # AFIO.EVCR selects one pin of F1 for it, it can be any of PA0 to PE15
    if not is_f1 and not any('EVENTOUT' in pin for pin in result.values()):
        # CubeMX doesn't have it in some series, it is AF15 in all their manuals
        # (RM0038, RM0090, RM0368, RM0383, RM0386, RM0390, RM0433)
        without = _WITHOUT_EVENTOUT.get(table, _WITHOUT_EVENTOUT.get(mcu.series, ()))
        for name, pin in result.items():
            if name not in without:
                pin['EVENTOUT'] = 15
    by_manual = _FUNCTIONS_BY_MANUAL.get(table, {})
    if mcu.core:
        by_manual = by_manual | _FUNCTIONS_OF_TWO_CORES.get(table, {})
    for (name, function), number in by_manual.items():
        if name in result:
            result[name][function] = number
    for name, pin in result.items():
        for function in pin:
            channel = f"{function.removesuffix('_ETR')}_CH1"
            if (pin[function] is None and function.endswith('_ETR')
                    and channel in pin):
                # TIM2_CH1_ETR in datasheets of L1
                pin[function] = pin[channel]
        if name == 'PC13' and 'RTC_OUT' in pin:
            # RTC takes this pin without GPIO
            pin['RTC_OUT'] = None
    return result


def problems(table):
    """Functions which should have a number, but no source has it"""
    return [
        f'{pin}.{function}' for pin, items in table.items()
        for function, number in items.items()
        if number is None and not _ANALOG.fullmatch(function)
        and not _SOMETIMES_ANALOG.fullmatch(function)
        and not any(
            pattern.fullmatch(function)
            for pattern in _ANALOG_IN_SERIES.values())]


def merged(tables):
    """One table of more MCUs with the same silicon"""
    result = {}
    for table in tables:
        for pin, items in table.items():
            for function, number in items.items():
                if result.setdefault(pin, {}).setdefault(
                        function, number) != number:
                    raise ValueError(f"{pin} has {function} at two numbers")
            result.setdefault(pin, {})
    return result


def _ports(pins):
    """Patterns of missing pins: PD0, PD1 and PD3 are PD[013]"""
    ports = collections.defaultdict(lambda: ([], []))
    for pin in sorted(pins, key=_pin_key):
        number = pin[2:]
        ports[pin[:2]][len(number) - 1].append(number[-1])
    result = []
    for port, (ones, tens) in ports.items():
        for start, digits in ((port, ones), (f'{port}1', tens)):
            if len(digits) == 1:
                result.append(start + digits[0])
            elif digits:
                is_range = len(digits) > 2 and int(digits[-1]) - int(
                    digits[0]) == len(digits) - 1
                result.append(
                    f'{start}[{digits[0]}-{digits[-1]}]' if is_range
                    else f"{start}[{''.join(digits)}]")
    return result


def missing(table, ours, peripherals):
    """Patterns of what the table has and the MCU doesn't have

    Functions of peripherals which the MCU doesn't have are missing without them.
    Whole port, whole peripheral, function at all pins, or only at one of them.
    """
    absent = {pin for pin in table if pin not in ours}
    result = []
    for port in sorted({pin[:2] for pin in absent}):
        if f'GPIO{port[1]}' not in peripherals:
            continue
        pins = {pin for pin in table if pin[:2] == port}
        result += [f'{port}*'] if pins <= absent else _ports(pins & absent)
    has, left = set(), collections.defaultdict(list)
    for pin, items in table.items():
        for function in items:
            if pin in absent or _pin.owner(function, peripherals) is None:
                continue
            if function in ours[pin]:
                has.add(function)
            else:
                left[function].append(pin)
    used = {function.split('_')[0] for function in has}
    for function, pins in sorted(left.items()):
        group = function.split('_')[0]
        if function in has:
            result += [f'{pin}.{function}' for pin in sorted(pins, key=_pin_key)]
        elif group in used or '_' not in function:
            result.append(function)
        elif f'{group}_*' not in result:
            result.append(f'{group}_*')
    return result


def chip_pins(mcu, peripherals):
    """Table [pins] of a chip, None when its silicon doesn't have a table yet

    Peripherals are a dict {name: Peripheral}. Functions which the shared table
    doesn't have are an error, it must be written again (or changed by hand).
    """
    name = table_name(mcu)
    data = _reader.Data()
    if ('stm32', name) not in data.pin_table_names():
        return None
    table = data.pin_table('stm32', name)
    ours = functions(mcu, peripherals)
    for pin, items in ours.items():
        for function, number in items.items():
            if _pin.owner(function, peripherals) is None:
                continue
            if table.get(pin, {}).get(function, number) != number or (
                    function not in table.get(pin, {})):
                raise ValueError(
                    f"{mcu.name}: {pin}.{function} isn't in the table {name}")
    result = {'table': name}
    patterns = missing(table, ours, peripherals)
    if patterns:
        result['missing'] = patterns
    return result


def _pin_key(pin):
    return pin[:2], int(pin[2:])


def _numbers_of(number):
    """Tuple of numbers of a function, it is empty for an analog one"""
    if number is None:
        return ()
    return number if isinstance(number, tuple) else (number,)


def _selection_key(item):
    """Functions are sorted by the first number, then by name, analog ones are last"""
    function, number = item
    first = next(iter(_numbers_of(number)), 0)
    return number is None, first if isinstance(first, int) else 0, function


def _selection_text(number):
    """Number, list of them, settings or true in TOML"""
    if number is None:
        return 'true'
    if isinstance(number, tuple):
        return json.dumps(number[0] if len(number) == 1 else number)
    return str(number)


def table_text(version, table, compared=None, pack=None):
    """Table of pins in TOML, functions are sorted by their numbers

    Compared are datasheets with which the table was compared. Pack is its name, when the
    table isn't from STM32_open_pin_data.
    """
    lines = []
    port = 'PA'
    for pin in sorted(table, key=_pin_key):
        if pin[:2] != port:
            lines.append('')
            port = pin[:2]
        items = ', '.join(
            f"{function} = {_selection_text(number)}"
            for function, number in sorted(
                table[pin].items(), key=_selection_key))
        lines.append(f"{pin} = {{ {items} }}" if items else f'{pin} = {{}}')
    return _LICENSE.format(
        source=f"packages with {version} in Descriptors/pinout of the pack {pack}" if pack
        else f"GPIO-{version}_Modes.xml and packages in STM32_open_pin_data",
        compared=f"Numbers were compared with {compared}." if compared
        else "It wasn't compared with any datasheet.") + '\n'.join(lines) + '\n'


def _write_tables():
    """Write all tables which nobody has changed, return lines of the report"""
    # the importer needs this module, too
    from tools import importer
    data = _reader.Data()
    groups = collections.defaultdict(list)
    for name in data.chip_names():
        mcu = importer.find_mcu(name)
        groups[table_name(mcu)].append(
            (mcu, data.chip(name, pins=False).peripherals))
    report = []
    known = {name for _, name in data.pin_table_names()}
    _DIRECTORY.mkdir(exist_ok=True)
    for name, chips in sorted(groups.items()):
        table = merged(functions(*chip) for chip in chips)
        # what no chip has is an unknown name, or a chip doesn't have what it should
        report += [
            f"{name}: {pin}.{function} has no peripheral"
            for pin, items in table.items() for function in items
            if all(
                _pin.owner(function, peripherals) is None
                for _, peripherals in chips)]
        if chips[0][0].series != 'f1':
            report += [
                f"{name}: {item} has no number" for item in problems(table)]
        path = _DIRECTORY / f'{name}.toml'
        if name in known and not data.is_pin_table_imported('stm32', name):
            if data.pin_table('stm32', name) != table:
                report.append(f"{name}: reviewed, not written, it is different")
            continue
        path.write_text(table_text(
            _version(chips[0][0]), table, _COMPARED.get(name), chips[0][0].pack))
        report.append(
            f"{name}: {len(table)} pins, {sum(map(len, table.values()))}"
            " functions")
    return report


# datasheets

_WORD = re.compile(
    r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">'
    r'(.*?)</word>')
_COLUMN = re.compile(r'AF(?:IO)?(\d+)')
_ROW = re.compile(r'(P[A-Q]\d{1,2})(?:$|[-/(].*)')
# other names in datasheets: ours, theirs
_DATASHEET_NAMES = (
    (r'^USB[12]_OTG_', 'OTG_'), (r'^HRTIM1_', 'HRTIM_'), (r'^LTDC_', 'LCD_'),
    (r'^RCC_', ''), (r'^PWR_', ''), (r'^PWR_CD?', 'C1D'), (r'^PWR_C', 'C1'),
    (r'^SDMMC1_', 'SDMMC_'), (r'^SWPMI1_', 'SWPMI_'), (r'^DFSDM1_', 'DFSDM_'),
    (r'^SPDIFRX_', 'SPDIFRX1_'), (r'^SPDIFRX_IN', 'SPDIF_RX'),
    (r'^TRACECLK$', 'TRACECK'), (r'^LCD_SEG', 'SEG'), (r'^LCD_COM', 'COM'),
    (r'^(TIM\d+)_ETR$', r'\1_CH1_ETR'), (r'^I2S(\d)EXT_SD$', r'I2S\1EXT'),
    (r'^USART', 'UART'), (r'^TIMX_', 'TIMX'), (r'^FSMC_NL$', 'NADV'),
    (r'^FSMC_', ''), (r'^PWR_CD', 'PWR_DEEP'), (r'^PWR_CS', 'PWR_S'),
    # the same signal, only newer datasheets have both names
    (r'^(USART\d+)_NSS$', r'\1_CTS'), (r'^SPI(\d)_NSS$', r'SPI\1_SS'),
    (r'^SAI(\d)_MCLK_', r'SAI\1_MCK_'), (r'^SAI(\d)_D(\d)$', r'SAI\1_PDM_DI\2'),
    (r'^FMC_SDN', 'FMC_N'), (r'^TRGIO$', 'TRIG_INOUT'),
    (r'^TRG(IO?)N?$', r'DBTRG\1'), (r'^TRGOUT$', 'DBTRGO'),
    # WB0 and WL3
    (r'^((LP)?US?ART)1_', r'\1_'), (r'^ADC1_PDM_', 'PDM_'), (r'^RF_', 'RADIO_RF_'),
    (r'^RF_', 'RADIO_'), (r'^MR_SUBG_', 'SUBG_'), (r'^MR_SUBG_', ''), (r'^LCSC_', 'LC_'),
    (r'^(TIM1[67])_BKIN$', r'\1_BRK'), (r'^(TIM1[67])_BKIN$', r'\1_BK'),
    (r'^TIM1_BKIN', 'TIM_BKIN'), (r'^I2S(\d)_CK$', r'I2S\1_SCK'))


def _columns(words):
    """Columns AF0 to AF15 of a page: (list of (x, number), y)"""
    rows = collections.defaultdict(list)
    for word in words:
        match = _COLUMN.fullmatch(word[4])
        if match:
            rows[round(word[1] / 6)].append((word, int(match[1])))
    if not rows:
        return [], 0
    top = max(rows.values(), key=len)[0][0][1]
    # some numbers can be a bit lower than others, title of the table has AF0, too
    near = sorted(
        (item for row in rows.values() for item in row
         if abs(item[0][1] - top) < 24),
        key=lambda item: -abs(item[0][1] - top))
    return sorted(
        {number: (word[0] + word[2]) / 2 for word, number in near}.items(),
        key=lambda item: item[1]), top


def _page(words, cells):
    """Add functions of one page to dict {(pin, number): list of words}"""
    columns, top = _columns(words)
    if len(columns) < 2:
        return
    pins = [
        ((word[1] + word[3]) / 2, (word[0] + word[2]) / 2, match[1])
        for word in words for match in [_ROW.fullmatch(word[4])]
        if match and word[0] < columns[0][1] and word[1] > top]
    if len(pins) < 2:
        return
    # the column with names of pins, others can be in notes
    middle = 12 * collections.Counter(
        round(x / 12) for _, x, _ in pins).most_common(1)[0][0]
    pins = sorted((y, name) for y, x, name in pins if abs(x - middle) < 18)
    if not pins:
        return
    gap = min(
        second[1] - first[1] for first, second in zip(columns, columns[1:]))
    last = pins[-1][0] + (
        0.75 * (pins[-1][0] - pins[-2][0]) if len(pins) > 1 else 9)
    for _, name in pins:
        for number, _ in columns:
            cells.setdefault((name, number), [])
    for left, upper, right, lower, text in words:
        x, y = (left + right) / 2, (upper + lower) / 2
        if (not max(pins[0][0] - 14, top + 4) < y <= last
                or x < columns[0][1] - 0.6 * gap or _ROW.fullmatch(text)):
            continue
        number, center = min(columns, key=lambda item: abs(item[1] - x))
        if abs(center - x) <= 0.75 * gap:
            name = min(pins, key=lambda item: abs(item[0] - y))[1]
            cells[name, number].append((round(upper), left, text))


def datasheet(path, pages=None):
    """Alternate functions in a datasheet: dict {(pin, number): text}

    Pages are the first and the last one, for a datasheet which has more tables.
    """
    options = ['-f', str(pages[0]), '-l', str(pages[1])] if pages else []
    text = subprocess.run(
        ['pdftotext', '-bbox', *options, path, '-'], check=True,
        capture_output=True).stdout.decode(errors='replace')
    cells = {}
    for page in text.split('<page ')[1:]:
        _page([
            (*map(float, word[:4]), html.unescape(word[4]))
            for word in _WORD.findall(page)], cells)
    return {
        key: ''.join(item[2] for item in sorted(words))
        for key, words in cells.items()}


def _plain(text):
    return re.sub(r'[^A-Z0-9]', '', re.sub(r'\(\d\)', '', text.upper()))


def _is_in(function, text):
    """True if a cell of a datasheet has the function, maybe by another name"""
    names = [function] + [
        re.sub(pattern, other, function) for pattern, other in _DATASHEET_NAMES]
    peripheral, _, signal = function.partition('_')
    return any(_plain(name) in text for name in names) or (
        # USART2_CK/I2S2_CK, or SPI1_MISO/MOSI
        bool(signal) and _plain(peripheral) in text and _plain(signal) in text)


def compare_datasheet(pins, cells):
    """Lines with differences, cells are from datasheet()"""
    result = []
    numbers = collections.defaultdict(list)
    ours = [
        (pin, function, number) for pin, items in pins.items()
        for function, selection in items.items()
        for number in _numbers_of(selection)]
    for pin, function, number in ours:
        numbers[pin, number].append(function)
        text = cells.get((pin, number))
        if text is None:
            result.append(f"{pin}.{function} = {number}: not in the table")
        elif not _is_in(function, _plain(text)):
            result.append(
                f"{pin}.{function} = {number}: '{text}' in the datasheet")
    for (pin, number), text in sorted(cells.items()):
        if _plain(text) and pin in pins and (pin, number) not in numbers:
            result.append(f"{pin} = {number}: only '{text}' in the datasheet")
    missing_pins = {pin for pin, _ in cells} - pins.keys()
    if missing_pins:
        result.append(
            "pins only in the datasheet:"
            f" {' '.join(sorted(missing_pins, key=_pin_key))}")
    return result


def main():
    parser = argparse.ArgumentParser(
        prog='python3 -m tools.pins',
        description="Tables of pins from STM32_open_pin_data")
    parser.add_argument('--datasheet', help="compare with this PDF file")
    parser.add_argument(
        '--pages', nargs=2, type=int, metavar=('FIRST', 'LAST'),
        help="only these pages of it, when it has a table for each MCU")
    parser.add_argument(
        '--chip', action='store_true', help="print [pins] of chips")
    parser.add_argument(
        '--ignore', action='append', default=[],
        help="pattern of lines which aren't printed: '*EVENTOUT*'")
    parser.add_argument('chips', nargs='*')
    args = parser.parse_args()
    if not args.chips:
        if args.datasheet or args.chip:
            parser.error("which chips?")
        print('\n'.join(_write_tables()))
        return 0
    data = _reader.Data()
    if args.datasheet:
        cells = datasheet(args.datasheet, args.pages)
        for name in args.chips:
            lines = [
                line for line in compare_datasheet(data.chip(name).pins, cells)
                if not any(
                    fnmatch.fnmatchcase(line, item) for item in args.ignore)]
            print('\n  '.join(
                [f"{name}: {len(cells)} cells, {len(lines)} differences",
                 *lines]))
        return 0
    from tools import importer
    for name in args.chips:
        table = chip_pins(
            importer.find_mcu(name), data.chip(name, pins=False).peripherals)
        print(f'# {name}\n[pins]')
        for key, value in (table or {}).items():
            print(f'{key} = {json.dumps(value)}')
    return 0


if __name__ == '__main__':
    sys.exit(main())

"""Import of STM32 MCUs which nobody has described by hand

One MCU is one CMSIS device header of ST. Each of its peripherals gets a block
which is already described and used by another chip (reference). Three sources
say which one, always as a difference between the MCU and the reference, so known
errors of the sources, which both of them have, don't matter:

    SVD         registers and bits of fields of the instance, one file can be
                shared by more MCUs
    header      registers and bits of macros of its type, shared by all
                instances
    versions    name and version of the peripheral in STM32_open_pin_data

The newest series (C5, G5, H7P) aren't in STM32_open_pin_data, their pins and DEV_ID are
from the pack of ST (tools/pack.py), without versions.

Optional parts of the block (features) are the ones of the reference, changed
when registers and bits of such a part appeared or disappeared in the sources.
What none of the sources says (features which only instances differ in, meaning
of constants) is as in the most similar MCU.

Peripheral which differs too much from all blocks isn't imported. It is listed in
the comment of the chip, which is then `incomplete`, and needs a new block made by
hand (tools/draft.py).

Usage:
    python3 -m tools.importer STM32F4           import all MCUs of a series
    python3 -m tools.importer STM32F405         or only some of them
    python3 -m tools.importer --dry-run F4      only print what would be done
    python3 -m tools.importer --check           hide each described chip, import
                                                it and compare with our data
    python3 -m tools.importer --check STM32F407 only one of them

Only chips with `imported = true` are written again. The ones made by hand and the
ones with `imported = "changed"` (somebody has fixed them) never.

Sources are looked for next to this repository: ../svd-stm32/svd and ../_sources.
"""

import argparse
import collections
import dataclasses
import fnmatch
import functools
import json
import pathlib
import re
import sys
import textwrap
import tomllib
import xml.etree.ElementTree as ET
from concurrent import futures

from io_data import export as _export
from io_data import reader as _reader
from io_data import svd as _svd
from tools import compare as _compare
from tools import header as _header
from tools import pack as _pack
from tools import pins as _pins
from tools import series as _series

_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
_SVD_DIR = _ROOT / 'svd-stm32' / 'svd'
_SOURCES = _ROOT / '_sources'
_PINS = _SOURCES / 'STM32_open_pin_data' / 'mcu'
_BY_MANUAL = (
    pathlib.Path(__file__).resolve().parent.parent / 'docs' / 'import')
# names of files: memories.toml is for more series, memories_f1.toml only for one
_REQUESTS = 'dma_requests'
_MEMORIES = 'memories'

# stm32f303xc.h, stm32l152xba.h, stm32f410cx.h, stm32wba52xx.h, stm32wb05.h
_HEADER_NAME = re.compile(
    r'stm32(wba\d[0-9a-wyz]|w[bl][0-9a-wyz]{2}|[a-z]\d[0-9a-z]\d)([0-9a-z]{2,3})?')
# headers with another name than their MCUs have
_SHARED_HEADERS = {
    'stm32f769xx': ('F768', 'F769'), 'stm32f779xx': ('F778', 'F779'),
    'stm32wl3xx': ('WL30', 'WL31', 'WL33'), 'stm32wl3rx': ('WL3R',)}
_LINE = r'WBA\d\w|\w{4}'
# STM32F303CB, STM32L151CB-A, STM32WBA52CG
_DEVICE = re.compile(rf'STM32({_LINE})(\w)(\w)(?:-([AXQ]))?')
# STM32F303C(B-C)Tx, STM32L151C(6-8-B)TxA
_PIN_DEVICE = re.compile(
    rf'STM32({_LINE})(\w)(?:\(([^)]+)\)|(\w))\w*?x([A-Z]?)')
# series which can't be found by the first two letters of the line (F3), or which has
# other names of directories: {series: (pattern of the line, directory of headers in
# _SOURCES, directory of SVD files)}
_SERIES = {
    'h7rs': (r'H7[RS]', 'cmsis-device-h7rs', 'STM32H7'),
    'h7p': (r'H7P', 'stm32h7pxx-dfp', 'STM32H7P'),
    'l4plus': (r'L4[P-S]', 'cmsis-device-l4', 'STM32L4PLUS'),
    'wba': (r'WBA', 'cmsis-device-wba', 'STM32WBA'),
    'wb0': (r'WB0', 'cmsis-device-wb0', 'STM32WB0'),
    'wl3': (r'WL3', 'cmsis-device-wl3', 'STM32WL'),
    'c5': (r'C5', 'stm32c5xx-dfp', 'STM32C5'),
    'g5': (r'G5', 'stm32g5xx-dfp', 'STM32G5')}
# series which has no described MCU, but it is an older or newer version of another one,
# with the same triggers and DMA requests (L4+ has them by docs/import)
_FAMILIES = {'f2': 'f4', 'l4plus': 'l4'}
# F7 by manuals: RM0385, RM0410 and RM0431
_F74X = ('45', '46', '50', '56')
_F76X = ('65', '67', '68', '69', '77', '78', '79')
_F72X = ('22', '23', '30', '32', '33')
_F7 = (*_F74X, *_F76X, *_F72X)
# L0 by categories in its manuals: RM0367, RM0376, RM0377 and RM0451
_L0_CAT1 = ('10x4', '11', '21')
_L0_CAT2 = ('10x6', '31', '41')
_L0_CAT3 = ('10x8', '51', '52', '53', '62', '63')
_L0_CAT5 = ('10xB', '71', '72', '73', '81', '82', '83')
_L0 = (*_L0_CAT1, *_L0_CAT2, *_L0_CAT3, *_L0_CAT5)
_L010 = ('10x4', '10x6', '10x8', '10xB')
# G0 by RM0454 (without comparators, DAC and others) and RM0444, and by their silicon
_G0X0 = ('30', '50', '70', 'B0')
_G0X1 = ('31', '41', '51', '61', '71', '81', 'B1', 'C1')
_G0 = (*_G0X0, *_G0X1)
_G03X = ('30', '31', '41')
_G05X = ('50', '51', '61')
_G07X = ('70', '71', '81')
_G0BX = ('B0', 'B1', 'C1')
# C0 by RM0490 and U0 by RM0503
_C0 = ('11', '31', '51', '71', '91', '92')
_U0 = ('31', '73', '83')
# G4 by categories 2, 3 and 4 of RM0440, it doesn't have G411 and G414, they are only by
# headers and STM32_open_pin_data
_G4_CAT2 = ('31', '41')
_G4_CAT3 = ('71', '73', '74', '83', '84')
_G4_CAT4 = ('91', 'A1')
_G4_FULL = ('73', '74', '83', '84')
_G4_BY_MANUAL = (*_G4_CAT2, *_G4_CAT3, *_G4_CAT4)
_G4 = (*_G4_BY_MANUAL, '11xB', '11xC', '14')
# cores in devices.json, and the end of names of chips when an MCU has two of them, as ST
# has it in names of SVD files
_CORE_CODES = {'Cortex-M0+': 'CM0P', 'Cortex-M4': 'CM4', 'Cortex-M7': 'CM7'}
# cores of series (or lines, or chips) without a described MCU: chip of another series
# with the same core and what differs from it, number of interrupts and priority bits are
# from the header
_CORES = {
    # 15000 by RM0033 8.1.2, bits SKEW and NOREF are as measured on F407
    'f2': ('STM32L152xE', {
        'SYSTICK': {'reset_value': {'CALIB': 0x40003A98}}}),
    # RM0432 15.2
    'l4plus': ('STM32L476', {
        'SYSTICK': {'reset_value': {'CALIB': 0x40003A97}}}),
    # PM0253 tables 11 to 13: 8 regions of MPU, no CTI and no ECC, only F76x and F77x have
    # double precision. Revision is by the headers, r0p1 in F74x and F75x, r1p0 in others.
    # 18750 by RM0385 10.1.1, RM0410 10.1.1 and RM0431 9.1.1, SKEW and NOREF are as in H743.
    **{f'F7{line}': ('STM32H743', {
        'features': [
            'fpu', *(['fpu_dp'] if line in _F76X else []), 'mpu', 'icache', 'dcache',
            'itcm', 'dtcm', 'etm'],
        'SCB': {'reset_value': {
            'CPUID': 0x410FC271 if line in _F74X else 0x411FC270,
            'ID_MMFR0': 0x00110030}},
        'SYSTICK': {'reset_value': {'CALIB': 0x4000493E}},
        'FPU': {} if line in _F76X else {
            'reset_value': {'MVFR0': 0x10110021, 'MVFR1': 0x11000011}},
        'MPU': False, 'CTI': False})
       for line in _F7},
    # 4000 by RM0367 12.2, bits SKEW and NOREF are as in F0. MPU is by the header, it says
    # also that the core is r0p0
    'l0': ('STM32F072', {
        'block': 'cm0plus', 'features': ['mpu'],
        'SCB': {'reset_value': {'CPUID': 0x410CC600}},
        'SYSTICK': {'reset_value': {'CALIB': 0x40000FA0}}}),
    # 1000 by RM0444 12.2, RM0490 13.2 and RM0503 11.2, the rest as in L0
    **{series: ('STM32F072', {
        'block': 'cm0plus', 'features': ['mpu'],
        'SCB': {'reset_value': {'CPUID': 0x410CC600}},
        'SYSTICK': {'reset_value': {'CALIB': 0x400003E8}}})
       for series in ('g0', 'c0', 'u0')},
    # 1000 by RM0440 14.2, bits SKEW and NOREF are as in L476
    'g4': ('STM32L476', {
        'SYSTICK': {'reset_value': {'CALIB': 0x400003E8}}}),
}
# codes of FLASH size, ordered by the size, 0 is without FLASH
_FLASH_CODES = '03468BZCDEYFGHIKJ'
# attributes of chip tables which are written as hexadecimal numbers
_ADDRESSES = ('base', 'address', 'aliases')
_HEXADECIMAL = (*_ADDRESSES, 'reset_value', 'secure', 'secure_offset')
# a part of a peripheral with an own instance in the header
_PART = re.compile(
    r'(\w+?)_(Channel|Stream|Bank|Block|RequestGen|Filter|Layer|Monitor|Tim[A-F]'
    r'|Common$|D[12]$)\w*', re.I)
# instances in headers which are not peripherals: option bytes in FLASH
# HASH_DIGEST is a part of HASH and FDCAN_CONFIG of FDCAN1, USB_DRD_PMA_BUFF is a memory
_NOT_PERIPHERALS = {'OB', 'HASH_DIGEST', 'FDCAN_CONFIG', 'USB_DRD_PMA_BUFF'}
# peripherals which only the other MCU with the same header has: ETH isn't in tables of
# features of DS11532 and DS11243 for F768 and F778, nor in STM32_open_pin_data
_MISSING_PERIPHERALS = {'STM32F768': {'ETH'}, 'STM32F778': {'ETH'}}
# Devices which are in no pack of ST, and the SVD file of the same silicon. It is in the
# table of devices of DS11532. The pack has H730AB and H730IB without Q, table 1 of DS15315
# and STM32_open_pin_data have them only with it. SVD is None when there isn't any (H543), all
# peripherals must be given by the manual then.
_MISSING_DEVICES = {
    'f7': {'STM32F768AI': 'STM32F769'},
    'h7': {'STM32H730AB-Q': 'STM32H730', 'STM32H730IB-Q': 'STM32H730'}}
# Our names of peripherals in headers, by series. ADC is an alias of ADC123_COMMON, F4 has
# the same one.
_HEADER_NAMES = {
    'f7': {
        'ADC': 'ADC123_COMMON', 'ADC123_COMMON': 'ADC123_COMMON',
        'USB_HS_PHYC': 'USBPHYC'},
    # ADC and COMP in the manuals, there is only one of them
    'l0': {
        'ADC1': 'ADC', 'ADC1_COMMON': 'ADC_COMMON', 'COMP1': 'COMP', 'DAC': 'DAC',
        'DAC1': 'DAC'},
    **{series: {
        'ADC1': 'ADC1', 'ADC1_COMMON': 'ADC1_COMMON', 'AES1': 'AES', 'COMP1': 'COMP',
        'DAC': 'DAC1', 'DBG': 'DBGMCU', 'OPAMP1': 'OPAMP', 'USB_DRD_FS': 'USB'}
       for series in ('g0', 'c0', 'u0')},
    'g4': {'COMP1': 'COMP', 'OPAMP1': 'OPAMP'}}
# peripherals of the core with an interrupt of the vendor
_CORE_PERIPHERALS = {'FPU'}
_XMLNS = '{http://dummy.com}'
# names of peripherals in STM32_open_pin_data which differ from headers
_PIN_NAMES = {'HDMI_CEC': 'CEC', 'SPDIFRX1': 'SPDIFRX', 'HRTIM': 'HRTIM1'}
# H7R and H7S have also ports M to P, N6 has N to Q
_PORT = re.compile(r'P([A-Q])\d')
# macro of a header with all instances of SPI which have I2S, up to its last line
_WITH_I2S = re.compile(
    r'#define IS_I2S_ALL_INSTANCE\(\w+\)((?:.*\\\r?\n)*.*)')
# registers of one peripheral are searched up to this distance
_SPAN = 0x400
# parts of one peripheral (COMP1, COMP2) are nearer than this
_NEAR = 0x40
# differences of headers are limited, names of macros are often changed
_MAX_HEADER = 40
# how many differences a block can have to be used, and which part of its size
_MAX_DIFFERENCE = 4
_MAX_PART = 0.1
# header of another MCU in the same series must be similar, too
_MAX_HEADER_PART = 0.25
# how many changes is a missing feature which all variants of the block have
_MISSING_PART = 4
# how many differences is another instance of the same series (TIM16 for TIM17)
_OTHER_NAME = 4
# number of interrupts of NVIC which can't be selected by the vendor
_FIXED_INTERRUPTS = {'cm0': 32, 'cm0plus': 32}
# chip includes another one when its table is then at most this part of the full one
_MAX_INCLUDED_PART = 0.5
# how our data say that the chip was imported, the second one was changed by hand
_IMPORTED = True
# L4+, all of them are in RM0432
_L4PLUS = ('P5', 'Q5', 'R5', 'R7', 'R9', 'S5', 'S7', 'S9')
# features of timers of F7 with four channels, and what TIM1 and TIM8 have more
_TIM_F7 = (
    'ch1', 'ch2', 'ch34', 'updown', 'slave', 'etr', 'trgo', 'dma', 'dma_ch2')
_BREAK_F7 = ('ch56', 'break', 'bkf', 'break2', 'sbif')
# features of TIM2 and TIM3, and of TIM21 and TIM22 of L0
_TIM_L0 = _TIM_F7
_TIM21_L0 = ('ch1', 'ch2', 'updown', 'slave', 'etr', 'trgo')
# features of timers of G0 with one, two and four channels, and what TIM1 has more
_TIM16_G0 = ('ch1', 'dma', 'break', 'bkf', 'af', 'tisel')
_TIM15_G0 = (*_TIM16_G0, 'ch2', 'slave', 'ts5', 'trgo')
_TIM_G0 = (*_TIM_F7, 'ts5', 'occs', 'af', 'tisel')
_TIM1_G0 = (*_TIM_G0, 'ch56', 'break', 'bkf', 'break2', 'sbif')
# what sources have wrong: {(chip, peripheral): block}
_BLOCKS_BY_MANUAL = {
    # 5 backup registers in the header, 20 in RM0038 20.3.13 and DocID024330 3.5
    ('STM32L152xBA', 'RTC'): 'rtc_v2_l1_bkp20',
    # 20 of them in headers, five in DS9895 3.16, DS9896 3.16 and RM0365 27.3
    ('STM32F301', 'RTC'): 'rtc_v2_f3_bkp5',
    ('STM32F302x8', 'RTC'): 'rtc_v2_f3_bkp5',
    ('STM32F318', 'RTC'): 'rtc_v2_f3_bkp5',
    # one channel (RM0365 16.9, RM0366 13.9), headers have also DHR12RD, DHR12LD and
    # DHR8RD with only a half of their bits
    **{(chip, 'DAC1'): 'dac_v1_1ch' for chip in (
        'STM32F301', 'STM32F302x8', 'STM32F302xC', 'STM32F302xE', 'STM32F318')},
    # the same as F373, without PVD
    ('STM32F378', 'EXTI'): 'exti_f4',
    # two groups of lines (RM0366 11.3), the SVD file has only the first one
    ('STM32F301', 'EXTI'): 'exti_f3',
    ('STM32F318', 'EXTI'): 'exti_f3',
    # CR2 is missing in old SVD files, RM0091 21.4.2 has it
    ('STM32F051', 'TIM6'): 'tim_v1_basic',
    ('STM32F058', 'TIM6'): 'tim_v1_basic',
    # Compared in the manuals named in these blocks. Too much of RCC and others is
    # different from F407 to select them by a vote, and headers have more than these MCUs
    # (common registers for three ADC, NAND in FSMC).
    **{(f'STM32F4{chip}', name): f'{block}_{suffix}'
       for chips, suffixes in (
           (('01xC', '01xE'), ('f401', 'f401', 'f401', 'f401', 'f401')),
           (('11',), ('f411', 'f411', 'f401', 'f401', 'f401')),
           (('10Cx', '10Rx', '10Tx'), ('f410', 'f410', 'f410', 'f401', 'f410')),
           (('12Cx', '12Rx', '12Vx', '12Zx'),
            ('f412', 'f410', 'f412', 'f401', 'f412')),
           (('13', '23'), ('f413', 'f410', 'f413', 'f413', 'f413')),
           (('46',), ('f446', 'f446', 'f446', 'f401', 'f412')))
       for chip in chips
       for (name, block), suffix in zip((
           ('RCC', 'rcc_f4'), ('PWR', 'pwr_f4'), ('SYSCFG', 'syscfg_f4'),
           ('FLASH', 'flash_f4'), ('DBGMCU', 'dbgmcu_f4')), suffixes)},
    **{(f'STM32F4{chip}', 'ADC1_COMMON'): 'adc_common_f4_1adc'
       for chip in (
           '01xC', '01xE', '10Cx', '10Rx', '10Tx', '11', '12Cx', '12Rx', '12Vx',
           '12Zx', '13', '23')},
    **{(f'STM32F4{chip}', 'FSMC'): 'fsmc_f4_f412'
       for chip in ('12Rx', '12Vx', '12Zx', '13', '23')},
    # RM0430 9.5.5 and the header: 4 bits of CHSEL
    **{(f'STM32F4{chip}', name): 'dma_v1_f413'
       for chip in ('13', '23') for name in ('DMA1', 'DMA2')},
    # RM0360 9.1.1 and the header: remap of USART3
    ('STM32F070xB', 'SYSCFG'): 'syscfg_f03_f070xb',
    # RM0091 9.1 and 15.5, the header has two types for COMP
    **{(chip, name): block
       for chip in ('STM32F091', 'STM32F098')
       for name, block in (('SYSCFG', 'syscfg_f0_f09x'), ('COMP', 'comp_f0'))},
    # RM0038 8.4 and 14.9: ports F and G and channel acquisition are only in Cat.3 to
    # Cat.6
    **{(f'STM32L1{chip}', name): block
       for chip in ('00xB', '00xBA', '51xB', '51xBA', '52xB', '52xBA')
       for name, block in (('RI', 'ri_l1_cat1'), ('COMP', 'comp_l1_cat1'))},
    # RM0038 12.15, all L1 have the same registers, old headers only other names
    **{(f'STM32L1{chip}', 'ADC1_COMMON'): 'adc_common_l1'
       for chip in (
           '00xB', '00xBA', '00xC', '51xB', '51xBA', '52xB', '52xBA', '52xC',
           '62xC')},
    # RM0351 3.7, 5.4, 6.4, 9.2, 18.7 and 48.16
    **{(chip, name): f'{block}_l4_l49x'
       for chip in ('STM32L496', 'STM32L4A6')
       for name, block in (
           ('RCC', 'rcc'), ('PWR', 'pwr'), ('FLASH', 'flash'),
           ('SYSCFG', 'syscfg'), ('DBGMCU', 'dbgmcu'), ('ADC1', 'adc'),
           ('ADC2', 'adc'), ('ADC3', 'adc'))},
    # RM0394 and headers, L476 is the only described L4
    **{(f'STM32L4{chip}', name): block
       for chips, rcc, pwr, syscfg in (
           (('12', '22'), 'l41x', 'l41x', 'l43x'),
           (('31', '33', '43'), 'l43x', 'l43x', 'l43x'),
           (('32', '42'), 'l43x', 'l432', 'l43x'),
           (('51', '52', '62'), 'l45x', 'l43x', 'l45x'))
       for chip in chips
       for name, block in (
           ('RCC', f'rcc_l4_{rcc}'), ('PWR', f'pwr_l4_{pwr}'),
           ('SYSCFG', f'syscfg_l4_{syscfg}'), ('FLASH', 'flash_l4_l43x'),
           ('DBGMCU', 'dbgmcu_l4_l43x'))},
    **{(f'STM32L4{chip}', name): block
       for chip in ('31', '32', '33', '42', '43', '51', '52', '62')
       for name, block in (
           ('ADC1_COMMON', 'adc_common_l4_1adc'), ('TSC', 'tsc_v1_7g'))},
    **{(f'STM32L4{chip}', name): block
       for chip in ('51', '52', '62')
       for name, block in (('ADC1', 'adc_l4_l49x'), ('DAC1', 'dac_l4_1ch'))},
    **{(f'STM32L4{chip}', name): block
       for chip in ('12', '22')
       for name, block in (
           ('ADC1', 'adc_l4_l49x'), ('ADC2', 'adc_l4_l49x'),
           ('LPTIM1', 'lptim_v1_l41x'), ('LPTIM2', 'lptim_v1_l41x'),
           ('CRS', 'crs_f0_7bit'),
           ('TSC', 'tsc_v1_4g'))},
    # Compared in the manuals named in these blocks, F303xC is the only described F3
    **{(f'STM32F3{chip}', name): f'{name.lower()}_f3_{suffix}'
       for chips, suffixes in (
           (('01', '02x8', '18'), ('f301', 'f301', 'f303x8')),
           (('02xC',), (None, 'f302xc', 'f302xc')),
           (('02xE',), ('f303xe', 'f302xe', 'f302xc')),
           (('03xE', '98'), ('f303xe', 'f303xe', 'f303xe')),
           (('03x8', '28', '34'), ('f303x8', 'f303x8', 'f303x8')),
           (('73', '78'), ('f373', 'f373', 'f373')))
       for chip in chips
       for name, suffix in zip(('RCC', 'SYSCFG', 'COMP'), suffixes)
       if suffix},
    # RM0313 6.4, 12.12 and 31.16
    **{(f'STM32F3{chip}', name): block
       for chip in ('73', '78')
       for name, block in (
           ('PWR', 'pwr_f3_f373'), ('ADC1', 'adc_f3_f373'),
           ('DBGMCU', 'dbgmcu_f3_f373'))},
    # two groups of lines (RM0364 12.3), the SVD file has only the first one
    ('STM32F334', 'EXTI'): 'exti_f3',
    # RM0033 5.4 and 22.6. Its header has MODE0 and similar names in GPIO as F407 has only
    # in aliases, registers are the same (6.4)
    **{(f'STM32F2{chip}', name): block
       for chip in ('05', '07', '15', '17')
       for name, block in (
           ('PWR', 'pwr_f4_f2xx'), ('RTC', 'rtc_v2_f4_f2xx'),
           *((f'GPIO{port}', 'gpio_v2') for port in 'ABCDEFGHI'))},
    # RM0090 11.5 and RM0386 10.5 have less modes and bits than H743
    **{(f'STM32F4{chip}', 'DMA2D'): 'dma2d_h7_f4'
       for chip in ('27', '29', '37', '39', '69', '79')},
    # RM0386 13.5, RM0390 12.5, RM0402 12.5 and RM0430 12.5
    **{(f'STM32F4{chip}', 'QUADSPI'): 'quadspi_v1_f4'
       for chip in ('12Rx', '12Vx', '12Zx', '13', '23', '46', '69', '79')},
    # RM0430 32.2, own 14 filters
    **{(f'STM32F4{chip}', 'CAN3'): 'can_v1' for chip in ('13', '23')},
    # RM0432, manuals and headers are named in the blocks
    **{(f'STM32L4{chip}', name): block
       for chip in _L4PLUS
       for name, block in (
           ('RCC', 'rcc_l4_l4r'), ('PWR', 'pwr_l4_l4r'), ('FLASH', 'flash_l4_l4r'),
           ('SYSCFG', 'syscfg_l4_l4r'), ('DBGMCU', 'dbgmcu_l4_l49x'),
           ('EXTI', 'exti_l4_l4r'), ('DAC1', 'dac_l4_l4r'), ('FMC', 'fmc_l4_l4r'),
           ('ADC1', 'adc_l4_l49x'), ('ADC2', 'adc_l4_l49x'),
           ('DMA2D', 'dma2d_h7_l4r'), ('DMAMUX1', 'dmamux_l4r'),
           ('DFSDM1', 'dfsdm_v1_l4_l4r'), ('CRC', 'crc_v2'),
           ('LTDC', 'ltdc_v1_1layer' if chip in ('P5', 'Q5') else 'ltdc_v1'),
           ('SDMMC1', 'sdmmc_v2'), ('SDMMC2', 'sdmmc_v2'),
           ('SAI1', 'sai_h7_l4r'), ('SAI2', 'sai_h7_l4r'),
           ('CRS', 'crs_f0_7bit' if chip in ('P5', 'Q5') else 'crs_f0'),
           ('TIM1', 'tim_v2_advanced_l4r'), ('TIM8', 'tim_v2_advanced_l4r'),
           ('TIM16', 'tim_v2_1ch_break_l4r'),
           *((name, 'usart_v3') for name in (
               'USART1', 'USART2', 'USART3', 'UART4', 'UART5')))},
}
# Blocks of peripherals which aren't compared with a described chip: {(chip, peripheral):
# (block, features)}. No chip has them, or the manual was compared, so it is by the manual.
_BLOCKS_WITHOUT_REFERENCE = {
    # RM0090 23.6 and 25.4, SVD and header of F41x have also registers of GCM, but not
    # its bits
    **{(chip, name): (block, ())
       for chip in ('STM32F415', 'STM32F417')
       for name, block in (('CRYP', 'cryp_f4'), ('HASH', 'hash_f4'))},
    # RM0090 37, F407 has FSMC without SDRAM
    **{(chip, 'FMC'): ('fmc_f4', ())
       for chip in ('STM32F427', 'STM32F429', 'STM32F437', 'STM32F439')},
    # RM0386 12, F446 has the same registers in its header
    **{(chip, 'FMC'): ('fmc_f446', ())
       for chip in ('STM32F446', 'STM32F469', 'STM32F479')},
    # RM0386 18.15 and 18.16, it isn't in SVD
    ('STM32F469', 'DSI'): ('dsi_f4', ()),
    ('STM32F479', 'DSI'): ('dsi_f4', ()),
    # RM0090 23.6 and 25.4, RM0386 20.7 and 21.6
    **{(chip, name): (block, features)
       for chip in ('STM32F437', 'STM32F439', 'STM32F479')
       for name, block, features in (
           ('CRYP', 'cryp_f4', ('gcm',)), ('HASH', 'hash_f4', ('sha2',)))},
    # RM0401 22.9, RM0402 23.9, RM0430 26.9 and RM0390 23.9: I2C of newer series
    # without wake up from Stop mode
    **{(chip, 'FMPI2C1'): ('i2c_v2', ('smbus',))
       for chip in (
           'STM32F410Cx', 'STM32F410Rx', 'STM32F410Tx', 'STM32F412Cx',
           'STM32F412Rx', 'STM32F412Vx', 'STM32F412Zx', 'STM32F413',
           'STM32F423', 'STM32F446')},
    # RM0390 27.5, the header has less bits of DIR.THI
    ('STM32F446', 'SPDIFRX'): ('spdifrx_h7', ()),
    # RM0402 14.8 and RM0430 15.8, L476 is the nearest one, but from another series
    **{(f'STM32F4{chip}', 'DFSDM1'): ('dfsdm_v1_f4', ())
       for chip in ('12Cx', '12Rx', '12Vx', '12Zx', '13', '23')},
    # RM0430 24.7, RM0351 28.7, RM0394 25.7
    **{(chip, 'AES'): ('aes_f4', ())
       for chip in (
           'STM32F423', 'STM32L422', 'STM32L442', 'STM32L443', 'STM32L462',
           'STM32L486', 'STM32L4A6')},
    # RM0394 35.6 and 36.6, L476 has an older RTC. USB is the same as in L43x, which is
    # compared with other series, but its registers have other names in SVD
    **{(chip, name): (block, features)
       for chip in ('STM32L412', 'STM32L422')
       for name, block, features in (
           ('RTC', 'rtc_v3', ()), ('TAMP', 'tamp_v1', ()),
           ('USB', 'usb_v1', ('lpm', 'bcd')))},
    # RM0038 23.12
    **{(f'STM32L162{chip}', 'AES'): ('aes_l1', ())
       for chip in ('xC', 'xCA', 'xD', 'xDx', 'xE')},
    # RM0038 25.5.6, only Cat.4 has it
    **{(chip, 'FSMC'): ('fsmc_l1', ())
       for chip in ('STM32L151xD', 'STM32L152xD', 'STM32L162xD')},
    # RM0351 29.6
    ('STM32L4A6', 'HASH'): ('hash_f4', ('sha2',)),
    # RM0316 10.5.6 and 10.6.8
    **{(chip, 'FMC'): ('fmc_f3', ())
       for chip in ('STM32F302xE', 'STM32F303xE', 'STM32F398')},
    # RM0313 13.6
    **{(chip, name): ('sdadc_f3', features)
       for chip in ('STM32F373', 'STM32F378')
       for name, features in (
           ('SDADC1', ('master',)), ('SDADC2', ()), ('SDADC3', ()))},
    # RM0433 35.7 and 36.6, NPBLB is in the header and in RM0399 37.7.1
    **{(chip, name): (block, features)
       for chip in ('STM32H750', 'STM32H753')
       for name, block, features in (
           ('CRYP', 'cryp_f4', ('gcm', 'npblb')),
           ('HASH', 'hash_f4', ('sha2',)))},
    # RM0033 19.6 and 21.4
    **{(chip, name): (block, ())
       for chip in ('STM32F215', 'STM32F217')
       for name, block in (('CRYP', 'cryp_f4'), ('HASH', 'hash_f4'))},
    # RM0432, sections are in the blocks. AES, HASH and PKA by datasheets, tables of
    # addresses in the manual have them for more MCUs
    **{(f'STM32L4{chip}', name): (block, features)
       for chips, names in (
           (('Q5', 'S5', 'S7', 'S9'), (
               ('AES', 'aes_f4', ('npblb',)), ('HASH', 'hash_f4', ('sha2',)))),
           (('P5',), (('HASH', 'hash_f4', ('sha2',)),)),
           (('Q5',), (('PKA', 'pka_v1', ()),)),
           (('P5', 'Q5'), (
               ('OCTOSPI1', 'octospi_v1', ('refresh', 'maxtran')),
               ('OCTOSPI2', 'octospi_v1', ('refresh', 'maxtran')),
               ('OCTOSPIM', 'octospim_v1', ('mux',)), ('PSSI', 'pssi_v1', ()),
               ('RNG', 'rng_v2', ()), ('RTC', 'rtc_v3_binary', ()),
               ('TAMP', 'tamp_v1_l4p5', ()))),
           (('R5', 'R7', 'R9', 'S5', 'S7', 'S9'), (
               ('OCTOSPI1', 'octospi_v1_l4r', ()),
               ('OCTOSPI2', 'octospi_v1_l4r', ()), ('OCTOSPIM', 'octospim_v1', ()))),
           (('R7', 'R9', 'S7', 'S9'), (('GFXMMU', 'gfxmmu_v1', ()),)),
           (('R9', 'S9'), (('DSI', 'dsi_f4', ()),)))
       for chip in chips
       for name, block, features in names},
    # RM0385, RM0410 and RM0431, sections are in the blocks. Which instance has what is by
    # their tables of implementation. F7 is between F4, L4 and H7, so votes of them would
    # say less than the manuals.
    **{(f'STM32F7{chip}', name): (block, features)
       for chips, names in (
           (_F7, {
               **{name: ('adc_f7', ()) for name in ('ADC1', 'ADC2', 'ADC3')},
               'ADC123_COMMON': ('adc_common_f4', ()), 'CRC': ('crc_v2', ()),
               'CEC': ('cec_v2', ()), 'DAC': ('dac_v1', ()),
               'DBGMCU': ('dbgmcu_f7', ()), 'DCMI': ('dcmi_v1', ('subsampling',)),
               'ETH': ('eth_v1', ()), 'FMC': ('fmc_f446', ()),
               # SVD files have BRR, too, it was removed in revision 2 of RM0385
               **{f'GPIO{port}': ('gpio_v2', ('lckr', 'afr'))
                  for port in 'ABCDEFGHIJK'},
               'IWDG': ('iwdg_v2', ()),
               **{f'I2C{number}': ('i2c_v2', ('smbus',)) for number in range(1, 5)},
               'LPTIM1': ('lptim_v1', ('encoder',)), 'LTDC': ('ltdc_v1', ()),
               'PWR': ('pwr_f7', ()), 'QUADSPI': ('quadspi_v1_f4', ()),
               'RNG': ('rng_v1', ()), 'RTC': ('rtc_v2_f7', ()),
               'SAI1': ('sai_v1', ()), 'SAI2': ('sai_v1', ()),
               'SDMMC1': ('sdmmc_v1', ()), 'SDMMC2': ('sdmmc_v1', ()),
               'SPDIFRX': ('spdifrx_h7', ()),
               **{f'SPI{number}': ('spi_v2_f7', ('i2s',) if number < 4 else ())
                  for number in range(1, 7)},
               'TIM2': ('tim_v2_32b_f7', (*_TIM_F7, 'itr1_rmp')),
               'TIM3': ('tim_v2', _TIM_F7), 'TIM4': ('tim_v2', _TIM_F7),
               'TIM5': ('tim_v2_32b_f7', (*_TIM_F7, 'ti4_rmp')),
               'TIM6': ('tim_v2_basic', ('trgo', 'dma')),
               'TIM7': ('tim_v2_basic', ('trgo', 'dma')),
               **{name: ('tim_v2_2ch_f7', ('ch1', 'ch2', 'slave'))
                  for name in ('TIM9', 'TIM12')},
               **{name: ('tim_v2_1ch_f7', ('ch1',))
                  for name in ('TIM10', 'TIM13', 'TIM14')},
               'TIM11': ('tim_v2_1ch_f7', ('ch1', 'ti1_rmp')),
               'WWDG': ('wwdg_v1', ())}),
           (_F74X, {
               'CAN1': ('can_v1_28f', ('filters',)), 'CAN2': ('can_v1_28f', ()),
               'DMA2D': ('dma2d_h7_f4', ()), 'EXTI': ('exti_f7', ()),
               'FLASH': ('flash_f7', ()), 'OTG_FS': ('otg_fs_f7', ()),
               'OTG_HS': ('otg_hs_f7', ('ulpi',)), 'RCC': ('rcc_f7', ()),
               'SYSCFG': ('syscfg_f7', ('eth',))}),
           (_F76X, {
               'CAN1': ('can_v1_28f', ('filters',)), 'CAN2': ('can_v1_28f', ()),
               # own 14 filters, RM0410 table 289
               'CAN3': ('can_v1', ()), 'DFSDM1': ('dfsdm_v1', ()),
               'DMA2D': ('dma2d_h7_f4', ('swap',)), 'DSI': ('dsi_f4', ()),
               'EXTI': ('exti_f7', ('line24',)), 'FLASH': ('flash_f7_f76x', ()),
               'JPEG': ('jpeg_v1', ()), 'MDIOS': ('mdios_v1', ()),
               'OTG_FS': ('otg_fs_f7', ()), 'OTG_HS': ('otg_hs_f7', ('ulpi',)),
               'RCC': ('rcc_f7_f76x', ()),
               'SYSCFG': ('syscfg_f7', ('eth', 'fmp', 'i2c4', 'banks', 'classb'))}),
           (_F72X, {
               'CAN1': ('can_v1', ()), 'EXTI': ('exti_f7', ()),
               'FLASH': ('flash_f7', ('pcrop',)), 'OTG_FS': ('otg_fs_f7', ('bcd',)),
               'RCC': ('rcc_f7_f72x', ()), 'SYSCFG': ('syscfg_f7', ('fmp',))}),
           # only these have the high speed PHY, RM0431 33
           (('22', '32'), {'OTG_HS': ('otg_hs_f7', ('ulpi',))}),
           (('23', '30', '33'), {
               'OTG_HS': ('otg_hs_f7', ('ulpi', 'phyc')),
               'USBPHYC': ('usbphyc_f7', ())}),
           (('50', '56', '77', '78', '79'), {
               'CRYP': ('cryp_f4', ('gcm',)), 'HASH': ('hash_f4', ('sha2',))}),
           (('30', '32', '33'), {'AES': ('aes_f4', ())}),
           *((chips, {
               # CHSEL has 3 bits in RM0385 and 4 in the other ones
               'DMA1': (dma, ('chsel',)), 'DMA2': (dma, ('chsel',)),
               'TIM1': ('tim_v2_advanced_f7', (*_TIM_F7, *advanced)),
               'TIM8': ('tim_v2_advanced_f7', (*_TIM_F7, *advanced)),
               **{name: ('usart_v2_f7', ('uart', 'sync', 'smartcard', *usart))
                  for name in ('USART1', 'USART2', 'USART3', 'USART6')},
               **{name: ('usart_v2_f7', ('uart', *uart))
                  for name in ('UART4', 'UART5', 'UART7', 'UART8')}})
             for chips, dma, advanced, usart, uart in (
                 (_F74X, 'dma_v1', _BREAK_F7, (), ()),
                 (_F76X, 'dma_v1_f413', (*_BREAK_F7, 'af'), ('stop', 'tcbgt'),
                  ('stop',)),
                 (_F72X, 'dma_v1_f413', _BREAK_F7, ('tcbgt',), ()))))
       for chip in chips
       for name, (block, features) in names.items()},
    # RM0367, RM0376, RM0377 and RM0451. What instances have is by their tables of
    # implementation, what lines have and manuals don't say is by headers (pins of tamper and
    # wake up, clock security, fast mode plus).
    **{(f'STM32L0{chip}', name): (block, features)
       for chips, names in (
           (_L0, {
               'ADC': ('adc_l0', ()), 'CRC': ('crc_v2', ()), 'DBGMCU': ('dbgmcu_l0', ()),
               **{f'GPIO{port}': ('gpio_v2', ('brr', 'lckr', 'afr'))
                  for port in 'ABCDEH'},
               'I2C1': ('i2c_v2', ('wakeup', 'smbus')), 'IWDG': ('iwdg_v2', ()),
               'LPTIM1': ('lptim_v1', ('encoder',)), 'LPUART1': ('lpuart_v2', ()),
               'SPI1': ('spi_v1', ()), 'TIM2': ('tim_v1_l0_tim2', _TIM_L0),
               'TIM21': ('tim_v1_2ch_l0_tim21', _TIM21_L0),
               'TIM22': ('tim_v1_2ch_l0_tim22', _TIM21_L0), 'WWDG': ('wwdg_v1', ())}),
           (_L010, {
               'ADC_COMMON': ('adc_common_l0', ()), 'EXTI': ('exti_l0', ()),
               'SYSCFG': ('syscfg_l0', ())}),
           (tuple(chip for chip in _L0 if chip not in _L010), {
               'ADC_COMMON': ('adc_common_l0', ('temp',)), 'COMP': ('comp_l0', ()),
               'EXTI': ('exti_l0', ('pvd', 'comp'))}),
           (('53', '63', '73', '83'), {
               'ADC_COMMON': ('adc_common_l0', ('temp', 'lcd')), 'LCD': ('lcd_v1', ())}),
           # RM0451 10.3 and RM0377 10.3, Cat.1 has only 5 channels
           (_L0_CAT1, {
               'DMA1': ('bdma_v1_5ch', ('cselr',)), 'FLASH': ('flash_l0', (
                   'nzdisable', 'nboot0')),
               'RCC': ('rcc_l0', ('hsiout',)), 'RTC': ('rtc_v2_l0', ('tamp3',))}),
           ((*_L0_CAT2, *_L0_CAT3, *_L0_CAT5), {
               'DMA1': ('bdma_v1', ('cselr',)),
               'USART1': ('usart_v2', ('uart', 'sync', 'smartcard')),
               'USART2': ('usart_v2', ('uart', 'sync', 'smartcard'))}),
           (_L0_CAT2, {
               'FLASH': ('flash_l0', ('nzdisable',)),
               'RTC': ('rtc_v2_l0', ('tamp1', 'tamp3'))}),
           (_L0_CAT3, {
               'FLASH': ('flash_l0', ()), 'RTC': ('rtc_v2_l0', ('tamp1',))}),
           (_L0_CAT5, {
               'FLASH': ('flash_l0', ('bank2', 'nzdisable')),
               'RTC': ('rtc_v2_l0', ('tamp1', 'tamp3'))}),
           (('10xB',), {'FLASH': ('flash_l0', ('nzdisable',))}),
           (('10x4', '10x6'), {'USART2': ('usart_v2_l0_basic', ('flow',))}),
           (('11', '21'), {
               'PWR': ('pwr_l0', ('pvd', 'lpds', 'wkup3')),
               'USART2': ('usart_v2_l0_cat1', ('uart', 'smartcard'))}),
           (('10x4',), {'PWR': ('pwr_l0', ('lpds', 'wkup3'))}),
           (('10x6',), {'PWR': ('pwr_l0', ('wkup2', 'wkup3'))}),
           (('10x8', '10xB'), {'PWR': ('pwr_l0', ('wkup2',))}),
           (('10x6', '10x8', '10xB'), {'RCC': ('rcc_l0', ('css', 'hsiout'))}),
           (('11', '21', '31', '41'), {'SYSCFG': ('syscfg_l0', ('fmp', 'comp2'))}),
           (('31', '41', '71', '81'), {
               'PWR': ('pwr_l0', ('pvd', 'wkup2', 'wkup3')),
               'RCC': ('rcc_l0', ('css', 'hsiout', 'fwrst'))}),
           (('51', '52', '53', '62', '63', *_L0_CAT5), {
               'FIREWALL': ('firewall_l0', ()), 'I2C2': ('i2c_v2', ()),
               'SPI2': ('spi_v1', ('i2s',)), 'TIM6': ('tim_v1_basic', ('trgo', 'dma'))}),
           (('51', '52', '53', '62', '63'), {'PWR': ('pwr_l0', ('pvd', 'wkup2'))}),
           (('51',), {
               'RCC': ('rcc_l0', ('css', 'fwrst')),
               'SYSCFG': ('syscfg_l0', ('fmp', 'i2c2_fmp', 'comp2'))}),
           (('52', '53', '62', '63', '72', '73', '82', '83'), {
               'CRS': ('crs_f0', ()), 'RNG': ('rng_v1', ()), 'TSC': ('tsc_v1', ()),
               'USB': ('usb_v1', ('lpm', 'bcd'))}),
           (('52', '53', '62', '63'), {
               'DAC': ('dac_v1_1ch', ()), 'RCC': ('rcc_l0', ('css', 'hsi48', 'fwrst'))}),
           (('52', '62'), {
               'SYSCFG': ('syscfg_l0', ('fmp', 'i2c2_fmp', 'comp2', 'hsi48'))}),
           (('53', '63'), {
               'SYSCFG': ('syscfg_l0', ('fmp', 'i2c2_fmp', 'comp2', 'hsi48', 'lcd'))}),
           (('71', '72', '73', '81', '82', '83'), {
               'I2C3': ('i2c_v2', ('wakeup', 'smbus')),
               'TIM3': ('tim_v1_l0_tim3', _TIM_L0), 'TIM7': ('tim_v1_basic', (
                   'trgo', 'dma')),
               'USART4': ('usart_v2_l0_basic', ('sync', 'flow')),
               'USART5': ('usart_v2_l0_basic', ('sync',))}),
           (('71', '81'), {'SYSCFG': ('syscfg_l0', (
               'fmp', 'i2c2_fmp', 'i2c3_fmp', 'comp2', 'bank2'))}),
           (('72', '73', '82', '83'), {
               'DAC': ('dac_v1', ()), 'PWR': ('pwr_l0', ('pvd', 'wkup2', 'wkup3')),
               'RCC': ('rcc_l0', ('css', 'hsi48', 'hsi48_div6', 'hsiout', 'fwrst'))}),
           (('72', '82'), {'SYSCFG': ('syscfg_l0', (
               'fmp', 'i2c2_fmp', 'i2c3_fmp', 'comp2', 'hsi48', 'bank2'))}),
           (('73', '83'), {'SYSCFG': ('syscfg_l0', (
               'fmp', 'i2c2_fmp', 'i2c3_fmp', 'comp2', 'hsi48', 'lcd', 'bank2'))}),
           (('21', '41', '62', '63', '81', '82', '83'), {'AES': ('aes_l1', ())}))
       for chip in chips
       for name, (block, features) in names.items()},
    # RM0444 and RM0454. What instances have is by their tables of implementation, SVD files
    # and headers have all of them the same.
    **{(f'STM32G0{chip}', name): (block, features)
       for chips, names in (
           (_G0, {
               'ADC1': ('adc_g0', ()), 'ADC1_COMMON': ('adc_common_g0', ()),
               'CRC': ('crc_v3', ()), 'DBGMCU': ('dbgmcu_g0', ()),
               **{f'GPIO{port}': ('gpio_v2', ('brr', 'lckr', 'afr'))
                  for port in 'ABCDEF'},
               'I2C1': ('i2c_v2', ('wakeup', 'smbus')), 'I2C2': ('i2c_v2', ()),
               'IWDG': ('iwdg_v2', ()), 'RTC': ('rtc_v3_g0', ()),
               'SPI1': ('spi_v2_f7', ('i2s',)), 'SPI2': ('spi_v2_f7', ()),
               'TAMP': ('tamp_v1_g0', ()), 'TIM1': ('tim_v2_advanced_g0', _TIM1_G0),
               'TIM3': ('tim_v2_g0', _TIM_G0), 'TIM14': ('tim_v2_1ch', ('ch1', 'tisel')),
               'TIM16': ('tim_v2_1ch_break_g0', _TIM16_G0),
               'TIM17': ('tim_v2_1ch_break_g0', _TIM16_G0),
               'USART1': ('usart_v3', ('uart', 'sync', 'smartcard')),
               'USART2': ('usart_v3_basic', ('sync',)), 'WWDG': ('wwdg_v2', ())}),
           (_G03X, {
               'DMA1': ('bdma_v1_5ch', ()), 'DMAMUX1': ('dmamux_g0_5ch', ())}),
           ((*_G05X, *_G07X), {'DMAMUX1': ('dmamux_g0_7ch', ())}),
           ((*_G05X, *_G07X, *_G0BX), {
               'DMA1': ('bdma_v1', ()), 'TIM6': ('tim_v2_basic', ('trgo', 'dma')),
               'TIM7': ('tim_v2_basic', ('trgo', 'dma')),
               'TIM15': ('tim_v2_2ch_break_g0', _TIM15_G0)}),
           ((*_G07X, *_G0BX), {
               'USART2': ('usart_v3', ('uart', 'sync', 'smartcard')),
               'USART3': ('usart_v3_basic', ('sync',)),
               'USART4': ('usart_v3_basic', ('sync',))}),
           (_G0BX, {
               'DBGMCU': ('dbgmcu_g0', ('i2c2',)), 'DMA2': ('bdma_v1_5ch', ()),
               'DMAMUX1': ('dmamux_g0', ()), 'I2C2': ('i2c_v2', ('wakeup', 'smbus')),
               'I2C3': ('i2c_v2', ()), 'SPI2': ('spi_v2_f7', ('i2s',)),
               'SPI3': ('spi_v2_f7', ()), 'TAMP': ('tamp_v1_g0', ('tamp3',)),
               'TIM4': ('tim_v2_g0', _TIM_G0), 'USB': ('usb_v2', ()),
               'USART3': ('usart_v3', ('uart', 'sync', 'smartcard')),
               'USART5': ('usart_v3_basic', ('sync',)),
               'USART6': ('usart_v3_basic', ('sync',))}),
           (_G0X1, {
               'LPTIM1': ('lptim_v1', ('encoder', 'cfgr2', 'rst')),
               'LPTIM2': ('lptim_v1', ('cfgr2', 'rst')), 'LPUART1': ('lpuart_v3', ()),
               'TIM2': ('tim_v2_32b_g0', _TIM_G0), 'VREFBUF': ('vrefbuf_l4', ())}),
           (('51', '61', '71', '81', 'B1', 'C1'), {
               'COMP': ('comp_g0', ()), 'DAC1': ('dac_h7', ()),
               'TIM1': ('tim_v2_advanced_g0', (*_TIM1_G0, 'comp')),
               'TIM2': ('tim_v2_32b_g0', (*_TIM_G0, 'comp')),
               'TIM3': ('tim_v2_g0', (*_TIM_G0, 'comp')),
               'TIM15': ('tim_v2_2ch_break_g0', (*_TIM15_G0, 'comp')),
               'TIM16': ('tim_v2_1ch_break_g0', (*_TIM16_G0, 'comp')),
               'TIM17': ('tim_v2_1ch_break_g0', (*_TIM16_G0, 'comp'))}),
           (('71', '81', 'B1', 'C1'), {
               'CEC': ('cec_v2', ()), 'UCPD1': ('ucpd_v1', ()), 'UCPD2': ('ucpd_v1', ())}),
           (('41', '61', '81', 'C1'), {
               'AES': ('aes_f4', ('npblb',)), 'RNG': ('rng_v1', ('ced',))}),
           (('B1', 'C1'), {
               'COMP': ('comp_g0', ('comp3',)), 'CRS': ('crs_f0_7bit', ()),
               'FDCAN1': ('fdcan_v1', ('ckdiv',)), 'FDCAN2': ('fdcan_v1', ()),
               'LPUART2': ('lpuart_v3', ()),
               'TIM1': ('tim_v2_advanced_g0', (*_TIM1_G0, 'comp', 'comp3')),
               'TIM4': ('tim_v2_g0', (*_TIM_G0, 'comp')),
               'TIM15': ('tim_v2_2ch_break_g0', (*_TIM15_G0, 'comp', 'comp3')),
               'TIM16': ('tim_v2_1ch_break_g0', (*_TIM16_G0, 'comp', 'comp3')),
               'TIM17': ('tim_v2_1ch_break_g0', (*_TIM16_G0, 'comp', 'comp3'))}),
           # features of the same block: RCC, PWR, FLASH, SYSCFG and EXTI
           *((chips, {
               'RCC': ('rcc_g0', rcc), 'PWR': (pwr, pwr_features),
               'FLASH': ('flash_g0', flash), 'SYSCFG': ('syscfg_g0', syscfg),
               'EXTI': ('exti_g0', exti)})
             for chips, rcc, pwr, pwr_features, flash, syscfg, exti in (
                 (('30', '50'), ('i2s1sel',), 'pwr_g0_g031', (), (), ('clamp',), ()),
                 (('31', '41'), ('pll_q', 'i2s1sel', 'tim1sel'), 'pwr_g0_g031',
                  ('pvd',), ('secure',), ('pvd', 'clamp'), ('pvd', 'lp')),
                 (('51', '61'), ('pll_q', 'i2s1sel', 'tim1sel'), 'pwr_g0_g031',
                  ('pvd',), ('secure',), ('pvd', 'clamp'), ('pvd', 'comp', 'lp')),
                 (('70',), ('i2s1sel', 'usart2sel'), 'pwr_g0_g071', (), (), (),
                  ('usart2',)),
                 (('71', '81'), ('pll_q', 'i2s1sel', 'tim1sel', 'usart2sel'),
                  'pwr_g0_g071', ('pvd',), ('secure',), ('pvd',),
                  ('pvd', 'comp', 'usart2', 'lp', 'ucpd', 'imr2')),
                 (('B0',), ('pll_q', 'mco2', 'usart2sel'), 'pwr_g0', ('usv',),
                  ('bank2',), ('clamp',), ('usart2', 'usart3', 'imr2')),
                 (('B1', 'C1'), ('pll_q', 'hsi48', 'mco2', 'tim1sel', 'usart2sel'),
                  'pwr_g0', ('pvd', 'vddio2', 'usv'), ('secure', 'bank2'),
                  ('pvd', 'clamp', 'vddio2'),
                  ('pvd', 'comp', 'comp3', 'usart2', 'usart3', 'lp', 'ucpd', 'imr2')))))
       for chip in chips
       for name, (block, features) in names.items()},
    # RM0490, instances by its tables 66, 106, 124, 125, 135 and 155
    **{(f'STM32C0{chip}', name): (block, features)
       for chips, names in (
           (_C0, {
               'ADC1': ('adc_c0', ()), 'ADC1_COMMON': ('adc_common_c0', ()),
               'CRC': ('crc_v3', ()), 'DBGMCU': ('dbgmcu_g0', ()),
               **{f'GPIO{port}': ('gpio_v2', ('brr', 'lckr', 'afr'))
                  for port in 'ABCDF'},
               'I2C1': ('i2c_v2', ('wakeup', 'smbus')), 'I2C2': ('i2c_v2', ()),
               'IWDG': ('iwdg_v2', ()), 'RTC': ('rtc_v3_c0', ()),
               'SPI1': ('spi_v2_f7', ('i2s',)), 'SPI2': ('spi_v2_f7', ()),
               'TIM1': ('tim_v2_advanced_g0', _TIM1_G0),
               # AF1 and TISEL are only in C071
               'TIM2': ('tim_v2_32b_g0', (*_TIM_F7, 'ts5', 'occs')),
               'TIM3': ('tim_v2_g0', _TIM_G0), 'TIM14': ('tim_v2_1ch', ('ch1', 'tisel')),
               'TIM15': ('tim_v2_2ch_break_g0', _TIM15_G0),
               'TIM16': ('tim_v2_1ch_break_g0', _TIM16_G0),
               'TIM17': ('tim_v2_1ch_break_g0', _TIM16_G0),
               'USART1': ('usart_v3', ('uart', 'sync', 'smartcard')),
               **{f'USART{number}': ('usart_v3_basic', ('sync',))
                  for number in (2, 3, 4)},
               'WWDG': ('wwdg_v2', ())}),
           (('11', '31'), {
               'DMA1': ('bdma_v1_3ch_c0', ()), 'DMAMUX1': ('dmamux_c0_3ch', ())}),
           (('51', '71'), {
               'DMA1': ('bdma_v1_5ch', ()), 'DMAMUX1': ('dmamux_g0_5ch', ())}),
           (('91', '92'), {
               'DMA1': ('bdma_v1', ()), 'DMAMUX1': ('dmamux_g0_7ch', ())}),
           (('71',), {
               'CRS': ('crs_f0_7bit', ()), 'TIM2': ('tim_v2_32b_g0', _TIM_G0),
               'USB': ('usb_v2_c0', ('host',))}),
           (('92',), {'FDCAN1': ('fdcan_v1', ('ckdiv',))}),
           *((chips, {
               'RCC': ('rcc_c0', rcc), 'PWR': (pwr, pwr_features),
               'FLASH': ('flash_c0', ('secure', *flash)), 'SYSCFG': ('syscfg_c0', syscfg),
               'EXTI': ('exti_c0', exti)})
             for chips, rcc, pwr, pwr_features, flash, syscfg, exti in (
                 (('11',), (), 'pwr_c0_c011', (), (), ('mux4', 'mux5'), ()),
                 (('31',), (), 'pwr_c0_c031', (), ('hse',), ('pb8', 'mux4', 'mux5'), ()),
                 (('51',), ('sysdiv',), 'pwr_c0_c031', ('pf3',), ('hse',),
                  ('pb8', 'dma5', 'mux4', 'mux5', 'mux7'), ()),
                 (('71',), ('hsiusb48', 'sysdiv'), 'pwr_c0', ('vddio2',), ('hse',),
                  ('pb8', 'dma5', 'vddio2'), ('usb',)),
                 (('91',), ('sysdiv',), 'pwr_c0', (), ('hse',),
                  ('pb8', 'dma5', 'dma7', 'mux4'), ()),
                 (('92',), ('sysdiv',), 'pwr_c0', (), ('hse', 'fdcan'),
                  ('pb8', 'dma5', 'dma7', 'mux4'), ()))))
       for chip in chips
       for name, (block, features) in names.items()},
    # RM0503, instances by its tables 77, 105, 145, 186, 199, 200, 210, 211, 220 and 223
    **{(f'STM32U0{chip}', name): (block, features)
       for chips, names in (
           (_U0, {
               'ADC1': ('adc_u0', ()), 'ADC1_COMMON': ('adc_common_u0', ()),
               'CRC': ('crc_v3_u0', ()), 'DAC1': ('dac_h7_u0', ()),
               'DBGMCU': ('dbgmcu_u0', ()), 'DMA1': ('bdma_v1', ()),
               'FLASH': ('flash_u0', ()),
               **{f'GPIO{port}': ('gpio_v2', ('brr', 'lckr', 'afr'))
                  for port in 'ABCDEF'},
               'I2C1': ('i2c_v2_u0', ('wakeup',)), 'I2C2': ('i2c_v2_u0', ()),
               'I2C3': ('i2c_v2_u0', ('wakeup',)), 'I2C4': ('i2c_v2_u0', ()),
               'IWDG': ('iwdg_v3_u0', ()), 'LPTIM1': ('lptim_v2_u0', ('ch34',)),
               'LPTIM2': ('lptim_v2_u0', ()), 'LPTIM3': ('lptim_v2_u0', ('ch34',)),
               'LPUART1': ('lpuart_v3', ()), 'LPUART2': ('lpuart_v3', ()),
               'LPUART3': ('lpuart_v3', ()), 'OPAMP': ('opamp_l4_u0', ()),
               'RNG': ('rng_v2_u0', ()), 'RTC': ('rtc_v3_u0', ()),
               'SPI1': ('spi_v2', ()), 'SPI2': ('spi_v2', ()), 'SPI3': ('spi_v2', ()),
               'TAMP': ('tamp_v1_u0', ()),
               'TIM1': ('tim_v2_advanced_g0', (*_TIM1_G0, 'comp')),
               'TIM2': ('tim_v2_32b_g0', (*_TIM_G0, 'comp')),
               'TIM3': ('tim_v2_g0', (*_TIM_G0, 'comp')),
               'TIM6': ('tim_v2_basic', ('trgo', 'dma')),
               'TIM7': ('tim_v2_basic', ('trgo', 'dma')),
               'TIM15': ('tim_v2_2ch_break_g0', (*_TIM15_G0, 'comp')),
               'TIM16': ('tim_v2_1ch_break_g0', (*_TIM16_G0, 'comp')),
               'USART1': ('usart_v3', ('uart', 'sync', 'smartcard')),
               'USART2': ('usart_v3', ('uart', 'sync', 'smartcard')),
               'USART3': ('usart_v3_basic', ('sync',)),
               'USART4': ('usart_v3_basic', ('sync',)), 'WWDG': ('wwdg_v2', ())}),
           (('31',), {
               'COMP': ('comp_u0', ()), 'DMAMUX1': ('dmamux_u0_7ch', ()),
               'EXTI': ('exti_u0', ()), 'PWR': ('pwr_u0_u031', ()),
               'RCC': ('rcc_u0', ()), 'SYSCFG': ('syscfg_u0', ()),
               'TSC': ('tsc_v1_u0', ())}),
           (('73', '83'), {
               'COMP': ('comp_u0', ('comp2',)), 'CRS': ('crs_f0_7bit', ()),
               'DMA2': ('bdma_v1_5ch', ()), 'DMAMUX1': ('dmamux_g0', ()),
               'EXTI': ('exti_u0', ('x3',)), 'LCD': ('lcd_v1_u0', ()),
               'PWR': ('pwr_u0', ()), 'RCC': ('rcc_u0', ('hsi48',)),
               'SYSCFG': ('syscfg_u0', ('x3',)), 'TSC': ('tsc_v1_7g', ()),
               'USB': ('usb_v2_c0', ()), 'VREFBUF': ('vrefbuf_l4', ())}),
           (('83',), {'AES': ('aes_f4_u0', ())}))
       for chip in chips
       for name, (block, features) in names.items()},
    # RM0440, instances by its tables 2, 284, 352, 370, 380 and 390. G411 and G414 are only
    # by headers.
    **{(f'STM32G4{chip}', name): (block, features)
       for chips, names in (
           (_G4, {
               **{f'ADC{number}': ('adc_g4', ()) for number in range(1, 6)},
               'ADC12_COMMON': ('adc_common_g4', ()),
               'ADC345_COMMON': ('adc_common_g4', ()), 'AES': ('aes_f4', ('npblb',)),
               'CORDIC': ('cordic_v1', ()), 'CRC': ('crc_v3', ()),
               'CRS': ('crs_f0_7bit', ()), 'DAC1': ('dac_g4', ()),
               'DAC2': ('dac_g4_1ch', ()), 'DAC3': ('dac_g4', ()),
               'DAC4': ('dac_g4', ()), 'DBGMCU': ('dbgmcu_g4', ()),
               'DMA1': ('bdma_v1_g4', ()), 'DMA2': ('bdma_v1_g4', ()),
               'DMAMUX1': ('dmamux_g4', ()), 'FDCAN1': ('fdcan_v1', ('ckdiv',)),
               'FDCAN2': ('fdcan_v1', ()), 'FDCAN3': ('fdcan_v1', ()),
               'FLASH': ('flash_g4', ()), 'FMAC': ('fmac_v1', ()),
               'FMC': ('fmc_l4_l4r', ('cscount',)),
               **{f'GPIO{port}': ('gpio_v2', ('brr', 'lckr', 'afr'))
                  for port in 'ABCDEFG'},
               'HRTIM1': ('hrtim_v1_g4', ()),
               **{f'I2C{number}': ('i2c_v2', ('wakeup', 'smbus'))
                  for number in (1, 2, 3, 4)},
               'IWDG': ('iwdg_v2', ()), 'LPTIM1': ('lptim_v1_g4', ('encoder', 'rst', 'or')),
               'LPUART1': ('lpuart_v3', ()), 'QUADSPI': ('quadspi_v1_g4', ()),
               'RCC': ('rcc_g4', ()), 'RNG': ('rng_v1', ('ced',)),
               'RTC': ('rtc_v3_g0', ()), 'SAI1': ('sai_h7_g4', ('pdm',)),
               'SPI1': ('spi_v2_f7', ()), 'SPI2': ('spi_v2_f7', ('i2s',)),
               'SPI3': ('spi_v2_f7', ('i2s',)), 'SPI4': ('spi_v2_f7', ()),
               'TAMP': ('tamp_v1_g4', ('tamp3',)),
               'TIM2': ('tim_v3_32b_g4', (*_TIM_F7, 'occs')),
               'TIM3': ('tim_v3_g4', (*_TIM_F7, 'occs')),
               'TIM4': ('tim_v3_g4', _TIM_F7), 'TIM5': ('tim_v3_32b_g4', _TIM_F7),
               'TIM6': ('tim_v3_basic_g4', ('trgo', 'dma')),
               'TIM7': ('tim_v3_basic_g4', ('trgo', 'dma')),
               'UCPD1': ('ucpd_v1_g4', ()), 'USB': ('usb_v1', ('lpm', 'bcd')),
               **{f'USART{number}': ('usart_v3', ('uart', 'sync', 'smartcard'))
                  for number in (1, 2, 3)},
               'UART4': ('usart_v3', ('uart',)), 'UART5': ('usart_v3', ('uart',)),
               'VREFBUF': ('vrefbuf_g4', ()), 'WWDG': ('wwdg_v2', ())}),
           ((*_G4_CAT2, '11xB'), {
               'DMA1': ('bdma_v1_g4_6ch', ()), 'DMA2': ('bdma_v1_g4_6ch', ()),
               'DMAMUX1': ('dmamux_g4_12ch', ()), 'FLASH': ('flash_g4_g431', ())}),
           ((*_G4_CAT2, '11xB', '11xC'), {'TAMP': ('tamp_v1_g4_bkp16', ('tamp3',))}),
           (_G4_CAT4, {'FLASH': ('flash_g4_g491', ())}),
           # sources of the break and of OCREF_CLR
           *((chips, {
               **{f'TIM{number}': ('tim_v3_advanced_g4', (
                   *_TIM_F7, 'occs', 'ch56', 'break', 'break2', 'sbif', *comp))
                  for number in (1, 8, 20)},
               'TIM15': ('tim_v3_2ch_break_g4', (
                   'ch1', 'ch2', 'slave', 'trgo', 'dma', 'break', 'occs', *comp)),
               'TIM16': ('tim_v3_1ch_break_g4', ('ch1', 'dma', 'break', 'occs', *comp)),
               'TIM17': ('tim_v3_1ch_break_g4', ('ch1', 'dma', 'break', 'occs', *comp))})
             for chips, comp in (
                 (('11xB', '11xC'), ()), ((*_G4_CAT2, *_G4_CAT4, '71'), ('comp4',)),
                 ((*_G4_FULL, '14'), ('comp4', 'comp7')))),
           # features of the same block
           *((chips, {
               'PWR': ('pwr_g4', pwr), 'SYSCFG': (syscfg, pages), 'EXTI': ('exti_g4', exti),
               'COMP': ('comp_g4', comp), 'OPAMP': ('opamp_g4', opamp)})
             for chips, pwr, syscfg, pages, exti, comp, opamp in (
                 (_G4_FULL, ('ucpd', 'sram2'), 'syscfg_g4',
                  ('fmc', 'quadspi', 'dual_bank', 'i2c3', 'i2c4'),
                  ('comp7', 'uart5', 'i2c4', 'ucpd'), ('comp4', 'comp567', 'tim20'),
                  ('opamp23', 'opamp45', 'opamp6', 'tim20')),
                 (('71',), ('ucpd', 'sram2'), 'syscfg_g4',
                  ('quadspi', 'dual_bank', 'i2c3', 'i2c4'), ('uart5', 'i2c4', 'ucpd'),
                  ('comp4', 'tim20'), ('opamp23', 'opamp6', 'tim20')),
                 (_G4_CAT4, ('ucpd', 'sram2'), 'syscfg_g4_g491', ('quadspi', 'i2c3'),
                  ('uart5', 'ucpd'), ('comp4', 'tim20'), ('opamp23', 'opamp6', 'tim20')),
                 (_G4_CAT2, ('ucpd', 'sram2'), 'syscfg_g4_g431', ('i2c3',), ('ucpd',),
                  ('comp4',), ('opamp23',)),
                 (('11xB',), ('sram2',), 'syscfg_g4_g431', (), (), (), ()),
                 # FLASH with two banks is only by the header, the silicon is probably the
                 # one of G491 with one bank
                 (('11xC',), ('sram2',), 'syscfg_g4_g491', ('dual_bank',), (), ('tim20',),
                  ('tim20',)),
                 (('14',), (), 'syscfg_g4', ('dual_bank', 'i2c3'),
                  ('comp7', 'uart5', 'i2c4'), ('comp4', 'comp567'), ()))))
       for chip in chips
       for name, (block, features) in names.items()},
}
# features which the SVD file doesn't have: {(chip, peripheral): features}
_FEATURES_BY_MANUAL = {
    # RM0038 18.5.2 has SMCR of both timers in all L1
    **{(chip, name): {'etr'}
       for chip in ('STM32L100xB', 'STM32L100xBA')
       for name in ('TIM10', 'TIM11')},
    # the same header and DEV_ID as STM32F410Rx
    ('STM32F410Tx', 'TIM11'): {'ti1_rmp'},
    # manuals named in the blocks, F318, F328, F378 and F398 have no regulator and PVD
    **{(f'STM32F3{chip}', 'RCC'): {'v18'}
       for chip in ('01', '02x8', '02xE', '03x8', '03xE', '34', '73')},
    **{(f'STM32F3{chip}', 'SYSCFG'): features
       for chip, features in (
           ('01', {'pvd'}), ('02x8', {'usb', 'pvd'}), ('03x8', {'pvd'}),
           ('03xE', {'usb', 'pvd'}), ('34', {'pvd', 'hrtim'}), ('73', {'pvd'}))},
    **{(f'STM32F3{chip}', 'COMP'): features
       for chip, features in (
           ('01', {'inp_dac'}), ('02x8', {'inp_dac', 'tim3'}), ('02xC', {'mode'}),
           ('03x8', {'dac2', 'tim3'}), ('18', {'inp_dac'}),
           ('28', {'dac2', 'tim3'}), ('34', {'dac2', 'tim3'}))},
    ('STM32F373', 'PWR'): {'pvd'},
    # RM0351 18.7.4
    **{(chip, name): {'dfsdm'}
       for chip in ('STM32L496', 'STM32L4A6')
       for name in ('ADC1', 'ADC2', 'ADC3')},
    # manual and headers named in the blocks
    **{(f'STM32L4{chip}', name): features
       for chips, names in (
           (('12', '22'), {
               'PWR': {'usb'}, 'SYSCFG': {'i2c2'}, 'DBGMCU': {'i2c2'},
               'LPTIM1': {'encoder', 'rst', 'or'}, 'LPTIM2': {'rst', 'or'}}),
           (('31',), {
               'SYSCFG': {'i2c2', 'port_e'}, 'DBGMCU': {'tim7', 'i2c2', 'can'}}),
           (('33', '43'), {
               'PWR': {'usb'}, 'SYSCFG': {'i2c2', 'port_e'},
               'DBGMCU': {'tim7', 'i2c2', 'can'}}),
           (('32', '42'), {'PWR': {'usb'}, 'DBGMCU': {'tim7', 'can'}}),
           (('51',), {
               'SYSCFG': {'i2c2', 'port_e'}, 'ADC1': {'dfsdm'},
               'DBGMCU': {'tim3', 'i2c2', 'i2c4', 'can'}}),
           (('52', '62'), {
               'PWR': {'usb'}, 'SYSCFG': {'i2c2', 'port_e'}, 'ADC1': {'dfsdm'},
               'DBGMCU': {'tim3', 'i2c2', 'i2c4', 'can'}}),
           (('P5', 'Q5'), {
               'PWR': {'smps', 'ulp', 'rrs2'}, 'RCC': {'lsesysdis', 'lsiprediv'}}),
           (_L4PLUS, {'ADC1': {'dfsdm'}, 'ADC2': {'dfsdm'}, 'SAI1': {'pdm'}}))
       for chip in chips
       for name, features in names.items()},
}
# features which only other instances have: {(chip, peripheral): features}
_NOT_FEATURES_BY_MANUAL = {
    # RM0432 table 373, the header has one type for both of them
    (f'STM32L4{chip}', 'SAI2'): {'pdm'} for chip in _L4PLUS
} | {
    # RM0432 37.3.18 and 38.3.12, headers have the bit and SVD files don't
    (f'STM32L4{chip}', name): {'occs'}
    for chip in _L4PLUS
    for name in ('TIM1', 'TIM2', 'TIM3', 'TIM4', 'TIM5', 'TIM8')
}
# reset values which the reference has different: {(chip, peripheral): values}
_RESET_VALUES_BY_MANUAL = {
    # RM0351 8.5.1, L476 has only two pins of port H and no port I
    (chip, port): {'MODER': value}
    for chip in ('STM32L496', 'STM32L4A6')
    for port, value in (('GPIOH', 0xFFFFFFFF), ('GPIOI', 0x00FFFFFF))
} | {
    # RM0090 25.4.8, it is 0 in F415, F417 and F479 (RM0386 21.6.7)
    (chip, 'HASH'): {'CSR2': 0x20000000}
    for chip in ('STM32F437', 'STM32F439')
} | {
    # RM0401 3.8.6 and RM0402 3.8.6, F401, F411 and F446 with the same block have
    # 0x0FFFAAED
    (f'STM32F4{chip}', 'FLASH'): {'OPTCR': 0x7FFFAAED}
    for chip in ('10Cx', '10Rx', '10Tx', '12Cx', '12Rx', '12Vx', '12Zx')
} | {
    # RM0430 6.3.19, with AES
    ('STM32F423', 'RCC'): {'AHB2LPENR': 0xD0},
} | {
    # RM0394 13.5.7, line 40 (I2C4) isn't counted there
    (f'STM32L4{chip}', 'EXTI'): {'IMR2': 0x87} for chip in ('51', '52', '62')
} | {
    # RM0033 5.3.10, there is no CCM as in F4
    (f'STM32F2{chip}', 'RCC'): {'AHB1ENR': 0} for chip in ('05', '07', '15', '17')
} | {
    # RM0432 56.15.16
    (f'STM32L4{chip}', 'OTG_FS'): {'CID': 0x3000} for chip in _L4PLUS
} | {
    # RM0431 32.15.16, the other manuals have 0x2000 and 0x2100
    (f'STM32F7{chip}', name): {'CID': value}
    for chip in _F72X for name, value in (('OTG_FS', 0x3000), ('OTG_HS', 0x3100))
} | {
    # RM0385 6.4, RM0410 6.4 and RM0431 6.5, pins of the debugger
    (f'STM32F7{chip}', name): values
    for chip in _F7
    for name, values in (
        ('GPIOA', {
            'MODER': 0xA8000000, 'OSPEEDR': 0x0C000000, 'PUPDR': 0x64000000}),
        ('GPIOB', {'MODER': 0x280, 'OSPEEDR': 0xC0, 'PUPDR': 0x100}))
} | {
    # RM0410 44.6.1 and RM0431 34.6.1, the block has the one of F74x
    (f'STM32F7{chip}', 'DBGMCU'): {'IDCODE': value}
    for chips, value in ((_F76X, 0x451), (_F72X, 0x452)) for chip in chips
} | {
    # RM0367 9.4, all pins are analog, except of the debugger
    (f'STM32L0{chip}', f'GPIO{port}'): values
    for chip in _L0
    for port, values in (
        ('A', {'MODER': 0xEBFFFCFF, 'OSPEEDR': 0x0C000000, 'PUPDR': 0x24000000}),
        *((port, {'MODER': 0xFFFFFFFF}) for port in 'BCDEH'))
} | {
    # RM0367 33.4.1 and RM0377 27.4.1, the block has the one of Cat.5
    (f'STM32L0{chip}', 'DBGMCU'): {'IDCODE': value}
    for chips, value in (
        (_L0_CAT1, 0x457), (_L0_CAT2, 0x425), (_L0_CAT3, 0x417))
    for chip in chips
} | {
    # RM0444 7.5 and RM0454 6.5, all pins are analog, except of the debugger
    (f'STM32G0{chip}', f'GPIO{port}'): values
    for chip in _G0
    for port, values in (
        ('A', {'MODER': 0xEBFFFFFF, 'OSPEEDR': 0x0C000000, 'PUPDR': 0x24000000}),
        *((port, {'MODER': 0xFFFFFFFF}) for port in 'BCDEF'))
} | {
    # RM0444 40.10.1, the block has the one of G0Bx and G0C1
    (f'STM32G0{chip}', 'DBGMCU'): {'IDCODE': 0x6000 | value}
    for chips, value in ((_G03X, 0x466), (_G05X, 0x456), (_G07X, 0x460))
    for chip in chips
} | {
    # RM0490 8.5 and RM0503 7.4, as in G0
    (f'STM32{chip}', f'GPIO{port}'): values
    for chip in (*(f'C0{line}' for line in _C0), *(f'U0{line}' for line in _U0))
    for port, values in (
        ('A', {'MODER': 0xEBFFFFFF, 'OSPEEDR': 0x0C000000, 'PUPDR': 0x24000000}),
        *((port, {'MODER': 0xFFFFFFFF}) for port in 'BCDEF'))
} | {
    # RM0490 table 178 and RM0503 38.9.4, blocks have the ones of G0C1 and of U073
    (f'STM32{chip}', 'DBGMCU'): {'IDCODE': 0x6000 | value}
    for chip, value in (
        ('C011', 0x443), ('C031', 0x453), ('C051', 0x44C), ('C071', 0x493),
        ('C091', 0x44D), ('C092', 0x44D), ('U031', 0x459))
} | {
    # RM0440 9.4, all pins are analog, except of the debugger and of PB8 (BOOT0)
    (f'STM32G4{chip}', f'GPIO{port}'): values
    for chip in _G4
    for port, values in (
        ('A', {'MODER': 0xABFFFFFF, 'OSPEEDR': 0x0C000000, 'PUPDR': 0x64000000}),
        ('B', {'MODER': 0xFFFFFEBF, 'PUPDR': 0x00000100}),
        *((port, {'MODER': 0xFFFFFFFF}) for port in 'CDEFG'))
} | {
    # RM0440 47.6.1, the block has the one of category 3. G411 is by STM32_open_pin_data.
    (f'STM32G4{chip}', 'DBGMCU'): {'IDCODE': value}
    for chips, value in (((*_G4_CAT2, '11xB'), 0x468), ((*_G4_CAT4, '11xC'), 0x479))
    for chip in chips
}


def _g0_values(line):
    """Constants of G0: {peripheral: {field: constants}}, by RM0444 and RM0454"""
    comparators = {'B1': 3, 'C1': 3, '31': 0, '41': 0}.get(
        line, 2 if line in _G0X1 else 0)
    outputs = [f'COMP{number}_OUT' for number in range(1, comparators + 1)]
    has_mco2 = line in _G0BX
    mco2 = {'MCO2': 4} if has_mco2 else {}
    # TIMx_AF1, the third comparator isn't after the first two
    etr = {'GPIO': 0, **dict(zip(outputs, (1, 2, 6)))}
    # one comparator for each of three channels
    inputs = {
        f'TISEL.TI{number}SEL': {'GPIO': 0, output: 1}
        for number, output in enumerate(outputs, 1)}
    result = {
        # RM0444 tables 56 and 57
        'DMAMUX1': _dmamux_signals({
            **({'LPTIM1_OUT': 20, 'LPTIM2_OUT': 21} if line in _G0X1 else {}),
            'TIM14_CC1': 22}),
        # RM0444 21.4.27, 22.4.25 to 22.4.30, 24.4.12, 25.5.20, 25.6.18 and 25.6.20
        'TIM1': {
            'AF1.ETRSEL': etr | {'ADC1_AWD1': 3, 'ADC1_AWD2': 4, 'ADC1_AWD3': 5},
            **inputs},
        'TIM14': {'TISEL.TI1SEL': {
            'GPIO': 0, 'RTCCLK': 1, 'HSE_DIV32': 2, 'MCO': 3, **mco2}},
        'TIM16': {'TISEL.TI1SEL': {
            'GPIO': 0, 'LSI': 1, 'LSE': 2, 'RTC_WKUP': 3, **mco2}},
        'TIM17': {'TISEL.TI1SEL': {
            'GPIO': 0, **({'HSI48_DIV256': 1} if comparators == 3 else {}),
            'HSE_DIV32': 2, 'MCO': 3, **mco2}}}
    if line not in _G03X:
        # TIM2 isn't in G0x0
        result['TIM15'] = {
            f'TISEL.TI{channel}SEL': {
                'GPIO': 0, **({f'TIM2_CH{channel}': 1} if line in _G0X1 else {}),
                f'TIM3_CH{channel}': 2}
            for channel in (1, 2)}
    if line in _G0X1:
        result['TIM2'] = {
            'AF1.ETRSEL': etr | {
                'LSE': 3, **({'MCO': 4, 'MCO2': 5} if has_mco2 else {})},
            **inputs}
        # RM0444 tables 138 to 142
        triggers = {
            'GPIO': 0, 'RTC_ALARMA': 1, 'RTC_ALARMB': 2, 'RTC_TAMP1': 3,
            'RTC_TAMP2': 4, **dict(zip(outputs, (6, 7)))}
        result['LPTIM1'] = {'CFGR.TRIGSEL': triggers | (
            {'COMP3_OUT': 5} if comparators == 3 else {})}
        result['LPTIM2'] = {'CFGR.TRIGSEL': triggers | (
            {'RTC_TAMP3': 5} if comparators == 3 else {})}
    if outputs:
        result['LPTIM1'] |= {
            'CFGR2.IN1SEL': {'GPIO': 0, 'COMP1_OUT': 1},
            'CFGR2.IN2SEL': {'GPIO': 0, 'COMP2_OUT': 1}}
        result['LPTIM2'] |= {'CFGR2.IN1SEL': {
            'GPIO': 0, 'COMP1_OUT': 1, 'COMP2_OUT': 2, 'COMP1_OR_COMP2': 3}}
        for name in ('TIM3', 'TIM4') if has_mco2 else ('TIM3',):
            result[name] = {'AF1.ETRSEL': etr, **inputs}
        # RM0444 table 85
        result['DAC1'] = {'CR.TSEL': {
            'SOFTWARE': 0, 'TIM1_TRGO': 1, 'TIM2_TRGO': 2, 'TIM3_TRGO': 3,
            'TIM6_TRGO': 5, 'TIM7_TRGO': 6, 'TIM15_TRGO': 8, 'LPTIM1_OUT': 11,
            'LPTIM2_OUT': 12, 'EXTI9': 13}}
    return result


def _dmamux_signals(signals):
    """Constants of a DMAMUX which has the same signals for both, on top of common ones"""
    signals = {
        **{f'EXTI{number}': number for number in range(16)},
        **{f'DMAMUX1_EVT{number}': 16 + number for number in range(4)}, **signals}
    return {'CxCR.SYNC_ID': signals, 'RGxCR.SIG_ID': signals}


def _c0_values(line):
    """Constants of C0: {peripheral: {field: constants}}, by RM0490"""
    result = {
        # tables 50 and 51, 22 is TIM14_OC in LL drivers and in G0, tim14_trgo in the manual
        'DMAMUX1': _dmamux_signals({'TIM14_CC1': 22}),
        # 17.4.26
        'TIM1': {'AF1.ETRSEL': {
            'GPIO': 0, 'ADC1_AWD1': 3, 'ADC1_AWD2': 4, 'ADC1_AWD3': 5}},
        # 19.4.12, 20.6.18 and 20.6.20
        'TIM14': {'TISEL.TI1SEL': {
            'GPIO': 0, 'RTCCLK': 1, 'HSE_DIV32': 2, 'MCO': 3, 'MCO2': 4}},
        'TIM16': {'TISEL.TI1SEL': {'GPIO': 0, 'LSI': 1, 'LSE': 2, 'MCO2': 4}},
        'TIM17': {'TISEL.TI1SEL': {
            'GPIO': 0, **({'HSIUSB48_DIV256': 1} if line == '71' else {}),
            'HSE_DIV32': 2, 'MCO': 3, 'MCO2': 4}}}
    # 9.1.3, pins of small packages, it doesn't have the ones of C031
    pins = {
        '11': ('PB7 PC14', 'PF2 PA0 PA1 PA2', 'PA8 PA11', 'PA14 PB6 PC15', 'PA7 PA12',
               'PA3 PA4 PA5 PA6'),
        '51': ('PF2 PA0', 'PA1 PA2', 'PA3 PA4', 'PA5 PA6', 'PA7 PA12', 'PA14 PA15',
               'PB6 PB3 PB4 PB5', 'PB7 PB8'),
        '71': ('PF2 PA0', 'PA14 PA15', 'PB6 PB3 PB4 PB5', 'PB7 PB8'),
        # TSSOP20, WLCSP24 has PB2 for PB0 and PB4 for PB3
        **dict.fromkeys(('91', '92'), (
            'PA14 PA15', 'PA8 PB0 PB1 PB2', 'PB6 PB3 PB4 PB5', 'PB5 PB3', 'PB7 PB8'))}
    if line in pins:
        result['SYSCFG'] = {
            f'CFGR3.PINMUX{number}': {
                pin: value for value, pin in enumerate(names.split())}
            for number, names in enumerate(pins[line])}
    if line == '71':
        # 18.4.22
        result['TIM2'] = {'AF1.ETRSEL': {'GPIO': 0, 'LSE': 3, 'MCO': 4, 'MCO2': 5}}
    if line in ('91', '92'):
        # 20.5.20
        result['TIM15'] = {
            f'TISEL.TI{channel}SEL': {
                'GPIO': 0, f'TIM2_CH{channel}': 1, f'TIM3_CH{channel}': 2}
            for channel in (1, 2)}
    return result


def _u0_values(line):
    """Constants of U0: {peripheral: {field: constants}}, by RM0503"""
    has_comp2 = line != '31'

    def comp(first, second):
        return {'COMP1_OUT': first, **({'COMP2_OUT': second} if has_comp2 else {})}

    inputs = {
        'TISEL.TI1SEL': {'GPIO': 0, 'COMP1_OUT': 1},
        **({'TISEL.TI2SEL': {'GPIO': 0, 'COMP2_OUT': 1}} if has_comp2 else {})}
    etr = {'GPIO': 0, **comp(1, 2)}
    triggers = {
        'GPIO': 0, 'RTC_ALARMA': 1, 'RTC_ALARMB': 2, 'RTC_TAMP1': 3, 'RTC_TAMP2': 4,
        **comp(6, 7)}
    mco = {'GPIO': 0, 'MCO': 1, 'MCO2': 2}
    # tables 148 to 154
    lptim = {
        'CFGR.TRIGSEL': triggers, 'CFGR2.IN1SEL': {'GPIO': 0, 'COMP1_OUT': 1},
        **({'CFGR2.IN2SEL': {'GPIO': 0, 'COMP2_OUT': 1}} if has_comp2 else {}),
        'CFGR2.IC1SEL': etr, 'CFGR2.IC2SEL': mco, 'CFGR2.IC3SEL': etr,
        'CFGR2.IC4SEL': etr}
    return {
        # tables 50 and 51
        'DMAMUX1': _dmamux_signals({
            'LPTIM1_OUT': 20, 'LPTIM2_OUT': 21,
            **({'LPTIM3_OUT': 22} if line != '31' else {})}),
        # 23.4.27, 23.4.29, 24.4.24, 24.4.26, 26.5.20 and 26.6.18
        'TIM1': {
            'AF1.ETRSEL': etr | {'ADC1_AWD1': 3, 'ADC1_AWD2': 4, 'ADC1_AWD3': 5},
            **inputs},
        'TIM2': {'AF1.ETRSEL': etr | {'LSE': 3, 'MCO': 4, 'MCO2': 5}, **inputs},
        'TIM3': {'AF1.ETRSEL': etr, **inputs},
        'TIM15': {
            f'TISEL.TI{channel}SEL': {
                'GPIO': 0, f'TIM2_CH{channel}': 1, f'TIM3_CH{channel}': 2}
            for channel in (1, 2)},
        'TIM16': {'TISEL.TI1SEL': {
            'GPIO': 0, 'LSI': 1, 'LSE': 2, 'RTC_WKUP': 3, 'MCO2': 4}},
        # table 80
        'DAC1': {'CR.TSEL': {
            'SOFTWARE': 0, 'TIM1_TRGO': 1, 'TIM2_TRGO': 2, 'TIM3_TRGO': 3,
            'TIM6_TRGO': 5, 'TIM7_TRGO': 6, 'TIM15_TRGO': 8, 'LPTIM1_OUT': 11,
            'LPTIM2_OUT': 12, 'EXTI9': 14}},
        'LPTIM1': lptim, **({'LPTIM3': lptim} if line != '31' else {}),
        'LPTIM2': {
            'CFGR.TRIGSEL': triggers | {'RTC_TAMP3': 5},
            'CFGR2.IN1SEL': etr | ({'COMP1_OR_COMP2': 3} if has_comp2 else {}),
            'CFGR2.IC1SEL': etr, 'CFGR2.IC2SEL': mco}}


def _g4_timer_values(line):
    """Constants of timers of G4: {peripheral: {field: constants}}, by RM0440"""
    comparators = (
        range(1, 4) if line in ('11xB', '11xC') else
        range(1, 8) if line in (*_G4_FULL, '14') else range(1, 5))
    adcs = (
        range(1, 6) if line in _G4_FULL else
        range(1, 4) if line in ('71', *_G4_CAT4, '11xC') else range(1, 3))
    has_tim5 = line in _G4_FULL
    # COMP1_OUT is 1, ...
    outputs = {f'COMP{number}_OUT': number for number in comparators}

    def comp(**numbers):
        return {'GPIO': 0, **{
            f'{name}_OUT': value for name, value in numbers.items()
            if int(name[-1]) in comparators}}

    def watchdogs(*items):
        return {
            f'ADC{adc}_AWD{number}': first + number - 1
            for adc, first in items if adc in adcs for number in (1, 2, 3)}

    every = {'GPIO': 0, **outputs}
    first_four = comp(COMP1=1, COMP2=2, COMP3=3, COMP4=4)
    tim5_etr = {'TIM5_ETR': 10} if has_tim5 else {}
    result = {
        # tables 263 and 268
        **{f'TIM{timer}': {
            'TISEL.TI1SEL': first_four,
            'AF1.ETRSEL': every | watchdogs((adc, 8), (other, 11))}
           for timer, adc, other in ((1, 1, 4), (8, 2, 3), (20, 3, 5))
           if timer != 20 or line not in (*_G4_CAT2, '11xB', '14')},
        # tables 287 to 290 and 292
        'TIM2': {
            'TISEL.TI1SEL': first_four | comp(COMP5=5),
            'TISEL.TI2SEL': first_four | comp(COMP6=5),
            'TISEL.TI3SEL': comp(COMP4=1), 'TISEL.TI4SEL': comp(COMP1=1, COMP2=2),
            'AF1.ETRSEL': every | {'TIM3_ETR': 8, 'TIM4_ETR': 9, **tim5_etr, 'LSE': 11}},
        'TIM3': {
            'TISEL.TI1SEL': every, 'TISEL.TI2SEL': every, 'TISEL.TI3SEL': comp(COMP3=1),
            'AF1.ETRSEL': every | {
                'TIM2_ETR': 8, 'TIM4_ETR': 9, **watchdogs((2, 11))}},
        'TIM4': {
            'TISEL.TI1SEL': every, 'TISEL.TI2SEL': every, 'TISEL.TI3SEL': comp(COMP5=1),
            'TISEL.TI4SEL': comp(COMP6=1),
            'AF1.ETRSEL': every | {
                'TIM3_ETR': 8, **({'TIM5_ETR': 9} if has_tim5 else {})}},
        # tables 305 and 306
        'TIM15': {
            'TISEL.TI1SEL': comp(COMP1=2, COMP2=3, COMP5=4, COMP7=5) | {'LSE': 1},
            'TISEL.TI2SEL': comp(COMP2=1, COMP3=2, COMP6=3, COMP7=4)},
        # HSE_DIV32 needs OR1.HSE32EN
        **{f'TIM{timer}': {'TISEL.TI1SEL': comp(**{source: 1}) | {
            'MCO': 2, 'HSE_DIV32': 3, 'RTCCLK': 4, 'LSE': 5, 'LSI': 6}}
           for timer, source in ((16, 'COMP6'), (17, 'COMP5'))},
        # table 327, COMP3 to COMP7 are 0 to 4 with TRIGSEL_3
        'LPTIM1': {'CFGR.TRIGSEL': {
            'GPIO': 0, 'RTC_ALARMA': 1, 'RTC_ALARMB': 2, 'RTC_TAMP1': 3, 'RTC_TAMP2': 4,
            'RTC_TAMP3': 5, 'COMP1_OUT': 6, 'COMP2_OUT': 7}}}
    if has_tim5:
        result['TIM5'] = {
            'TISEL.TI1SEL': {
                'GPIO': 0, 'LSI': 1, 'LSE': 2, 'RTC_WKUP': 3,
                **{name: number + 3 for name, number in outputs.items()}},
            'TISEL.TI2SEL': every, 'AF1.ETRSEL': every | {'TIM2_ETR': 8, 'TIM3_ETR': 9}}
    return result


def _g4_values(line):
    """Constants of G4: {peripheral: {field: constants}}, by RM0440"""
    timers = _g4_timer_values(line)
    missing = (
        *(('TIM20_',) if line in (*_G4_CAT2, '11xB', '14') else ()),
        *(('HRTIM1_',) if line not in ('74', '84', '14') else ()))

    def numbered(names, **others):
        return {
            name: number for name, number in (
                *((name, number) for number, name in enumerate(names.split())),
                *others.items())
            if not name.startswith(missing or ' ')}

    adctrg = ' '.join(f'HRTIM1_ADCTRG{number}' for number in range(5, 11))
    # tables 166 to 169
    adc1 = {
        'CFGR.EXTSEL': numbered(
            'TIM1_CC1 TIM1_CC2 TIM1_CC3 TIM2_CC2 TIM3_TRGO TIM4_CC4 EXTI11 TIM8_TRGO'
            ' TIM8_TRGO2 TIM1_TRGO TIM1_TRGO2 TIM2_TRGO TIM4_TRGO TIM6_TRGO TIM15_TRGO'
            ' TIM3_CC4 TIM20_TRGO TIM20_TRGO2 TIM20_CC1 TIM20_CC2 TIM20_CC3'
            f' HRTIM1_ADCTRG1 HRTIM1_ADCTRG3 {adctrg} LPTIM1_OUT TIM7_TRGO'),
        'JSQR.JEXTSEL': numbered(
            'TIM1_TRGO TIM1_CC4 TIM2_TRGO TIM2_CC1 TIM3_CC4 TIM4_TRGO EXTI15 TIM8_CC4'
            ' TIM1_TRGO2 TIM8_TRGO TIM8_TRGO2 TIM3_CC3 TIM3_TRGO TIM3_CC1 TIM6_TRGO'
            ' TIM15_TRGO TIM20_TRGO TIM20_TRGO2 TIM20_CC4 HRTIM1_ADCTRG2 HRTIM1_ADCTRG4'
            f' {adctrg} TIM16_CC1', LPTIM1_OUT=29, TIM7_TRGO=30)}
    adc3 = {
        'CFGR.EXTSEL': numbered(
            'TIM3_CC1 TIM2_CC3 TIM1_CC3 TIM8_CC1 TIM3_TRGO EXTI2 TIM4_CC1 TIM8_TRGO'
            ' TIM8_TRGO2 TIM1_TRGO TIM1_TRGO2 TIM2_TRGO TIM4_TRGO TIM6_TRGO TIM15_TRGO'
            ' TIM2_CC1 TIM20_TRGO TIM20_TRGO2 TIM20_CC1 HRTIM1_ADCTRG2 HRTIM1_ADCTRG4'
            f' HRTIM1_ADCTRG1 HRTIM1_ADCTRG3 {adctrg} LPTIM1_OUT TIM7_TRGO'),
        'JSQR.JEXTSEL': numbered(
            'TIM1_TRGO TIM1_CC4 TIM2_TRGO TIM8_CC2 TIM4_CC3 TIM4_TRGO TIM4_CC4 TIM8_CC4'
            ' TIM1_TRGO2 TIM8_TRGO TIM8_TRGO2 TIM1_CC3 TIM3_TRGO EXTI3 TIM6_TRGO'
            ' TIM15_TRGO TIM20_TRGO TIM20_TRGO2 TIM20_CC2 HRTIM1_ADCTRG2 HRTIM1_ADCTRG4'
            f' {adctrg} HRTIM1_ADCTRG1 HRTIM1_ADCTRG3 LPTIM1_OUT TIM7_TRGO')}

    def dac(trigger, first='TIM8_TRGO'):
        # tables 186 to 189
        common = f'SOFTWARE {first} TIM7_TRGO TIM15_TRGO TIM2_TRGO TIM4_TRGO'
        reset, step = (
            ' '.join(f'HRTIM1_DAC_{kind}_TRG{number}' for number in range(1, 7))
            for kind in ('RESET', 'STEP'))
        update = numbered(
            f'{common} EXTI9 TIM6_TRGO TIM3_TRGO {reset} HRTIM1_DACTRG{trigger}')
        return {
            'CR.TSEL': update, 'STMODR.STRSTTRIGSEL': update,
            'STMODR.STINCTRIGSEL': numbered(
                f'{common} EXTI10 TIM6_TRGO TIM3_TRGO {step}')}

    result = {
        **timers, 'ADC1': adc1, 'ADC2': adc1, 'DAC1': dac(1),
        'DAC3': dac(3, 'TIM1_TRGO'),
        # tables 94 and 95
        'DMAMUX1': _dmamux_signals({'LPTIM1_OUT': 20})}
    if line in (*_G4_CAT3, *_G4_CAT4, '11xC'):
        result['ADC3'] = adc3
    if line in _G4_FULL:
        result |= {'ADC4': adc3, 'ADC5': adc3}
    if line in (*_G4_FULL, '14'):
        result |= {'DAC2': dac(2), 'DAC4': dac(1)}
    return result


# constants which depend on the chip and the reference has them different:
# {(chip, peripheral): {field: constants}}
_VALUES_BY_MANUAL = {
    (f'STM32{series}{line}', name): values
    for series, lines, function in (
        ('G0', _G0, _g0_values), ('C0', _C0, _c0_values), ('U0', _U0, _u0_values),
        ('G4', _G4, _g4_values))
    for line in lines for name, values in function(line).items()
} | {
    # RM0313 14.5.4
    (chip, name): {'CR.TSEL': {
        'TIM6_TRGO': 0, 'TIM3_TRGO': 1, 'TIM7_TRGO': 2, source: 3,
        'TIM2_TRGO': 4, 'TIM4_TRGO': 5, 'EXTI9': 6, 'SOFTWARE': 7}}
    for chip in ('STM32F373', 'STM32F378')
    for name, source in (('DAC1', 'TIM5_TRGO'), ('DAC2', 'TIM18_TRGO'))
} | {
    # RM0394 31.4.3, two inputs of tamper and one comparator
    (chip, name): {'CFGR.TRIGSEL': {
        'GPIO': 0, 'RTC_ALARMA': 1, 'RTC_ALARMB': 2, 'RTC_TAMP1': 3,
        'RTC_TAMP2': 4, 'COMP1_OUT': 6}}
    for chip in ('STM32L412', 'STM32L422')
    for name in ('LPTIM1', 'LPTIM2')
} | {
    # RM0432 22.4.6
    (f'STM32L4{chip}', 'DAC1'): {'CR.TSEL': {
        'SOFTWARE': 0, 'TIM1_TRGO': 1, 'TIM2_TRGO': 2, 'TIM4_TRGO': 3,
        'TIM5_TRGO': 4, 'TIM6_TRGO': 5, 'TIM7_TRGO': 6, 'TIM8_TRGO': 7,
        'TIM15_TRGO': 8, 'LPTIM1_OUT': 11, 'LPTIM2_OUT': 12, 'EXTI9': 13}}
    for chip in _L4PLUS
} | {
    # RM0432 28.4.2, table 187
    (f'STM32L4{chip}', 'DFSDM1'): {'FLTxCR1.JEXTSEL': {
        'TIM1_TRGO': 0, 'TIM1_TRGO2': 1, 'TIM8_TRGO': 2, 'TIM8_TRGO2': 3,
        'TIM3_TRGO': 4, 'TIM4_TRGO': 5, 'TIM16_CC1': 6, 'TIM6_TRGO': 7,
        'TIM7_TRGO': 8, 'EXTI11': 24, 'EXTI15': 25, 'LPTIM1_OUT': 26}}
    for chip in _L4PLUS
} | {
    # RM0432 39.6.17
    (f'STM32L4{chip}', 'TIM16'): {'OR1.TI1_RMP': {
        'GPIO': 0, 'LSI': 1, 'LSE': 2, 'RTC_WKUP': 3, 'MSI': 4, 'HSE_DIV32': 5,
        'MCO': 6}}
    for chip in _L4PLUS
} | {
    # RM0432 tables 56 to 59, DSI is only in R9 and S9
    (f'STM32L4{chip}', 'DMAMUX1'): {
        field: {
            **{f'EXTI{line}': line for line in range(16)},
            **{f'DMAMUX1_EVT{event}': 16 + event for event in range(4)},
            'LPTIM1_OUT': 20, 'LPTIM2_OUT': 21,
            **({'DSI_TE': 22, 'DSI_ER': 23} if chip in ('R9', 'S9') else {}),
            'DMA2D_TC': 24, 'LTDC_LI': 25}
        for field in ('CxCR.SYNC_ID', 'RGxCR.SIG_ID')}
    for chip in _L4PLUS
} | {
    # RM0385 16.5.1, RM0410 16.5.1 and RM0431 15.5.1
    (f'STM32F7{chip}', 'DAC'): {'CR.TSEL': {
        'TIM6_TRGO': 0, 'TIM8_TRGO': 1, 'TIM7_TRGO': 2, 'TIM5_TRGO': 3,
        'TIM2_TRGO': 4, 'TIM4_TRGO': 5, 'EXTI9': 6, 'SOFTWARE': 7}}
    for chip in _F7
} | {
    # RM0385 26.4.2, RM0410 29.4.2 and RM0431 22.4.2, there are no comparators
    (f'STM32F7{chip}', 'LPTIM1'): {'CFGR.TRIGSEL': {
        'GPIO': 0, 'RTC_ALARMA': 1, 'RTC_ALARMB': 2, 'RTC_TAMP1': 3,
        'RTC_TAMP2': 4, 'RTC_TAMP3': 5}}
    for chip in _F7
} | {
    # RM0410 17.4.2, table 110
    (f'STM32F7{chip}', 'DFSDM1'): {'FLTxCR1.JEXTSEL': {
        'TIM1_TRGO': 0, 'TIM1_TRGO2': 1, 'TIM8_TRGO': 2, 'TIM8_TRGO2': 3,
        'TIM3_TRGO': 4, 'TIM4_TRGO': 5, 'TIM10_CC1': 6, 'TIM6_TRGO': 7,
        'TIM7_TRGO': 8, 'EXTI11': 24, 'EXTI15': 25, 'LPTIM1_OUT': 26}}
    for chip in _F76X
} | {
    # RM0367 15.5.4 and RM0376 15.5.4, only L07x and L08x have TIM3 and TIM7
    (f'STM32L0{chip}', 'DAC'): {'CR.TSEL': {
        'TIM6_TRGO': 0, **({'TIM3_TRGO': 1, 'TIM3_CC3': 2} if has_tim3 else {}),
        'TIM21_TRGO': 3, 'TIM2_TRGO': 4, **({'TIM7_TRGO': 5} if has_tim3 else {}),
        'EXTI9': 6, 'SOFTWARE': 7}}
    for chips, has_tim3 in (
        (('52', '53', '62', '63'), False), (('72', '73', '82', '83'), True))
    for chip in chips
} | {
    # RM0367 24.4.2, RM0377 19.4.2 and RM0451 16.4.2, L010 has no comparators, and pins of
    # tampers are as in RTC
    (f'STM32L0{chip}', 'LPTIM1'): {'CFGR.TRIGSEL': {
        'GPIO': 0, 'RTC_ALARMA': 1, 'RTC_ALARMB': 2,
        **({} if chip in _L0_CAT1 else {'RTC_TAMP1': 3}), 'RTC_TAMP2': 4,
        **({} if chip in _L0_CAT3 else {'RTC_TAMP3': 5}),
        **({} if chip in _L010 else {'COMP1_OUT': 6, 'COMP2_OUT': 7})}}
    for chip in _L0
}
# Limits of clocks which are the same as in a described chip: {chip: (chip, ref)}
_CLOCKS_BY_MANUAL = {
    # the same silicon, one manual and errata for all of them, datasheets have the same
    # tables
    chip: (
        'STM32H743',
        f'RM0433 4.3.8, 6.6.2, 8.5.9, {tables}, ES0392 2.2.21')
    for chip, tables in (
        ('STM32H742', 'DS12110 tables 112 and 113'),
        ('STM32H750', 'DS12556 tables 110 and 111'),
        ('STM32H753', 'DS12117 tables 111 and 112'))
}
# The same, but whole tables: no described MCU has the same limits
_CLOCK_TABLES = {
    **{f'STM32C0{line}': {
        'ref': 'RM0490 4.3.2 (table 14), 6.2, 6.2.6',
        'max': {'SYSCLK': 48, 'HCLK': 48, 'PCLK': 48},
        'flash': [{'ACR.LATENCY': [24, 48]}]}
       for line in _C0},
    # 18 MHz in range 2 by 3.3.3 and 4.1.6, table 32 has 19 MHz
    **{f'STM32U0{line}': {
        'ref': 'RM0503 3.3.3 (table 9), 4.1.6, 5.2.8, 5.2.9 (table 32)',
        'max': {
            clock: {'RANGE1': 56, 'RANGE2': 18} for clock in ('SYSCLK', 'HCLK', 'PCLK')},
        'scales': {
            scale: {'settings': f'PWR.CR1.VOS={scale}'} for scale in ('RANGE1', 'RANGE2')},
        'flash': [
            {'scale': 'RANGE1', 'ACR.LATENCY': [24, 48, 56]},
            {'scale': 'RANGE2', 'ACR.LATENCY': [8, 16, 18]}]}
       for line in _U0},
    # range 1 has two modes, their bit R1MODE is 0 in the faster one
    **{f'STM32G4{line}': {
        'ref': 'RM0440 6.1.5, 7.2.7, 7.2.8, tables 9, 19, 29 and 50',
        'max': {
            clock: {'RANGE1_BOOST': 170, 'RANGE1': 150, 'RANGE2': 26}
            for clock in ('SYSCLK', 'HCLK', 'PCLK1', 'PCLK2')},
        'scales': {
            'RANGE1_BOOST': {'settings': 'PWR.CR1.VOS=RANGE1,PWR.CR5.R1MODE=BOOST'},
            'RANGE1': {'settings': 'PWR.CR1.VOS=RANGE1,PWR.CR5.R1MODE=NORMAL'},
            'RANGE2': {'settings': 'PWR.CR1.VOS=RANGE2'}},
        'flash': [
            {'scale': 'RANGE1_BOOST', 'ACR.LATENCY': [34, 68, 102, 136, 170]},
            {'scale': 'RANGE1', 'ACR.LATENCY': [30, 60, 90, 120, 150]},
            {'scale': 'RANGE2', 'ACR.LATENCY': [12, 24, 26]}]}
       for line in _G4_BY_MANUAL},
    # STM32_open_pin_data doesn't have it, the driver has one limit for the whole series
    **{f'STM32G4{line}': {'ref': 'stm32g4xx_ll_utils.c', 'max': {'SYSCLK': 170}}
       for line in _G4 if line not in _G4_BY_MANUAL},
}
# Pins of these MCUs are for two of them: Cat.3 has 0x427 (RM0038 30.6.1), only the
# ones with suffix A or with more than 100 pins 0x436, they have own headers (xCA)
_DEV_ID_BY_MANUAL = {
    'STM32L151xC': 0x427,
    'STM32L152xC': 0x427,
    'STM32L162xC': 0x427,
}
# The same silicon with a newer SVD file: STM32F3x8 and STM32F0x1 are old, and the
# first one is shared by different MCUs. All pairs have the same DEV_ID.
_NEWER_SVD = {
    'STM32F071': 'STM32F0x2',
    'STM32F318': 'STM32F301',
    'STM32F328': 'STM32F303',
    'STM32F358': 'STM32F303',
    'STM32F378': 'STM32F373',
    'STM32F398': 'STM32F303',
}
# interrupts which ST has with more names
_IRQ_NAMES = {
    'TAMPER_STAMP': 'TAMP_STAMP', 'LPUART': 'LPUART1',
    'DMAMUX1_OV': 'DMAMUX1_OVR', 'DMAMUX_OVR': 'DMAMUX1_OVR',
    'HRTIM1_MASTER': 'HRTIM1_MST', 'HRTIM_MASTER': 'HRTIM1_MST',
    'USBWAKEUP': 'USB_WKUP', 'USBWAKEUP_RMP': 'USB_WKUP_RMP', 'USB_FS_WKUP': 'USB_WKUP',
    'USB_FS': 'USB', 'USB_DRD_FS': 'USB'}
# peripherals which share an interrupt and its name doesn't have their numbers:
# {(series, interrupt): peripherals}
_IRQ_OWNERS_BY_MANUAL = {
    # RM0490 13.3 (table 56), monitoring of a supply voltage
    ('c0', 'PVM_VDDIO2'): ('PWR',),
    # RM0503 11.3 (table 55)
    ('u0', 'ADC_COMP'): ('ADC1',),
    ('u0', 'DMA1_CH4_5_6_7'): ('DMAMUX1',),
    ('u0', 'DMA1_CH4_7_DMA2_CH1_5_DMAMUX_OVR'): ('DMAMUX1',),
    ('u0', 'TIM6_DAC_LPTIM1'): ('DAC1',),
    ('u0', 'RNG_CRYP'): ('AES',),
    # RM0440 14.3 (table 100)
    ('g4', 'TIM6_DAC'): ('DAC1', 'DAC3'),
    ('g4', 'TIM7_DAC'): ('DAC2', 'DAC4')}
# interrupts which headers don't have: {(chip, peripheral): {name: number}}, False is for the
# ones which only headers have
_IRQS_BY_MANUAL = {}
# DMA of a multiplexer, when the reference has another one: {(chip, peripheral): names}
_OUTPUTS_BY_MANUAL = {}
# addresses of peripherals which headers have elsewhere, or only as a number without any type:
# {(chip, peripheral): address}
_BASES_BY_MANUAL = {}
# what is said at the beginning of a chip table, when sources of the MCU aren't the usual ones
_NOTES = {}
# rules of other series are in their own modules
for _name, _table in (
        ('BLOCKS', _BLOCKS_WITHOUT_REFERENCE), ('RESET_VALUES', _RESET_VALUES_BY_MANUAL),
        ('VALUES', _VALUES_BY_MANUAL), ('CORES', _CORES), ('CLOCKS', _CLOCK_TABLES),
        ('IRQ_OWNERS', _IRQ_OWNERS_BY_MANUAL), ('IRQ_NAMES', _IRQ_NAMES),
        ('IRQS', _IRQS_BY_MANUAL), ('OUTPUTS', _OUTPUTS_BY_MANUAL),
        ('HEADER_NAMES', _HEADER_NAMES), ('BASES', _BASES_BY_MANUAL),
        ('MISSING', _MISSING_PERIPHERALS), ('DEV_IDS', _DEV_ID_BY_MANUAL),
        ('NEWER_SVD', _NEWER_SVD), ('DEVICES', _MISSING_DEVICES), ('NOTES', _NOTES)):
    _series.add_rules(_name, _table)


def series_of(line):
    """Series of a line: f3 for F303, wba for WBA52"""
    for series, (pattern, _, _) in _SERIES.items():
        if re.match(pattern, line):
            return series
    return line[:2].lower()


def _svd_dir(series):
    """Directory with SVD files of a series"""
    return _SVD_DIR / (
        _SERIES[series][2] if series in _SERIES else f'STM32{series.upper()}')


@functools.cache
def _all_devices(series):
    """Content of devices.json: dict {device: {core: its access port and SVD}}"""
    path = _svd_dir(series) / 'devices.json'
    return json.loads(path.read_text()) if path.exists() else {}


@functools.cache
def _devices(series, core=None):
    """Dict {device: name of its SVD file} of a series (f0)

    MCUs with two cores are there only for one of them (CM4), each core has its own
    SVD file.
    """
    if not _all_devices(series):
        return {}
    names = {code: name for name, code in _CORE_CODES.items()}
    return {
        device: cores[names[core]]['svd'] if core
        else next(iter(cores.values()))['svd']
        for device, cores in _all_devices(series).items()
        if (names[core] in cores and len(cores) > 1 if core else len(cores) == 1)
    } | ({} if core else _MISSING_DEVICES.get(series, {}))


@functools.cache
def _dual_cores(series):
    """Dict {line: its cores} of MCUs with two cores: {'H745': ('CM4', 'CM7')}"""
    return {
        _DEVICE.fullmatch(device)[1]: tuple(sorted(map(_CORE_CODES.get, cores)))
        for device, cores in _all_devices(series).items() if len(cores) > 1}


def _size_order(code):
    """Order of a code of FLASH size, x (H745xx next to H745xG) is any other one"""
    return (
        len(_FLASH_CODES) if code in 'xX' else _FLASH_CODES.index(code.upper()))


def _header_dir(series):
    """Directory with headers of a series, it can be a whole pack of ST"""
    return _SOURCES / (
        _SERIES[series][1] if series in _SERIES else f'cmsis-device-{series}')


@functools.cache
def header_paths(series):
    """Dict {(line, suffix): path}, line is F303 and suffix xc"""
    result = {}
    for path in sorted((_header_dir(series) / 'Include').glob('*.h')):
        match = _HEADER_NAME.fullmatch(path.stem)
        lines = _SHARED_HEADERS.get(
            path.stem, (match[1].upper(),) if match else ())
        for line in lines:
            # headers of L4 are together with the ones of L4+
            if series_of(line) == series:
                result[line, match and match[2] or 'xx'] = path
    # H745xG differs from H745xx only by the size of FLASH, two chips are enough
    return {
        (line, suffix): path for (line, suffix), path in result.items()
        if line not in _dual_cores(series) or suffix == 'xx'}


@functools.cache
def _pin_files(line):
    """List of (letter of pins, codes of FLASH, revision, path) of a line"""
    directory = _header_dir(series_of(line))
    if _pack.is_pack(directory):
        return _pack.pin_files(directory, line)
    result = []
    for path in sorted(_PINS.glob(f'STM32{line}*.xml')):
        match = _PIN_DEVICE.match(path.stem)
        if match:
            codes = (match[3] or match[4]).split('-')
            result.append((match[2], codes, match[5], path))
    return result


def chip_name(line, suffix):
    """Name of our chip: STM32F407, or STM32F303xC when a line has more MCUs"""
    lines = [key for key in header_paths(series_of(line)) if key[0] == line]
    if len(lines) == 1:
        return f'STM32{line}'
    return f'STM32{line}' + ''.join(
        letter if letter == 'x' else letter.upper() for letter in suffix)


def _core_names(line, suffix):
    """Dict {name of our chip: its core}: STM32H745_CM4 and STM32H745_CM7

    Core is None when there is only one.
    """
    name = chip_name(line, suffix)
    return {
        f'{name}_{core}': core
        for core in _dual_cores(series_of(line)).get(line, ())} or {name: None}


def chip_path(name):
    """File of our chip: stm32/f3/03xC.toml for STM32F303xC

    Directories are only the ones which ST has in names of MCUs: H7R3 is in h7 and
    WB05 in wb. WBA is not WB, it has one more letter.
    """
    series = 'WBA' if name.startswith('STM32WBA') else name[5:7]
    return _reader.DATA_DIR / 'stm32' / series.lower() / (
        name.removeprefix(f'STM32{series}') + '.toml')


class Mcu:
    """Sources of one MCU, name is the one of our chip

    Attributes:
        series: f3
        family: series whose described MCUs are taken as the ones of this series
        header_name: stm32f303xc
        core: CM4 or CM7 of an MCU with two cores, else None
        pin_directory: STM32_open_pin_data
        pack: stm32c5xx-dfp when headers and pins are from a pack of ST, else None
    """
    pin_directory = _PINS

    def __init__(self, name, line, suffix, core=None):
        self.name = name
        self.line = line
        self.core = core
        self.series = series_of(line)
        self.family = _FAMILIES.get(self.series, self.series)
        self._suffix = suffix
        self._path = header_paths(self.series)[line, suffix]
        self.header_name = self._path.stem
        directory = _header_dir(self.series)
        self.pack = directory.name if _pack.is_pack(directory) else None

    @functools.cached_property
    def header(self):
        """Parsed CMSIS header"""
        return _header.Header(
            self._path.read_text(encoding='utf-8', errors='replace'),
            _header.device_defines(self.header_name, self.core))

    @property
    def group(self):
        """Chips with the same one can include each other"""
        return self.series, self.dev_id, self.core

    @functools.cached_property
    def with_i2s(self):
        """Names of SPI with I2S, None when the header doesn't say it

        One type in the header is shared by all SPI, and SVD has most of them the
        same, so only this macro says how they differ. It agrees with all described
        chips and with tables of addresses in manuals of F0, F3 and F4 (SPI1/I2S1).

        Similar macros of ports (IS_GPIO_AF_INSTANCE and IS_GPIO_LOCK_INSTANCE)
        aren't used, they disagree with DS9773 and with measured F072 and F303.
        """
        match = _WITH_I2S.search(
            self._path.read_text(encoding='utf-8', errors='replace'))
        return match and set(re.findall(r'== (SPI\d)\b', match[1]))

    @functools.cached_property
    def with_afr(self):
        """Names of ports which must have AFRL and AFRH

        At least one of their pins has a function with a number other than 0. Empty
        when STM32_open_pin_data doesn't have the MCU, or without numbers (F1).
        """
        if not self.pin_trees or self.series == 'f1':
            return set()
        return {
            f'GPIO{pin[1]}' for pin, items in _pins.functions(self, {}).items()
            if any(items.values())}

    def own_features(self, name, features):
        """Features of an instance, changed by what is known only about it"""
        features = set(features)
        if name.startswith('SPI') and self.with_i2s is not None:
            features.discard('i2s')
            if name in self.with_i2s:
                features.add('i2s')
        if name in self.with_afr:
            features.add('afr')
        return features

    def _is_mine(self, pins, code, revision):
        """True if a device belongs to this header, not to another one"""
        suffixes = [
            suffix for line, suffix in header_paths(self.series)
            if line == self.line]
        if len(suffixes) == 1:
            return True
        if self._suffix[0] != 'x':
            return self._suffix[0].upper() == pins
        # xb, xc, xe: the smallest one which is big enough
        # Q (with SMPS) has own chips only when their registers differ (H730)
        revision = revision if revision in ('A', 'X') or (
            revision == 'Q' and any(
                device.startswith(f'STM32{self.line}') and device.endswith('-Q')
                for device in _devices(self.series, self.core))) else ''
        candidates = [
            suffix for suffix in suffixes
            if suffix[2:].upper() == revision
            and _size_order(suffix[1]) >= _size_order(code)]
        return bool(candidates) and self._suffix == min(
            candidates, key=lambda suffix: _size_order(suffix[1]))

    @functools.cached_property
    def devices(self):
        """Dict {device: SVD name}"""
        result = {}
        for device, svd_name in _devices(self.series, self.core).items():
            match = _DEVICE.fullmatch(device)
            if (match and match[1] == self.line
                    and self._is_mine(match[2], match[3], match[4])):
                result[device] = svd_name
        return result

    @property
    def device_names(self):
        """Devices without the code of pins: STM32F303xB, STM32L151xB-A

        Codes of pins are there only when headers differ by them (F412).
        """
        pins = self._suffix[0]
        found = sorted(
            {_DEVICE.fullmatch(device).groups()[2:] for device in self.devices},
            key=lambda item: _FLASH_CODES.index(item[0]))
        return [
            f"STM32{self.line}{pins if pins == 'x' else pins.upper()}{code}"
            + (f'-{version}' if version else '') for code, version in found]

    @functools.cached_property
    def svd_name(self):
        """Name of the SVD file, None when there isn't any"""
        names = set(self.devices.values())
        return names.pop() if len(names) == 1 else None

    @functools.cached_property
    def _svd(self):
        """Tuple (registers, interrupts) of SVD"""
        registers = collections.defaultdict(list)
        interrupts = collections.defaultdict(set)
        name = _NEWER_SVD.get(self.name, self.svd_name)
        if name is None:
            return registers, interrupts
        document = _svd.load(
            _svd_dir(self.series) / f'{name}.svd')
        for key, (base, irq, items) in _compare.peripherals(document).items():
            if key.startswith(_export.SECURE):
                # the same registers at the address for the secure state
                continue
            for name, number in irq.items():
                interrupts[number].add(name.upper())
            for offset, places in items.items():
                registers[base + offset] += places
        return registers, interrupts

    @property
    def registers(self):
        """Registers in SVD: dict {address: list of (attributes, fields)}"""
        return self._svd[0]

    @property
    def svd_interrupts(self):
        """Interrupts in SVD: dict {number: set of names}"""
        return self._svd[1]

    @functools.cached_property
    def pin_trees(self):
        """Packages in STM32_open_pin_data or in a pack, roots of their XML files"""
        return [
            _pack.tree(path) if self.pack else ET.parse(path).getroot()
            for pins, codes, revision, path in _pin_files(self.line)
            if any(self._is_mine(pins, code, revision) for code in codes)]

    @functools.cached_property
    def versions(self):
        """Dict {instance: set of (name, version) of the peripheral}"""
        result = collections.defaultdict(set)
        for tree in self.pin_trees:
            for item in tree.iter(f'{_XMLNS}IP'):
                name = item.get('InstanceName')
                result[_PIN_NAMES.get(name, name)].add(
                    (item.get('Name'), item.get('Version')))
        return result

    @functools.cached_property
    def ports(self):
        """Letters of GPIO which have at least one pin in any package"""
        return {
            match[1] for tree in self.pin_trees
            for pin in tree.iter(f'{_XMLNS}Pin')
            for match in [_PORT.match(pin.get('Name'))] if match}

    @functools.cached_property
    def frequency(self):
        """The highest frequency of the core in MHz, None when it isn't known"""
        values = {
            item.text for tree in self.pin_trees
            for item in tree.iter(f'{_XMLNS}Frequency')}
        return int(values.pop()) if len(values) == 1 else None

    @functools.cached_property
    def dev_id(self):
        """DEV_ID of DBGMCU, None when it isn't known"""
        dies = {
            die.text for tree in self.pin_trees
            for die in tree.iter(f'{_XMLNS}Die')}
        if self.name in _DEV_ID_BY_MANUAL:
            return _DEV_ID_BY_MANUAL[self.name]
        return int(dies.pop()[3:], 16) if len(dies) == 1 else None


def find_mcu(name):
    """Mcu by the name of our chip"""
    match = re.match(rf'STM32({_LINE})', name)
    line = match and match[1]
    for header_line, suffix in header_paths(series_of(line)) if line else ():
        cores = _core_names(line, suffix) if header_line == line else {}
        if name in cores:
            return Mcu(name, line, suffix, cores[name])
    raise KeyError(f"no header of {name}")


def _facts(registers):
    """Set of (offset,) of registers and (offset, lsb, width) of fields

    Registers are a dict {offset: list of (attributes, fields)}. Names are not
    there, they are often different in SVD.
    """
    result = set()
    for offset, items in registers.items():
        result.add((offset,))
        for _, fields in items:
            result.update(
                (offset, lsb, field['width']) for lsb, field in fields.items())
    return result


def _block_facts(block, features, _cache={}):
    """The same as _facts() of a block"""
    # blocks can't be hashed, but their names are unique
    key = block.name, frozenset(features)
    if key not in _cache:
        result = set()
        for register in block.select(features):
            for _, offset in register.places():
                result.add((offset,))
                result.update(
                    (offset, lsb, field.width) for field in register.fields
                    for _, lsb in field.expand())
        _cache[key] = frozenset(result)
    return _cache[key]


def _region(addresses, base, end):
    """Items of a dict {address: value} as {offset: value}"""
    return {
        address - base: value for address, value in addresses.items()
        if base <= address < end}


def _extent(peripheral):
    """Offset of the end of the last register of our peripheral"""
    facts = _block_facts(peripheral.block, peripheral.features)
    return max(item[0] for item in facts) + 4


def _ends(bases, extents):
    """Dict {base: end of its region}, up to the next one

    Extents {base: size} are of the ones which are known to be bigger than _SPAN: ETH of
    F42x is only 0x3000 before DMA2D.
    """
    order = sorted(bases)
    return {
        base: min(following, base + (
            0x4000 if following - base > 0x4000
            else max(_SPAN, extents.get(base, 0))))
        for base, following in zip(order, [*order[1:], 1 << 32])}


def _stem(type_name):
    """Prefix of macros of a type: SPI for SPI_TypeDef"""
    return re.sub(r'(Type|_?TypeDef)$', '', type_name).partition('_')[0]


def _header_facts(mcu, base, end, stem):
    """What the header says about a peripheral

    Set of (offset,) and (offset, lsb, width) as in _facts(). Register in an array
    (CCR of DMA channels) has its fields only at the first one. Macros which
    don't belong to a register have their name instead of the offset.
    """
    facts = set()
    names = {}
    for address, places in sorted(mcu.header.registers.items()):
        if not base <= address < end:
            continue
        facts.add((address - base,))
        for place in places:
            name = place.name.partition('[')[0].upper()
            for key in (
                    name, re.sub(r'\d+', 'X', name), re.sub(r'\d+$', '', name),
                    re.sub(r'\d+$', 'X', name)):
                # register APB1FZ has macros APB1_FZ_*
                names.setdefault(key.replace('_', ''), address - base)
    for macro, (lsb, mask) in mcu.header.macros.items():
        if not macro.startswith(f'{stem}_') or not mask >> lsb & 1:
            continue
        words = macro.upper().split('_')[1:]
        # macro with only the name of the register is its only field (RTC_BKP0R)
        for count in range(len(words), 0, -1):
            if ''.join(words[:count]) in names:
                offset = names[''.join(words[:count])]
                break
        else:
            offset = macro
        facts.update(
            (offset, part, width)
            for _, part, width in _header.parts('', lsb, mask))
    return facts


@dataclasses.dataclass
class Instance:
    """Peripheral of an imported MCU, stem is the prefix of its macros"""
    name: str
    base: int
    end: int
    stem: str
    header_names: list


class Sources:
    """What sources say about one peripheral"""

    def __init__(self, mcu, base, end, stem, header_names):
        self.svd = _facts(_region(mcu.registers, base, end))
        self.header = _header_facts(mcu, base, end, stem)
        # facts of SVD about all instances with the same type
        self.siblings = []
        names = set(header_names)
        # all DMA have only one version. Version of GPIO is for alternate
        # functions of pins, not for its registers
        names.update('DMA' for name in header_names if name.startswith('DMA'))
        self.versions = set().union(
            *(mcu.versions.get(name, ()) for name in names))


class Reference:
    """Chip which is already described, with sources of its MCU"""

    def __init__(self, chip, mcu):
        self.chip = chip
        self.mcu = mcu
        extents = {
            item.base: _extent(item) for item in chip.peripherals.values()}
        self._ends = _ends(extents, extents)

    @functools.cached_property
    def places(self):
        """Dict {instance of the header: (our peripheral, distance)}"""
        result = {}
        for name, (_, address) in self.mcu.header.instances.items():
            for peripheral in self.chip.peripherals.values():
                if peripheral.base <= address < self._ends[peripheral.base]:
                    result[name] = peripheral.name, address - peripheral.base
        return result

    @functools.cached_property
    def stems(self):
        """Dict {our peripheral: prefix of its macros}"""
        result = {}
        instances = sorted(
            self.places.items(), key=lambda item: item[1][1], reverse=True)
        for name, (peripheral, _) in instances:
            result[peripheral] = _stem(self.mcu.header.instances[name][0])
        return result

    def size(self, name):
        """Size of the region of our peripheral"""
        base = self.chip.peripherals[name].base
        return self._ends[base] - base

    @functools.cache
    def sources(self, name):
        """Sources of our peripheral"""
        base = self.chip.peripherals[name].base
        return Sources(self.mcu, base, self._ends[base], self.stems[name], [
            header_name
            for header_name, (peripheral, _) in self.places.items()
            if peripheral == name])

    @functools.cache
    def similarity(self, mcu):
        """How similar is the MCU, 1 is the same header"""
        ours = set(self.mcu.header.macros.items())
        others = set(mcu.header.macros.items())
        return len(ours & others) / len(ours | others)

    def is_same_header(self, name, mcu, peripheral):
        """True if the header of the MCU says the same about our peripheral

        Peripheral is the one of the MCU, with the same block and address. What headers
        have different must be exactly what our data have different (features).
        """
        if name not in self.stems:
            return False
        base = self.chip.peripherals[name].base
        header = self.sources(name).header ^ _header_facts(
            mcu, base, self._ends[base], self.stems[name])
        ours, theirs = (
            _block_facts(item.block, item.features)
            for item in (peripheral, self.chip.peripherals[name]))
        return header == ours ^ theirs


@dataclasses.dataclass
class Proposal:
    """Block for one peripheral

    Numbers of differences from SVD and from the header which features don't
    explain are None when the source can't be used. Size is the number of
    registers and fields of the block. Version says whether it is the same as
    the one of the reference, None when it isn't known. Changes is the number of
    features which the reference has in another way, missing ones which every
    variant of the block has are counted more times.
    """
    instance: Instance
    reference: Reference | None = None
    model: str = ''
    block: _reader.Block | None = None
    features: tuple = ()
    svd: int | None = None
    header: int | None = None
    size: int = 0
    version: bool | None = None
    changes: int = 0
    is_same_series: bool = False
    is_by_manual: bool = False
    # the reference has another block, and the header confirms less than a half of what
    # is different in this one
    is_unconfirmed: bool = False
    extra: tuple = ()
    irq: dict = dataclasses.field(default_factory=dict)
    reset_value: dict = dataclasses.field(default_factory=dict)

    @property
    def difference(self):
        """All differences together, for the choice of the best reference

        SVD files of one series are of different age, so they count less there.
        """
        svd = self.svd or 0
        return (
            (svd / 2 if self.is_same_series else svd)
            + min(self.header or 0, _MAX_HEADER) + 2 * self.changes
            + (self.model != self.instance.name)
            * (_OTHER_NAME if self.is_same_series else 1))

    @property
    def is_usable(self):
        """Block is similar enough

        One source is enough, the other one can be wrong or for another MCU. Only
        a header of the same series is always for the right one.
        """
        if self.block is None:
            return False
        if self.is_by_manual:
            return True
        if self.is_unconfirmed:
            return False
        known =[item for item in (self.svd, self.header) if item is not None]
        limit = max(_MAX_DIFFERENCE, _MAX_PART * self.size)
        header_limit = max(_MAX_DIFFERENCE, _MAX_HEADER_PART * self.size)
        return bool(known) and min(known) <= limit and (
            not self.is_same_series or (self.header or 0) <= header_limit)

    @property
    def is_sure(self):
        """No source is against it and at least two of them agree"""
        votes = [
            None if self.svd is None else not self.svd,
            None if self.header is None else not self.header,
            self.version]
        return False not in votes and votes.count(True) >= 2


def _names(mcu, references):
    """Dict {instance of the header: (our name, distance or None)}

    Distance is None for a part of a peripheral which no reference has.
    """
    result = {}
    unknown = []
    for name, (type_name, address) in mcu.header.instances.items():
        if (
                name in _NOT_PERIPHERALS
                or name in _MISSING_PERIPHERALS.get(mcu.name, ())
                or name.startswith('GPIO') and mcu.ports
                and name[4:] not in mcu.ports):
            continue
        if name in _HEADER_NAMES.get(mcu.series, {}):
            result[name] = _HEADER_NAMES[mcu.series][name], 0
            continue
        for reference in references:
            if name in reference.places:
                our_name, distance = reference.places[name]
                if (reference.mcu.family != mcu.family
                        and (name in mcu.versions or name.endswith('_COMMON'))
                        and re.sub(r'\d', '', name)
                        == re.sub(r'\d', '', our_name)
                        and not any(
                            distance for other, distance
                            in reference.places.values()
                            if other == our_name)):
                    # DAC or DAC1 and ADC_COMMON or ADC1_COMMON depend on the
                    # series, COMP is more of them
                    our_name = name
                result[name] = our_name, distance
                break
        else:
            unknown.append((name, type_name, address))
    # FSMC_Bank1 and others, when FSMC alone doesn't have an instance
    banks = collections.defaultdict(list)
    for name, _, address in unknown:
        part = _PART.fullmatch(name)
        if part and part[1] not in mcu.header.instances:
            banks[part[1]].append(address)
    for name, type_name, address in unknown:
        part = _PART.fullmatch(name)
        near = [
            result[other] for other in result
            if 0 < address - mcu.header.instances[other][1] < _NEAR
            and _stem(mcu.header.instances[other][0]) == _stem(type_name)]
        if near:
            result[name] = near[0][0], None
        elif part and part[1] in mcu.header.instances:
            result[name] = part[1].upper(), None
        elif part and len(banks[part[1]]) > 1:
            result[name] = part[1].upper(), address - min(banks[part[1]])
        else:
            result[name] = name.upper(), 0
    return result


def _instances(mcu, references):
    """List of Instance: peripherals of the MCU with names as in our data"""
    found = {}
    for name, (our_name, distance) in _names(mcu, references).items():
        type_name, address = mcu.header.instances[name]
        names, places = found.setdefault(our_name, ([], []))
        names.append(name)
        if distance is not None:
            places.append((distance, address - distance, type_name))
    bases = {}
    for our_name, (names, places) in found.items():
        if places:
            base = min(places)[1]
            # two names of one instance: DAC and DAC1
            if base not in bases:
                bases[base] = our_name, _stem(min(places)[2]), names
                continue
            other, stem, others = bases[base]
            if our_name in mcu.versions and other not in mcu.versions:
                other = our_name
            bases[base] = other, stem, others + names
    for (chip, name), base in _BASES_BY_MANUAL.items():
        if chip == mcu.name:
            old = next((key for key, item in bases.items() if item[0] == name), None)
            bases[base] = bases.pop(old, (name, name, []))
    ends = _ends(bases, {
        base: max((
            _extent(reference.chip.peripherals[name])
            for reference in references if name in reference.chip.peripherals),
            default=0)
        for base, (name, _, _) in bases.items()})
    return [
        Instance(name, base, ends[base], stem, names)
        for base, (name, stem, names) in sorted(bases.items())]


def _vote(has, theirs, known, delta):
    """Vote of one source about registers and fields (delta) of a feature

    1: at least a half of them is new in the MCU, -1: most of them disappeared,
    0: nothing. Only registers which the source knows count. Field with another
    width is still there.
    """
    if not theirs or not known:
        return 0
    offsets = {item[0] for item in theirs | known}
    delta = {item for item in delta if item[0] in offsets}
    if has:
        kept = {item[:2] for item in theirs}
        gone = [item for item in delta & known if item[:2] not in kept]
        return -1 if 2 * len(gone) > len(delta) else 0
    new = delta & (theirs - known)
    return 1 if new and 2 * len(new) >= len(delta) else 0


def _is_forgotten(delta, theirs):
    """Header has registers of a feature, but SVD in none of more instances

    BRR of all GPIO is missing in old SVD files. When only some instances don't
    have it, they differ (LCKR of F0).
    """
    registers = {item for item in delta if len(item) == 1}
    return (
        bool(registers) and registers <= theirs.header
        and len(theirs.siblings) > 1
        and not any(registers & facts for facts in theirs.siblings))


def _select_features(
        block, features, theirs, known, is_same_series, is_same_version):
    """Features of the reference changed by the sources"""
    result = set(features)
    for feature in block.features:
        delta = (
            _block_facts(block, result | {feature})
            - _block_facts(block, result - {feature}))
        votes = [
            _vote(feature in result, new, old, delta)
            for new, old in (
                (theirs.svd, known.svd), (theirs.header, known.header))]
        if theirs.header and 2 * len(delta & theirs.header) < len(delta):
            # header is exact for the MCU, SVD can be shared by more of them
            votes[0] = min(votes[0], 0)
        if is_same_series and (
                is_same_version or _is_forgotten(delta, theirs)):
            # SVD files of one series are of different age
            votes[0] = 0
        if theirs.svd and not is_same_series and not delta & theirs.svd:
            # header has it in the type, but maybe not for this instance
            votes[1] = min(votes[1], 0)
        if delta and delta <= theirs.svd and not is_same_series:
            # macros of another series can have only other names
            votes[1] = max(votes[1], 0)
        if sum(votes) > 0:
            result.add(feature)
        elif sum(votes) < 0:
            result.discard(feature)
    return tuple(item for item in block.features if item in result)


def _common_features(block):
    """Features which all variants have: tim_v1_advanced without break isn't it"""
    return set.intersection(*map(set, block.variants.values()))


@functools.cache
def _other_blocks():
    """Dict {name: its versions made for imported chips, no reference has them}

    rtc_v2_l1_cat1 belongs to rtc_v2_l1, not to rtc_v2.
    """
    data = _reader.Data()
    used = {
        peripheral.block.name for name in _described_names()
        for peripheral in data.chip(name).peripherals.values()}
    result = collections.defaultdict(list)
    for vendor, name in data.block_names():
        if vendor == 'stm32' and name not in used:
            owner = max(
                (item for item in used if name.startswith(f'{item}_')),
                key=len, default=None)
            result[owner].append(data.block(vendor, name))
    return result


def _score(mcu, instance, theirs, reference, name, block=None):
    """Proposal by one peripheral of a reference

    With another block than the reference has, the header must have all what is
    different in it. SVD doesn't, one file is shared by more MCUs of the series.
    """
    known = reference.sources(name)
    peripheral = reference.chip.peripherals[name]
    is_other = block is not None
    block = block or peripheral.block
    is_same_series = reference.mcu.family == mcu.family
    version = (
        bool(theirs.versions & known.versions)
        if theirs.versions and known.versions else None)
    features = _select_features(
        block, [item for item in peripheral.features if item in block.features],
        theirs, known, is_same_series, version)
    # what other features, or the other block, explain
    explained = (
        _block_facts(peripheral.block, peripheral.features)
        ^ _block_facts(block, features))
    # region of a peripheral is up to the next described one, so there can be also
    # another peripheral behind it (TIM20 behind TIM17 of F303xC)
    size = min(
        instance.end - instance.base, reference.size(name))
    svd, header = (
        len({
            item for item in (new ^ old) - explained
            # macros without a known register have a name instead of the offset
            if isinstance(item[0], str) or item[0] < size})
        if new and old else None
        for new, old in (
            (theirs.svd, known.svd), (theirs.header, known.header)))
    is_unconfirmed = False
    if is_other and header is not None:
        changed = theirs.header ^ known.header
        header = len(changed ^ explained)
        # F401 has only a half of what is new in PWR of F42x
        is_unconfirmed = 2 * len(explained - changed) > len(explained)
    return Proposal(
        instance, reference, name, block, features, svd, header,
        len(_block_facts(block, features)), version,
        changes=len(set(features) ^ set(peripheral.features)) + is_other
        + _MISSING_PART * len(
            _common_features(block) & set(peripheral.features)
            - set(features)),
        is_same_series=is_same_series, is_unconfirmed=is_unconfirmed)


def _extra(proposal, theirs):
    """Registers and fields of the block which the MCU probably doesn't have

    Header of the reference has them and the one of the MCU doesn't. Bits linked
    to a missing peripheral aren't there, the reader removes them.
    """
    known = proposal.reference.sources(proposal.model).header
    if not known or not theirs.header:
        return ()
    gone = known - theirs.header
    # field with another width is still there
    kept = {item[:2] for item in theirs.header}
    result = []
    for register in proposal.block.select(proposal.features):
        for name, offset in register.places():
            if (offset,) in gone:
                result.append(name)
                continue
            result += [
                f'{name}.{field_name}' for field in register.fields
                if not field.peripherals and not field.memories
                for field_name, lsb in field.expand()
                if (offset, lsb, field.width) in gone
                and (offset, lsb) not in kept]
    return tuple(result)


def _reset_values(mcu, proposal):
    """Reset values which differ from the block, as in the reference

    Values of SVD are not used, the ones which differ from the reference were
    mostly errors in described chips.
    """
    def _defaults(block, features):
        return {
            element.name: element.reset_value
            for register in block.select(features)
            for element in register.elements()}

    defaults = _defaults(proposal.block, proposal.features)
    peripherals = proposal.reference.chip.peripherals
    model = peripherals[proposal.model]
    block = model.block.name
    # another block than the one of the reference can have own values, only what the
    # reference itself has different is taken over
    known = defaults if block == proposal.block.name else _defaults(
        model.block, model.features)
    # the one with the same name is better than the most similar one, without it
    # the most common value: only GPIOA has pins of the debugger, not GPIOJ
    same = peripherals.get(proposal.instance.name)
    models = [same] if same and same.block.name == block else [
        item for item in peripherals.values() if item.block.name == block]
    values = collections.defaultdict(collections.Counter)
    for item in models:
        for register in item.registers:
            for element in register.elements():
                values[element.name][element.reset_value] += 1
    result = {}
    for name, counts in values.items():
        value = counts.most_common(1)[0][0]
        if (defaults.get(name, value) != value
                and known.get(name, defaults[name]) != value):
            result[name] = value
    result.update(_RESET_VALUES_BY_MANUAL.get(
        (mcu.name, proposal.instance.name), {}))
    if proposal.instance.name == 'DBGMCU' and mcu.dev_id is not None:
        for name in {'IDCODE', 'IDC'} & defaults.keys():
            result.pop(name, None)
            if defaults[name] != mcu.dev_id:
                result[name] = mcu.dev_id
    return result


def _irq_name(name):
    """Name of an interrupt as in our data: DMA1_CH1 for DMA1_Channel1

    The same interrupt has one name in all series.
    """
    name = name.upper().replace('_CHANNEL', '_CH').replace('_STREAM', '_STR')
    name = name.replace('SPDIF_RX', 'SPDIF')
    return _IRQ_NAMES.get(name, name)


def _irq_owners(name):
    """Peripherals in the name of an interrupt

    USART3_4 is USART3 and USART4, USART3_6 all from USART3 to USART6.
    """
    result = []
    for part in name.split('_'):
        stem = result[-1].rstrip('0123456789') if result else ''
        number = result[-1][len(stem):] if result else ''
        if part.isdecimal() and number:
            result += [
                f'{stem}{item}'
                for item in range(int(number) + 1, int(part) + 1)]
        else:
            result.append(part)
    return result


def _assign_irq(mcu, proposals, references):
    """Give interrupts to proposals, return the ones without a peripheral"""
    owners = collections.defaultdict(set)
    for reference in references:
        for peripheral in reference.chip.all_peripherals.values():
            for irq in peripheral.irq:
                owners[irq, reference.chip.name].add(peripheral.name)
    unknown = []
    names = {
        name.upper(): proposal for proposal in proposals
        for name in proposal.instance.header_names}
    names.update({proposal.instance.name: proposal for proposal in proposals})
    for number, header_name in mcu.header.interrupts.items():
        header_name = header_name.upper()
        candidates = [
            header_name, _irq_name(header_name),
            *sorted(map(_irq_name, mcu.svd_interrupts.get(number, ())))]
        # owner which the MCU doesn't have isn't the right one: I2C4_EV in SVD is
        # FMPI2C1_EV of F410
        if (mcu.series, _irq_name(header_name)) in _IRQ_OWNERS_BY_MANUAL:
            candidates = [_irq_name(header_name)]
        name, found = next((
            (name, owners[name, reference.chip.name])
            for reference in references for name in candidates
            if (name, reference.chip.name) in owners
            and owners[name, reference.chip.name]
            & (names.keys() | _CORE_PERIPHERALS)),
            (_irq_name(header_name), set()))
        if found & _CORE_PERIPHERALS:
            continue
        found = found & names.keys()
        # HASH_CRS and DCMI_PSSI of L4+, SVD and the reference have only one of them
        shared = set(_irq_owners(header_name)) & names.keys()
        if found and found < shared:
            name, found = _irq_name(header_name), shared
        # TIM16_FDCAN_IT0 of G0, SVD has only TIM16
        elif found and header_name.startswith(f'{name}_'):
            name = _irq_name(header_name)
            found |= {
                item for item in names for part in header_name.split('_')
                if part in ('DAC', 'FDCAN') and item.rstrip('0123456789') == part}
        if found:
            # HASH_RNG, when the reference has only one of them
            found |= set(_irq_owners(name)) & names.keys()
        for candidate in (name, header_name):
            found = found or set(_irq_owners(candidate)) & names.keys()
        # USBWakeUp, OTG_FS_WKUP
        found = found or set(sorted((
            peripheral for peripheral in names
            if name.startswith(peripheral.removeprefix('USB_'))), key=len)[-1:])
        found |= names.keys() & set(
            _IRQ_OWNERS_BY_MANUAL.get((mcu.series, name), ()))
        for peripheral in found:
            names[peripheral].irq[name] = number
        if not found:
            unknown.append(header_name)
    return unknown


@functools.cache
def _block(name):
    """Block by its name, reading of the list of files for each of them is slow"""
    return _reader.Data().block('stm32', name)


def _without_reference(mcu, instance):
    """Proposal of a peripheral which no reference has"""
    name, features = _BLOCKS_WITHOUT_REFERENCE[mcu.name, instance.name]
    block = _block(name)
    return Proposal(
        instance, block=block, features=features,
        size=len(_block_facts(block, features)), is_by_manual=True,
        reset_value=dict(_RESET_VALUES_BY_MANUAL.get(
            (mcu.name, instance.name), {})))


def propose(mcu, references):
    """Tuple (list of Proposal, interrupts without a peripheral)

    Proposal is without a block when no reference has a similar peripheral.
    """
    references = sorted(
        references, key=lambda item: item.similarity(mcu), reverse=True)
    result = []
    instances = _instances(mcu, references)
    sources = {
        instance.name: Sources(
            mcu, instance.base, instance.end, instance.stem,
            instance.header_names)
        for instance in instances}
    for instance in instances:
        theirs = sources[instance.name]
        if (mcu.name, instance.name) in _BLOCKS_WITHOUT_REFERENCE:
            result.append(_without_reference(mcu, instance))
            continue
        theirs.siblings = [
            sources[item.name].svd for item in instances
            if item.stem == instance.stem and sources[item.name].svd]
        candidates = [
            _score(mcu, instance, theirs, reference, name, block)
            for reference in references
            for name, stem in reference.stems.items()
            if stem == instance.stem or name == instance.name
            for block in (None, *(
                _other_blocks().get(
                    reference.chip.peripherals[name].block.name, ())
                if reference.mcu.family == mcu.family else ()))]
        by_manual = _BLOCKS_BY_MANUAL.get((mcu.name, instance.name))
        if by_manual:
            # a version of a block from another series is in none of the candidates
            block = _reader.Data().block('stm32', by_manual)
            candidates = [
                item for item in candidates if item.block.name == by_manual
            ] or [
                _score(mcu, instance, theirs, item.reference, item.model, block)
                for item in candidates]
        if not candidates:
            result.append(Proposal(instance))
            continue
        # another series only when the own one doesn't have such peripheral, its
        # header isn't trusted, so it hides differences
        candidates = [
            item for item in candidates
            if item.is_same_series and item.is_usable
            and (item.version is not False or not item.svd and not item.header)
            ] or candidates
        # min() returns the first one, so the most similar MCU wins
        best = min(candidates, key=lambda item: (
            item.difference, item.version is False))
        features = (
            mcu.own_features(instance.name, best.features)
            | set(_FEATURES_BY_MANUAL.get((mcu.name, instance.name), ()))
        ) - set(_NOT_FEATURES_BY_MANUAL.get((mcu.name, instance.name), ()))
        best.features = tuple(
            item for item in best.block.features if item in features)
        best.is_by_manual = bool(by_manual)
        best.extra = _extra(best, theirs)
        best.reset_value = _reset_values(mcu, best)
        result.append(best)
    unknown = _assign_irq(mcu, result, references)
    by_manual = {}
    for item in result:
        rules = _IRQS_BY_MANUAL.get((mcu.name, item.instance.name), {})
        by_manual |= rules
        item.irq = {
            name: number for name, number in (item.irq | rules).items()
            if number is not False}
    numbers = {name.upper(): number for number, name in mcu.header.interrupts.items()}
    return result, [
        name for name in unknown
        if name not in by_manual and numbers[name] not in [
            number for number in by_manual.values() if number is not False]]


@functools.cache
def _described_names():
    """Names of chips which were not imported"""
    data = _reader.Data()
    return tuple(
        name for name in data.chip_names()
        if 'imported' not in data.chip_table(name))


@functools.cache
def load_references(without=None):
    """List of Reference: all described chips, imported ones are not used"""
    data = _reader.Data()
    return [
        Reference(data.chip(name), find_mcu(name))
        for name in _described_names() if name != without]


def _key(name):
    """Key in TOML, ACR.LATENCY is one key"""
    return json.dumps(name) if '.' in name else name


def _toml(value, is_hexadecimal=False):
    """Value in TOML, addresses are always hexadecimal"""
    if isinstance(value, bool):
        return str(value).lower()
    if isinstance(value, int):
        return f'0x{value:08X}' if is_hexadecimal else str(value)
    if isinstance(value, float):
        return str(value)
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, dict):
        items = ', '.join(
            f'{_key(key)} ='
            f" {_toml(item, is_hexadecimal or key in (*_ADDRESSES, 'secure'))}"
            for key, item in value.items())
        return f'{{ {items} }}'
    return f"[{', '.join(_toml(item, is_hexadecimal) for item in value)}]"


def _table_lines(name, table, notes=()):
    """Lines of the core, memories or of one peripheral, notes are its comments

    Tables of the core, memories, clocks, constants and requests have own
    headers, also the ones in a list (clocks.flash).
    """
    lists = {
        key: value for key, value in table.items()
        if name == 'clocks' and isinstance(value, list)}
    inner = {
        key: value for key, value in table.items()
        if isinstance(value, dict) and (
            name in ('core', 'memory', 'clocks')
            or key in ('values', 'requests'))}
    lines = [
        f"{key} = {_toml(value, key in _HEXADECIMAL)}"
        for key, value in table.items() if key not in {**inner, **lists}]
    result = ['', *(f'# {note}' for note in notes)]
    if lines:
        result += [f'[{name}]', *lines]
    for key, items in inner.items():
        if lines or key != next(iter(inner)):
            result.append('')
        result.append(f'[{name}.{key}]')
        result += [
            f"{_key(item)} = {_toml(value, item in _HEXADECIMAL)}"
            for item, value in items.items()]
    for key, tables in lists.items():
        for items in tables:
            result += ['', f'[[{name}.{key}]]', *(
                f'{_key(item)} = {_toml(value)}'
                for item, value in items.items())]
    return result


def _table_text(comment, table, notes):
    """Chip table in TOML, notes are {peripheral: its comments}"""
    lines = [f'# {line}'.rstrip() for line in comment] + ['']
    lines += [
        f'{key} = {_toml(value, key in _HEXADECIMAL)}'
        for key, value in table.items() if not isinstance(value, dict)]
    for name, item in table.items():
        if isinstance(item, dict):
            lines += _table_lines(name, item, notes.get(name, ()))
    return '\n'.join(lines) + '\n'


def _difference(base, table):
    """What must be in a table which includes the base to get this one

    It is the opposite of merging in the reader. Not everything can be removed
    there, so the result must be verified.
    """
    result = {}
    for key, value in table.items():
        old = base.get(key)
        # sizes of a memory are replaced as a whole, too
        if key not in base or key == 'size' or not isinstance(
                value, dict) or not isinstance(old, dict):
            if key not in base or old != value:
                result[key] = value
        elif key == 'requests':
            # channels of one request are replaced as a whole
            result[key] = {
                name: item for name, item in value.items()
                if old.get(name) != item}
            result[key].update(
                (name, False) for name in old if name not in value)
        else:
            result[key] = _difference(old, value)
        if result.get(key) == {}:
            del result[key]
    for key, old in base.items():
        if key in table:
            continue
        if isinstance(old, dict) and not key.isupper():
            result[key] = dict.fromkeys(old, False)
        else:
            result[key] = [] if isinstance(old, list) else False
    return result


def _core_table(mcu, references):
    """Core as in the most similar MCU of the series, changed by the header

    Series or line without a described MCU is in _CORES.
    """
    known = next((
        _CORES[key] for key in (mcu.name, mcu.line, mcu.series) if key in _CORES), None)
    if known:
        name, changes = known
        core = _reader.Data().chip_table(name)['core'] | changes
    else:
        reference = max(
            (item for item in references if item.mcu.series == mcu.series),
            key=lambda item: item.similarity(mcu))
        core = _reader.Data().chip_table(reference.chip.name)['core']
    count = _FIXED_INTERRUPTS.get(
        core['block'], max(mcu.header.interrupts) + 1)
    features = [
        name for name in core.get('features', [])
        if mcu.header.value(f'__{name.upper()}_PRESENT') != 0]
    result = {'block': core['block']}
    if features:
        result['features'] = features
    result['priority_bits'] = mcu.header.value('__NVIC_PRIO_BITS')
    result['interrupts'] = count
    for name, table in core.items():
        if not isinstance(table, dict):
            continue
        if name == 'FPU':
            if 'fpu' not in features:
                continue
            table = table | {'irq': {
                irq.upper(): number
                for number, irq in mcu.header.interrupts.items()
                if irq.upper() == 'FPU'}}
        if name == 'SCNSCB':
            # number of registers for interrupts
            table = {'reset_value': {'ICTR': (count - 1) // 32}}
        # it was measured only on the reference
        table = {
            key: value for key, value in table.items() if key != 'measured'}
        if table:
            result[name] = table
    # units of the core table which the vendor left out: TPIU of N6
    result |= dict.fromkeys(core.get('missing', ()), False)
    return result


def _owner(name, peripherals):
    """Peripheral in a name of a request or of a trigger (TIM1_CH1)"""
    return next((
        item for item in sorted(peripherals, key=len, reverse=True)
        if name == item or name.startswith(f'{item}_')), None)


def _own_names(table, reference, names):
    """Items of a table without the ones of peripherals which don't exist"""
    return {
        key: value for key, value in table.items()
        if _owner(key, reference.chip.peripherals) in (None, *names)}


def _values(table, proposal, names):
    """Constants which depend on the chip, as in the reference of the same series"""
    if not proposal.is_same_series:
        return {}
    values = table[proposal.model].get('values', {})
    if isinstance(values, str):
        values = table[values]['values']
    known = {
        f'{register.name}.{field.name}'
        for register in proposal.block.select(proposal.features)
        for field in register.fields}
    result = {
        key: _own_names(items, proposal.reference, names)
        for key, items in values.items() if key in known}
    return {key: items for key, items in result.items() if items}


def _requests(table, proposal, names, remaps):
    """DMA requests, as in the reference of the same series

    Remaps are fields of SYSCFG, a request which needs another one is left out.
    """
    if not proposal.is_same_series:
        return {}
    result = {}
    for name, item in _own_names(
            table[proposal.model].get('requests', {}), proposal.reference,
            names).items():
        if isinstance(item, dict):
            item = {
                channel: value for channel, value in item.items()
                if not isinstance(value, str) or all(
                    part.partition('=')[0].strip() in remaps
                    for part in value.split(','))}
        if item != {}:
            result[name] = item
    return result


@functools.cache
def _groups(kind):
    """Groups of MCUs with data by manuals, see the files in docs/import"""
    result = []
    for path in sorted(_BY_MANUAL.glob(f'{kind}*.toml')):
        (groups,) = tomllib.loads(path.read_text(encoding='utf-8')).values()
        result += groups
    return result


def _group(kind, chip):
    """Group of the MCU, None when it isn't in the file"""
    groups = [
        group for group in _groups(kind)
        if chip != group['base'] and any(
            fnmatch.fnmatchcase(chip, item) for item in group['chips'])]
    if len(groups) > 1:
        raise ValueError(f"{chip} is in more groups of {kind}")
    return groups[0] if groups else None


def _request_group(chip):
    """Group of the MCU, None when it has the same requests as its reference"""
    return _group(_REQUESTS, chip)


def _merged(base, changes):
    """Tables {name: attributes} with changed attributes, false removes them"""
    result = {
        name: base.get(name, {}) | item if isinstance(item, dict) else item
        for name, item in {**base, **changes}.items()}
    return {
        name: {
            key: value for key, value in item.items() if value is not False}
        for name, item in result.items() if item is not False}


def _memory_table(memory, codes, names, where):
    """One memory with codes and peripherals of the MCU, None when it has none"""
    owners = memory.get('peripheral', [])
    owners = [owners] if isinstance(owners, str) else owners
    if owners and owners[0] not in names:
        return None
    memory = memory | {
        'dma': [name for name in memory['dma'] if name in names]}
    if len(owners) > 1:
        owners = [name for name in owners if name in names]
        memory['peripheral'] = owners if len(owners) > 1 else owners[0]
    if isinstance(memory['size'], dict):
        unknown = [code for code in codes if code not in memory['size']]
        if unknown or not codes:
            raise ValueError(f"{where}: no size for {' '.join(unknown)}")
        sizes = {code: memory['size'][code] for code in codes}
        is_same = len(set(sizes.values())) == 1
        memory['size'] = sizes[codes[0]] if is_same else sizes
    return memory


def _memories_by_manual(group, codes, names):
    """Tuple (memory, factory): tables of the chip

    Codes of FLASH size and names of peripherals are the ones of the MCU.
    """
    base = _reader.Data().chip_table(group['base'])
    memories = _merged(
        {name: item for name, item in base['memory'].items() if name.isupper()},
        {name: item for name, item in group.items() if name.isupper()})
    memories = {
        name: _memory_table(item, codes, names, f"{group['chips']}.{name}")
        for name, item in memories.items()}
    factory = _merged(base['factory'], group.get('factory', {}))
    for item in factory.values():
        if 'temperature' in item:
            item['ref'] = group['calibration']
    return {
        'ref': group['ref'],
        **{name: item for name, item in memories.items() if item}}, factory


def _requests_by_manual(group, dma, names):
    """DMA requests of one DMA, only of existing peripherals"""
    requests = _reader.Data().chip_table(group['base']).get(
        dma, {}).get('requests', {}) | group.get(dma, {})
    return {
        name: item for name, item in requests.items()
        if item is not False and _owner(name, names) is not None}


def _notes(chip, proposal):
    """Comments of one peripheral: where it is from and what is doubtful"""
    if proposal.reference is None:
        return ['by the manual, not compared with a described chip']
    source =f'{proposal.reference.chip.name}.{proposal.model}'
    differences = [
        f'{count} in {name}'
        for name, count in (('SVD', proposal.svd), ('header', proposal.header))
        if count]
    result = [f'as {source}' + (
        f", differences: {', '.join(differences)}" if differences else '')]
    if proposal.extra:
        result += textwrap.wrap(
            f"not in the header: {' '.join(proposal.extra)}", 82,
            subsequent_indent='    ', break_long_words=False,
            break_on_hyphens=False)
    group = _request_group(chip)
    if group and proposal.block.channels:
        result += textwrap.wrap(
            f"requests by {group['ref']}", 82, subsequent_indent='    ')
    return result


def _peripheral_table(chip, proposal, table, names, remaps, done):
    """Table of one peripheral, done are {name: constants} of previous ones"""
    result = {
        'block': proposal.block.name, 'base': proposal.instance.base,
        'features': list(proposal.features), 'irq': proposal.irq,
        'reset_value': proposal.reset_value}
    values = _VALUES_BY_MANUAL.get((chip, proposal.instance.name), {})
    if proposal.reference is not None:
        values = _values(table, proposal, names) | values
    result['values'] = next(
        (name for name, item in done.items() if item == values), values)
    if values and result['values'] is values:
        done[proposal.instance.name] = values
    group = _request_group(chip)
    if group and proposal.block.channels:
        requests = _requests_by_manual(group, proposal.instance.name, names)
    elif proposal.reference is not None:
        requests = _requests(table, proposal, names, remaps)
    else:
        requests = {}
    if requests:
        outputs = _OUTPUTS_BY_MANUAL.get((chip, proposal.instance.name))
        if outputs:
            result['outputs'] = outputs
        elif proposal.reference is not None:
            result['outputs'] = table[proposal.model].get('outputs')
        elif group:
            # DMA of a multiplexer, only the ones which the MCU has
            base = _reader.Data().chip_table(group['base'])
            result['outputs'] = [
                name for name in base.get(
                    proposal.instance.name, {}).get('outputs', ())
                if name in names]
        result['requests'] = requests
    return {key: value for key, value in result.items() if value or value == 0}


def chip_table(mcu, proposals, references):
    """Table of the chip, as the reader has it"""
    data = _reader.Data()
    usable = [item for item in proposals if item.is_usable]
    names = {item.instance.name for item in proposals}
    remaps = {
        field.name for item in usable if item.instance.name == 'SYSCFG'
        for register in item.block.select(item.features)
        for field in register.fields}
    codes = sorted(
        {_DEVICE.fullmatch(device)[3] for device in mcu.devices},
        key=_FLASH_CODES.index)
    result = {'devices': mcu.device_names, 'imported': True}
    if len(usable) < len(proposals):
        result['incomplete'] = True
    if mcu.svd_name and mcu.svd_name != mcu.name:
        result['svd'] = mcu.svd_name
    result['core'] = _core_table(mcu, references)
    group = _group(_MEMORIES, mcu.name)
    if group:
        result['memory'], result['factory'] = _memories_by_manual(
            group, codes, names)
    if mcu.name in _CLOCKS_BY_MANUAL:
        name, ref = _CLOCKS_BY_MANUAL[mcu.name]
        result['clocks'] = data.chip_table(name)['clocks'] | {'ref': ref}
    elif mcu.name in _CLOCK_TABLES:
        result['clocks'] = _CLOCK_TABLES[mcu.name]
    elif mcu.frequency:
        # limits of buses and wait states are only in manuals
        result['clocks'] = {
            'ref': mcu.pack or 'STM32_open_pin_data', 'max': {'SYSCLK': mcu.frequency}}
    offset = mcu.header.secure_offset
    if offset:
        result['secure_offset'] = offset
    done = {}
    for item in usable:
        table = _peripheral_table(
            mcu.name, item,
            item.reference and data.chip_table(item.reference.chip.name),
            names, remaps, done)
        # GPU2D of U5 has no instance in the header, only both addresses
        header_names = item.instance.header_names
        if offset and header_names and not mcu.header.secure.keys() & set(header_names):
            table['secure'] = False
        result[item.instance.name] = table
    # block and features are enough to say which functions of pins exist
    pins = _pins.chip_pins(mcu, {
        item.instance.name: item for item in usable})
    if pins:
        result['pins'] = pins
    return result


def _comment(mcu, proposals, unknown):
    """Lines of the comment at the beginning of a chip table"""
    missing = [item for item in proposals if not item.is_usable]
    # headers in packs aren't under the license of cmsis-device-*
    svd = f'SVD file {mcu.svd_name}' if mcu.svd_name else ''
    origin = [
        f"Derived from {f'{svd} (Apache-2.0), ' if svd else ''}CMSIS header"
        f" {mcu.header_name} and",
        f"descriptors of {mcu.pack} (BSD-3-Clause) of STMicroelectronics, changed:",
    ] if mcu.pack else [
        f"Derived from {f'{svd}, ' if svd else ''}CMSIS header {mcu.header_name}"
        " (Apache-2.0)",
        "and STM32_open_pin_data (BSD-3-Clause) of STMicroelectronics, changed:"]
    comment = [
        "SPDX-License-Identifier: Apache-2.0 AND BSD-3-Clause AND MIT", "", *origin,
        "blocks are the ones of other chips, memories by manuals are from",
        "docs/import/memories.toml.", "",
        "Imported by tools/importer.py, nobody has reviewed or measured it. Who"
        " fixes",
        "something here must change imported to \"changed\", then it isn't"
        " written again."]
    if mcu.name in _NOTES:
        comment += ["", *textwrap.wrap(_NOTES[mcu.name], 82)]
    if missing:
        comment += ["", "Not described, no block is similar enough:"]
        comment += [
            f"    {item.instance.name} at {_toml(item.instance.base, True)}" + (
                f": {item.block.name} differs in"
                + ' and'.join(
                    f' {count} of {name}' for name, count
                    in (('SVD', item.svd), ('header', item.header)) if count)
                if item.block else '')
            for item in missing]
    if unknown:
        comment += ["", f"Interrupts without a peripheral: {' '.join(unknown)}"]
    return comment


@dataclasses.dataclass
class Result:
    """One imported chip, before it is written

    Group are MCUs which can include each other: the same series and DEV_ID.
    Table is None when nothing should be written.
    """
    name: str
    path: pathlib.Path
    group: tuple
    report: list
    comment: list = dataclasses.field(default_factory=list)
    table: dict | None = None
    notes: dict = dataclasses.field(default_factory=dict)

    def text(self, base=None):
        """Text of the chip table, with a base only what differs from it"""
        if base is None:
            return _table_text(self.comment, self.table, self.notes)
        # what says who the chip is and who reviewed it is never taken over
        own = {
            'devices': self.table['devices'],
            'imported': _IMPORTED,
            'incomplete': self.table.get('incomplete', False),
            'svd': self.table.get('svd', self.name)}
        table = {'include': [base.name], **own, **_difference(
            {key: value for key, value in base.table.items()
             if key not in own},
            {key: value for key, value in self.table.items()
             if key not in own})}
        comment = [
            *self.comment, "",
            f"Only what differs from {base.name} is here, both have the same"
            " DEV_ID."]
        other = [
            f"    {name}: {note}" if not index else f"    {note}"
            for name, notes in self.notes.items()
            if name not in table and notes != base.notes.get(name)
            # only where it is from isn't interesting
            and (len(notes) > 1 or ', differences: ' in notes[0])
            for index, note in enumerate(notes)]
        if other:
            comment += ["", "Included, but with other notes:", *other]
        return _table_text(comment, table, self.notes)


def _content(text):
    """Number of lines of a table without comments and empty ones"""
    return sum(
        bool(line) and not line.startswith('#') for line in text.splitlines())


def _comparable(chip):
    """Chip where the order of DMA routes doesn't matter"""
    return dataclasses.replace(
        chip, routes=tuple(sorted(chip.routes, key=repr)))


def _write_group(results, bases, fixed):
    """Write chips of one group, return lines of the report

    Bases are chips of the group which somebody has changed, so they aren't
    written, but the others can include them. Fixed are names of chips which
    changed chips include, they must stay complete. Chip which the reader
    refuses isn't kept, it needs new blocks first.
    """
    report = []
    chips = {}
    for item in results:
        item.path.parent.mkdir(exist_ok=True)
        item.path.write_text(item.text())
    data = _reader.Data()
    for item in results:
        try:
            chips[item.name] = _comparable(data.chip(item.name))
        except _reader.DataError as error:
            item.path.unlink()
            report.append(f"{item.name}: error: not imported, {error}")
    bases = list(bases)
    # the smallest one is the first, so others only add something to it
    for item in sorted(
            (item for item in results if item.name in chips),
            key=lambda item: (len(item.table), item.name)):
        full = item.text()
        limit = _MAX_INCLUDED_PART * _content(full)
        texts = sorted(
            (item.text(base) for base in bases), key=_content)
        for text in texts if item.name not in fixed else ():
            if _content(text) > limit:
                continue
            item.path.write_text(text)
            try:
                if _comparable(_reader.Data().chip(item.name)) == chips[
                        item.name]:
                    break
            except _reader.DataError:
                pass
        else:
            item.path.write_text(full)
            bases.append(item)
    return report


def _write(results, pool):
    """Write all imported chips, return lines of the report"""
    data = _reader.Data()
    names = {item.name for item in results}
    # chips changed by hand, an included one could change them
    others = {
        name: data.chip_table(name) for name in data.chip_names()
        if name not in names}
    bases = collections.defaultdict(list)
    fixed = set()
    for name, table in others.items():
        includes = data.includes(name)
        fixed.update(includes)
        if table.get('imported') and not includes:
            mcu = find_mcu(name)
            bases[mcu.group].append(Result(
                name, chip_path(name), mcu.group, [], table=table))
    groups = collections.defaultdict(list)
    for item in results:
        # without DEV_ID each one is alone
        groups[
            item.group if item.group[1] is not None else item.name
        ].append(item)
    reports = pool.map(
        _write_group, groups.values(),
        [bases.get(key, []) for key in groups], [fixed] * len(groups))
    report = [line for lines in reports for line in lines]
    data = _reader.Data()
    for name, table in others.items():
        try:
            is_same = data.chip_table(name) == table
        except _reader.DataError:
            is_same = False
        if not is_same:
            report.append(
                f"{name}: error: it includes an imported chip which is"
                " different now")
    return report


def _with_group(names):
    """Names and all other imported chips which can include them"""
    data = _reader.Data()
    groups = {mcu.group for mcu in map(find_mcu, names)}
    others = []
    for name in data.chip_names():
        if (name not in names
                and data.chip_table(name).get('imported') is _IMPORTED):
            mcu = find_mcu(name)
            if mcu.dev_id is not None and mcu.group in groups:
                others.append(name)
    return [*names, *others]


def _import(name, is_dry_run):
    """Import one chip, return its Result, nothing is written yet"""
    mcu = find_mcu(name)
    references = load_references()
    proposals, unknown = propose(mcu, references)
    missing = [item.instance.name for item in proposals if not item.is_usable]
    report = [
        f"{name}: {len(proposals) - len(missing)} of {len(proposals)}"
        f" peripherals, {sum(item.is_sure for item in proposals)} sure"
        + (f", missing {' '.join(missing)}" if missing else '')
        + (f", unknown interrupts {' '.join(unknown)}" if unknown else '')]
    result = Result(name, chip_path(name), mcu.group, report)
    if is_dry_run:
        report += [
            f"  {item.instance.name}: {_describe(item)}" for item in proposals
            if not item.is_sure]
    else:
        result.comment = _comment(mcu, proposals, unknown)
        result.table = chip_table(mcu, proposals, references)
        result.notes = {
            item.instance.name: _notes(mcu.name, item) for item in proposals
            if item.is_usable}
    return result


def _selected(patterns):
    """Names of chips which can be imported: STM32F4, F4 or STM32F405

    MCUs which are in no pack (U335) are left out, header alone isn't enough: it has
    one type for all instances of a peripheral. The ones described by the manual are in
    DEVICES of their series.
    """
    data = _reader.Data()
    done = {
        name for name in data.chip_names()
        if data.chip_table(name).get('imported') is not _IMPORTED}
    names = [
        name
        for series in sorted(_SERIES.keys() | {
            path.name.removeprefix('cmsis-device-')
            for path in _SOURCES.glob('cmsis-device-*')})
        for key in header_paths(series) for name in _core_names(*key)]
    prefixes = tuple(
        f"STM32{pattern.upper().removeprefix('STM32')}" for pattern in patterns)
    return [
        name for name in names
        if name.upper().startswith(prefixes) and name not in done
        and find_mcu(name).devices]


def _describe(proposal):
    """One proposal as a text"""
    if proposal.block is None:
        return "no block"
    if proposal.reference is None:
        return (
            f"{proposal.block.name} [{' '.join(proposal.features)}] by the"
            " manual")
    return (
        f"{proposal.block.name} [{' '.join(proposal.features)}] by"
        f" {proposal.reference.chip.name}.{proposal.model}, svd {proposal.svd},"
        f" header {proposal.header} of {proposal.size}, version"
        f" {proposal.version}")


def _changed_resets(block, features, registers):
    """Dict {register: reset value} of the ones which differ from the block"""
    defaults = {
        element.name: element.reset_value
        for register in block.select(features)
        for element in register.elements()}
    return {
        element.name: element.reset_value
        for register in registers for element in register.elements()
        if element.reset_value != defaults[element.name]}


def _check(name):
    """Tuple (counts, lines): differences of the import from our data"""
    data = _reader.Data()
    chip = data.chip(name)
    references = load_references(without=name)
    blocks = {
        peripheral.block.name for reference in references
        for peripheral in reference.chip.peripherals.values()}
    proposals, unknown = propose(find_mcu(name), references)
    proposals = {item.instance.name: item for item in proposals}
    count = collections.Counter()
    lines = []
    for key in sorted(chip.peripherals.keys() | proposals.keys()):
        ours, proposal = chip.peripherals.get(key), proposals.get(key)
        if ours is None or proposal is None:
            kind = 'missing' if proposal is None else 'extra'
            count[kind] += 1
            lines.append(f"  {key}: {kind}")
            continue
        if proposal.block is None or proposal.block.name != ours.block.name:
            kind = 'block' if ours.block.name in blocks else 'new'
        elif set(proposal.features) != set(ours.features):
            kind = 'features'
        else:
            kind = 'right'
        state = (
            'sure' if proposal.is_sure
            else 'unsure' if proposal.is_usable else 'refused')
        count[f'{kind} {state}'] += 1
        lines.append(
            f"  {key}: {kind} {state}: {_describe(proposal)}" + (
                '' if kind == 'right' else
                f", ours {ours.block.name} [{' '.join(ours.features)}]"))
        if kind == 'right':
            expected = _changed_resets(
                ours.block, ours.features, ours.registers)
            for register in sorted(
                    expected.keys() | proposal.reset_value.keys()):
                value = proposal.reset_value.get(register)
                if expected.get(register) != value:
                    count['reset'] += 1
                    lines.append(
                        f"  {key}.{register}: reset {value}, ours"
                        f" {expected.get(register)}")
        if ours.base != proposal.instance.base:
            count['base'] += 1
            lines.append(f"  {key}: base {proposal.instance.base:#x}")
        if ours.irq != proposal.irq:
            count['irq'] += 1
            lines.append(f"  {key}: irq {proposal.irq}, ours {ours.irq}")
    if unknown:
        lines.append(f"  interrupts without peripheral: {' '.join(unknown)}")
    total = ', '.join(f"{count[key]} {key}" for key in sorted(count))
    return count, [
        f"{name}: {len(chip.peripherals)} peripherals, {total}", *lines]


def main():
    parser = argparse.ArgumentParser(
        prog='python3 -m tools.importer',
        description="Import MCUs by the ones which are already described")
    parser.add_argument(
        '--check', action='store_true',
        help="hide each described chip, import it and compare the result")
    parser.add_argument(
        '--dry-run', action='store_true', help="don't write any chip table")
    parser.add_argument(
        'chips', nargs='*', help="names or their beginnings: STM32F4, F405")
    args = parser.parse_args()
    if not args.check:
        if not args.chips:
            parser.error("which chips?")
        names = _selected(args.chips)
        if not args.dry_run:
            names = _with_group(names)
        with futures.ProcessPoolExecutor(6) as pool:
            results = list(pool.map(
                _import, names, [args.dry_run] * len(names), chunksize=4))
            print('\n'.join(
                line for result in results for line in result.report))
            errors = [] if args.dry_run else _write(results, pool)
        if errors:
            print('\n'.join(errors))
        return bool(errors)
    total = collections.Counter()
    with futures.ProcessPoolExecutor(6) as pool:
        for count, lines in pool.map(
                _check, args.chips or _described_names()):
            total += count
            print('\n'.join(lines))
    print("all:", ', '.join(f"{total[key]} {key}" for key in sorted(total)))
    return 0


if __name__ == '__main__':
    sys.exit(main())

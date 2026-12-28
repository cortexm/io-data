"""Tests of memories, factory values, DMA requests and constants of a chip"""

import contextlib
import io
import pathlib
import re
import tempfile
import tomllib
import unittest

from io_data import cli as _cli
from io_data import device as _device
from io_data import memory as _memory
from io_data import reader as _reader
from tools import matrix as _matrix

DMA = '''
channels = "CxCR"
request = "CSELR.CxS"

[variants]
default = []

[CxCR]
address_offset = 0x08
count = 3
step = 0x14
first = 1
EN = { bits = { lsb = 0 } }

[CSELR]
address_offset = 0xA8
CxS = { bits = { lsb = 0, width = 4, count = 3, first = 1 } }
'''

# multiplexer: channel has its own register
MUX = '''
channels = "CxCR"
request = "CxCR.ID"

[variants]
default = []

[CxCR]
address_offset = 0x00
count = 6
ID = { bits = { lsb = 0, width = 7 } }
SYNC = { bits = { lsb = 24, width = 3 } }
'''

SYSCFG = '''
[variants]
default = []

[CFGR]
address_offset = 0x04
A_RMP = { bits = { lsb = 8 }, values = { CH1 = 0, CH2 = 1 } }
B_RMP = { bits = { lsb = 9 }, values = { OFF = 0, ON = 1 } }
'''

RCC = '''
[variants]
default = []

[ENR]
address_offset = 0x10
role = "enable"
SRAM2EN = { bits = { lsb = 1 }, memory = "SRAM2" }
CCMEN = { bits = { lsb = 2 }, memory = "CCM" }
ANYEN = { bits = { lsb = 3 } }
'''

UART = '''
[variants]
default = []

[CR]
address_offset = 0x00
SOURCE = { bits = { lsb = 0, width = 2 } }
KIND = { bits = { lsb = 2 }, values = { ONE = 0, TWO = 1 } }
'''

CHIP = '''
[RCC]
block = "rcc"
base = 0x40000000

[SYSCFG]
block = "syscfg"
base = 0x40000400

[DMA1]
block = "dma"
base = 0x40001000

[DMA2]
block = "dma"
base = 0x40001400

[UART1]
block = "uart"
base = 0x40002000

[UART2]
block = "uart"
base = 0x40002400
'''

MEMORY = '''
[memory]
ref = "RM"

[memory.FLASH]
base = 0x08000000
size = { 8 = "64K", B = "128K" }
access = "rx"
dma = ["DMA1"]
sectors = [{ count = 4, size = "16K" }, { count = 1, size = "64K" }]
program = [2]

[memory.SRAM1]
base = 0x20000000
size = { 8 = "4K", B = "8K" }
access = "rwx"
dma = ["DMA1", "DMA2"]

[memory.SRAM2]
base = 0x10000000
size = 1024
access = "rw"
dma = []
aliases = [0x20002000]
'''


class _TestChip(unittest.TestCase):
    """Chip from temporary files"""

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        # chip/1.toml is CHIP1
        self.path = pathlib.Path(directory.name) / 'chip'
        for name, text in {
                'dma': DMA, 'mux': MUX, 'syscfg': SYSCFG, 'rcc': RCC,
                'uart': UART}.items():
            self._write(f'blocks/{name}', text)

    def _write(self, name, text):
        path = self.path / f'{name}.toml'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def _chip(self, text):
        self._write('1', text)
        return _reader.Data(self.path.parent).chip('CHIP1')

    def _error(self, message, text):
        with self.assertRaisesRegex(_reader.DataError, message):
            self._chip(text)


class TestMemory(_TestChip):
    """Memories of a chip"""

    def _memory(self, text):
        """Chip with one more memory at a free place"""
        return self._chip(CHIP + (
            '[memory.X]\nbase = 0x60000000\nsize = "64K"\naccess = "rx"\n'
            'dma = []\n') + text).memories()['X']

    def _memory_error(self, message, text):
        with self.assertRaisesRegex(_reader.DataError, message):
            self._memory(text)

    def test_codes(self):
        """Sizes depend on the code of FLASH size"""
        chip = self._chip(CHIP + MEMORY)
        self.assertEqual(chip.flash_codes, ('8', 'B'))
        sizes = {
            code: [memory.size for memory in chip.memories(code).values()]
            for code in chip.flash_codes}
        self.assertEqual(sizes, {
            '8': [0x10000, 0x1000, 0x400], 'B': [0x20000, 0x2000, 0x400]})
        for code in (None, 'C'):
            with self.assertRaisesRegex(_reader.DataError, 'one of 8, B'):
                chip.memories(code)
        self._error(
            'other codes', CHIP + MEMORY.replace('B = "8K"', 'C = "8K"'))
        self._error(
            'not a code', CHIP + MEMORY.replace('{ 8 = "4K"', '{ big = "4K"'))

    def test_missing_with_code(self):
        """MCU with size 0 doesn't have the memory"""
        chip = self._chip(CHIP + MEMORY.replace('{ 8 = "4K"', '{ 8 = 0'))
        self.assertNotIn('SRAM1', chip.memories('8'))
        self.assertEqual(chip.memories('B')['SRAM1'].size, 0x2000)
        self._memory_error('wrong size', 'aliases = []\n[memory.Y]\nsize = 0')

    def test_no_codes(self):
        """Code isn't needed when the chip has only one size"""
        memory = self._memory('')
        self.assertEqual(
            (memory.base, memory.size, memory.access, memory.erased),
            (0x60000000, 0x10000, 'rx', 0xFF))
        with self.assertRaisesRegex(_reader.DataError, 'no memories'):
            self._chip(CHIP).memories()

    def test_secure(self):
        """Address of the memory for the secure state"""
        self.assertIsNone(self._memory('').secure_base)
        self.assertEqual(
            self._memory('secure = 0x70000000').secure_base, 0x70000000)
        # with its second bank it is over another memory
        other = (
            '\n[memory.Y]\nbase = 0x70020000\nsize = "1K"\naccess = "r"\n'
            'dma = []\n')
        self._memory('secure = 0x70000000' + other)
        for text, message in {
                'secure = 0x70018000' + other: 'overlaps X',
                'secure = 0x70000000\nbanks = { count = 2, step = "128K" }'
                + other: 'X: memory overlaps Y',
                'secure = 0x60008000': 'overlaps X',
                'secure = 0x40000000': 'overlaps RCC',
                'secure = true': "'secure'"}.items():
            with self.subTest(text):
                self._memory_error(message, text)

    def test_attributes(self):
        """Unknown attributes and wrong values"""
        for text, message in {
                'speed = 1': "'speed'", 'erased = 256': "'erased'",
                'spread = 3': "'spread'", 'program = 2': "'program'",
                'aliases = 5': "'aliases'", 'peripheral = "SPI9"': 'SPI9',
                '[memory.X.Y]\nbase = 1': 'unexpected Y'}.items():
            with self.subTest(text):
                self._memory_error(message, text)
        for old, new, message in (
                ('"4K"', '"4k"', 'wrong size'), ('"4K"', 'false', 'wrong size'),
                ('"rwx"', '"wr"', 'wrong access'), ('"rwx"', '""', 'access'),
                ('"DMA2"]', '"DMA3"]', 'unknown peripheral DMA3'),
                ('dma = []', '', "'dma' is missing")):
            with self.subTest(new):
                self._error(message, CHIP + MEMORY.replace(old, new))

    def test_sectors(self):
        """Smaller FLASH has only the first sectors"""
        chip = self._chip(CHIP + MEMORY)
        small, big = (
            chip.memories(code)['FLASH'].sectors for code in chip.flash_codes)
        self.assertEqual(
            small, tuple((0x08000000 + i * 0x4000, 0x4000) for i in range(4)))
        self.assertEqual(big, (*small, (0x08010000, 0x10000)))
        self._error("don't agree", CHIP + MEMORY.replace('"64K",', '"60K",'))
        self._error(
            "don't agree", CHIP + MEMORY.replace('count = 4', 'count = 3'))

    def test_banks(self):
        """Banks next to each other are one region, sectors are in each"""
        memory = self._memory(
            'banks = { count = 2 }\nsectors = [{ count = 9, size = "16K" }]')
        self.assertEqual(memory.regions, ((0x60000000, 0x10000),))
        self.assertEqual(len(memory.sectors), 4)
        memory = self._memory(
            'banks = { count = 2, step = "1M" }\n'
            'sectors = [{ count = 2, size = "16K" }]')
        self.assertEqual(
            memory.regions, ((0x60000000, 0x8000), (0x60100000, 0x8000)))
        self.assertEqual(
            [address for address, _ in memory.sectors],
            [0x60000000, 0x60004000, 0x60100000, 0x60104000])
        self._memory_error('overlap', 'banks = { count = 2, step = "16K" }')
        self._memory_error("can't be divided", 'banks = { count = 3 }')
        self._memory_error("'size'", 'banks = { count = 2, size = 1 }')

    def test_overlap(self):
        """Also with aliases, holes of spread memory and peripherals"""
        for old, new, message in (
                ('0x10000000', '0x08001000', 'SRAM2: memory overlaps FLASH'),
                ('[0x20002000]', '[0x20001C00]', 'overlaps SRAM1'),
                ('0x10000000', '0x40002400', 'overlaps UART2')):
            with self.subTest(new):
                self._error(message, CHIP + MEMORY.replace(old, new))
        spread = '\n[memory.USB]\nbase = 0x%X\nsize = 512\nspread = 2\n' \
            'access = "rw"\ndma = []\nperipheral = "UART1"\n'
        chip = self._chip(CHIP + MEMORY + spread % 0x50000000)
        self.assertEqual(
            chip.memories('8')['USB'].regions, ((0x50000000, 1024),))
        self._error('USB', CHIP + MEMORY + spread % 0x0FFFFE00)

    def test_is_ram(self):
        """Backup memory and the one of peripherals isn't common RAM"""
        self.assertFalse(self._memory('').is_ram)
        ram = CHIP + (
            '[memory.X]\nbase = 0\nsize = "1K"\naccess = "rw"\ndma = []\n')
        for text, expected in {
                '': True, 'backup = true': False,
                'peripheral = ["UART1", "UART2"]': False}.items():
            with self.subTest(text):
                self.assertEqual(
                    self._chip(ram + text).memories()['X'].is_ram, expected)

    def test_clock(self):
        """Bits of RCC are linked to memories, only to existing ones"""
        chip = self._chip(CHIP + MEMORY)
        names = [
            field.name
            for field in chip.peripherals['RCC'].registers[0].fields]
        self.assertEqual(names, ['SRAM2EN', 'ANYEN'])
        self.assertEqual(chip.linked('SRAM2'), {0x40000010: 0b10})
        # all of them are kept when memories are not described
        fields = self._chip(CHIP).peripherals['RCC'].registers[0].fields
        self.assertEqual(len(fields), 3)

    def test_factory(self):
        """Values of the vendor, also in more parts"""
        chip = self._chip(CHIP + (
            '[factory]\n'
            'TS1 = { address = 16, size = 2, temperature = 30, vdda = 3300 }\n'
            'UID = { address = [0, 4, 20], size = 12, ref = "RM" }\n'))
        value = chip.factory['TS1']
        self.assertEqual(
            (value.address, value.size, value.temperature, value.vdda),
            (16, 2, 30, 3300))
        self.assertEqual(
            chip.factory['UID'].parts, ((0, 4), (4, 4), (20, 4)))
        self.assertEqual(chip.factory['UID'].size, 12)
        for text, message in {
                'X = { address = 0 }': 'wrong size',
                'X = { address = [], size = 4 }': "can't be divided",
                'X = { address = [0, 4, 8], size = 4 }': "can't be divided",
                'X = { size = 4 }': "'address'",
                'X = { address = 0, size = 4, unit = 1 }': "'unit'"}.items():
            with self.subTest(text):
                self._error(message, f'{CHIP}[factory]\n{text}\n')

    def test_size(self):
        """Included sizes are replaced as a whole"""
        self._write('_base', CHIP + MEMORY)
        chip = self._chip(
            'include = ["_base"]\n'
            '[memory.FLASH]\nsize = "64K"\n[memory.SRAM1]\nsize = "6K"\n')
        self.assertEqual(chip.flash_codes, ())
        self.assertEqual(chip.memories()['SRAM1'].size, 6 * 1024)


class TestDma(_TestChip):
    """DMA requests of a chip"""

    def _routes(self, text, request='UART1_TX'):
        return [
            (route.dma, route.channel, route.value, [
                (item.register, item.field, item.address, item.lsb, item.value)
                for item in route.settings])
            for route in self._chip(
                f'{CHIP}[DMA1.requests]\n{text}\n').dma_routes(request)]

    def test_channels(self):
        """Request of one channel, also with more numbers"""
        self.assertEqual(self._routes('UART1_TX = { 2 = 5, 3 = [0, 1] }'), [
            ('DMA1', 2, 5, [('CSELR', 'C2S', 0x400010A8, 4, 5)]),
            ('DMA1', 3, 0, [('CSELR', 'C3S', 0x400010A8, 8, 0)]),
            ('DMA1', 3, 1, [('CSELR', 'C3S', 0x400010A8, 8, 1)])])

    def test_fixed(self):
        """Fixed channel and the one selected in SYSCFG"""
        self.assertEqual(
            self._routes('UART1_TX = { 1 = true }'), [('DMA1', 1, None, [])])
        self.assertEqual(
            self._routes('UART1_TX = { 1 = "A_RMP=CH2, B_RMP=OFF" }'),
            [('DMA1', 1, None, [
                ('CFGR', 'A_RMP', 0x40000404, 8, 1),
                ('CFGR', 'B_RMP', 0x40000404, 9, 0)])])

    def test_common(self):
        """Numbers of a multiplexer are for all channels of its outputs"""
        chip = self._chip(CHIP + (
            '[MUX]\nblock = "mux"\nbase = 0x40003000\n'
            'outputs = ["DMA1", "DMA2"]\n'
            '[MUX.requests]\nUART1_RX = 7\nUART1_TX = 8\n'))
        routes = chip.dma_routes('UART1_TX')
        self.assertEqual(
            [(route.dma, route.channel) for route in routes],
            [(dma, i) for dma in ('DMA1', 'DMA2') for i in (1, 2, 3)])
        setting = routes[3].settings[0]
        self.assertEqual(
            (setting.register, setting.address, setting.value),
            ('C3CR', 0x4000300C, 8))
        self.assertEqual(
            [route.request for route in chip.dma_requests('DMA2', 1)],
            ['UART1_RX', 'UART1_TX'])
        # they are constants of the field, too
        values = chip.peripherals['MUX'].registers[0].fields[0].values
        self.assertEqual(
            {value.name: value.value for value in values},
            {'UART1_RX': 7, 'UART1_TX': 8})

    def test_errors(self):
        """Wrong requests"""
        for text, message in {
                'SPI1_TX = { 1 = 1 }': 'unknown peripheral',
                'UART10_TX = { 1 = 1 }': 'unknown peripheral',
                'UART1_TX = { 4 = 1 }': "unknown channel '4'",
                'UART1_TX = { 1 = 16 }': "doesn't fit",
                'UART1_TX = { 1 = false }': 'wrong value',
                'UART1_TX = { 1 = [1, 1] }': 'twice',
                'UART1_TX = {}': 'expected',
                'UART1_TX = "A_RMP=CH1"': 'expected',
                'UART1_TX = { 1 = "A_RMP=CH3" }': "setting 'A_RMP=CH3'",
                'UART1_TX = { 1 = "C_RMP=CH1" }': 'unknown setting',
                'uart = 1': "'uart'"}.items():
            with self.subTest(text):
                self._error(message, f'{CHIP}[DMA1.requests]\n{text}\n')
        self._error(
            "no 'channels'", CHIP + '[UART1.requests]\nUART1_TX = 1\n')
        mux = CHIP + '[MUX]\nblock = "mux"\nbase = 0x40003000\n'
        self._error('another number', mux + 'outputs = ["DMA1"]\n')
        self._error('not a DMA', mux + 'outputs = ["DMA1", "UART1"]\n')

    def test_include(self):
        """Channels of an included request are replaced as a whole"""
        self._write('_base', CHIP + (
            '[DMA1.requests]\nUART1_TX = { 1 = 1, 2 = 1 }\n'
            'UART1_RX = { 3 = 1 }\n'))
        chip = self._chip(
            'include = ["_base"]\n[DMA1.requests]\nUART1_TX = { 3 = 2 }\n')
        self.assertEqual(
            [(route.request, route.channel) for route in chip.routes],
            [('UART1_TX', 3), ('UART1_RX', 3)])

    def test_block(self):
        """Names of registers in a block"""
        for old, new in (
                ('"CxCR"', '"CSELR"'), ('"CxCR"', '"SxCR"'),
                ('"CSELR.CxS"', '"CSELR.NO"'), ('channels = "CxCR"', '')):
            with self.subTest(new), self.assertRaises(_reader.DataError):
                _reader.parse_block('dma', tomllib.loads(
                    DMA.replace(old, new, 1)))


class TestValues(_TestChip):
    """Constants which only the chip knows"""

    @staticmethod
    def _values(chip, name):
        return {
            value.name: value.value
            for value in chip.peripherals[name].registers[0].fields[0].values}

    def test_values(self):
        """Constants of one peripheral, another one has the same"""
        chip = self._chip(CHIP + (
            'values = "UART1"\n'
            '[UART1.values]\n"CR.SOURCE" = { PIN = 0, LSE = 2 }\n'))
        for name in ('UART1', 'UART2'):
            self.assertEqual(self._values(chip, name), {'PIN': 0, 'LSE': 2})
        chip = self._chip(
            CHIP + '[UART1.values]\n"CR.SOURCE" = { PIN = 0 }\n')
        self.assertEqual(self._values(chip, 'UART2'), {})

    def test_errors(self):
        """Wrong constants"""
        for text, message in {
                '"CR.KIND" = { X = 0 }': 'already in the block',
                '"CR.NO" = { X = 0 }': 'unknown field CR.NO',
                '"CR.SOURCE" = { X = 4 }': "doesn't fit",
                '"CR.SOURCE" = { X = 1, Y = 1 }': 'the same value',
                '"CR.SOURCE" = { x = 1 }': "'x'"}.items():
            with self.subTest(text):
                self._error(message, f'{CHIP}[UART1.values]\n{text}\n')
        self._error("DMA1 has no 'values'", CHIP + 'values = "DMA1"\n')


class TestData(unittest.TestCase):
    """Memories and requests in the repository"""

    @classmethod
    def setUpClass(cls):
        data = _reader.Data()
        cls.chips = [data.chip(name) for name in data.chip_names()]

    def _codes(self, chip):
        """Codes of FLASH size, also when there is only one of them"""
        return chip.flash_codes or tuple(_device.flash_codes(chip.devices))

    def test_ram(self):
        """Sum of RAM agrees with docs/ram.toml, or with the manual

        CCM and TCM are counted, too. Backup SRAM and memories of peripherals
        aren't.
        """
        path = pathlib.Path(__file__).resolve().parent.parent / 'docs/ram.toml'
        ram = tomllib.loads(path.read_text())['ram']
        for chip in self.chips:
            line = _device.line(chip.name)
            sizes = _matrix._RAM_BY_MANUAL.get(line, {})
            if isinstance(sizes, dict):
                sizes = ram[line] | sizes
            elif re.fullmatch(r'STM32H7[45][57]_CM4', chip.name):
                # TCM are only in Cortex-M7 (RM0399 table 6)
                sizes -= 64 + 128
            for code in self._codes(chip):
                with self.subTest(chip.name, code=code):
                    memories = chip.memories(
                        code if chip.flash_codes else None)
                    total = sum(
                        memory.size for memory in memories.values()
                        if memory.is_ram)
                    expected = (
                        sizes if isinstance(sizes, int) else sizes[code])
                    # two of them are the older and the newer version (L1)
                    self.assertIn(total, [
                        int(size) * 1024 for size in str(expected).split(',')])

    def test_versions(self):
        """The older and the newer version of L1 differ, also by a hole"""
        chips = {chip.name: chip for chip in self.chips}
        for name, code, ram, bank in (
                ('STM32L151xB', '8', 10, None), ('STM32L151xBA', '8', 32, None),
                ('STM32L151xD', None, 48, 0x08030000),
                ('STM32L151xDx', None, 80, 0x08040000)):
            with self.subTest(name):
                memories = chips[name].memories(code)
                self.assertEqual(memories['SRAM'].size, ram * 1024)
                addresses = [
                    address for address, _ in memories['FLASH'].sectors]
                if bank is not None:
                    self.assertEqual(addresses[len(addresses) // 2], bank)

    def test_complete(self):
        """Each chip has FLASH with sectors (not N6), and requests of its DMA"""
        for chip in self.chips:
            with self.subTest(chip.name):
                # N6 has no FLASH, only a boot ROM (RM0486 2.3.2)
                has_flash = not chip.name.startswith('STM32N6')
                for code in chip.memory_tables:
                    memories = chip.memories(code)
                    self.assertEqual('FLASH' in memories, has_flash)
                    if has_flash:
                        flash = memories['FLASH']
                        self.assertEqual(
                            sum(size for _, size in flash.sectors), flash.size)
                        self.assertTrue(flash.program)
                # H7R and H7S don't have it (RM0477 67), WB0 and WL3 have it in FLASH.SIZE
                if has_flash and not chip.name.startswith((
                        'STM32H7R', 'STM32H7S', 'STM32WB0', 'STM32WL3')):
                    self.assertIn('FLASH_SIZE', chip.factory)
                # small L0 have only USART2
                self.assertTrue(
                    chip.dma_routes('USART1_TX')
                    or chip.dma_routes('USART2_TX'))
                self.assertEqual(
                    {route.dma for route in chip.routes},
                    {name for name in chip.peripherals
                     if name in (
                         'DMA1', 'DMA2', 'BDMA', 'BDMA1', 'BDMA2', 'MDMA', 'GPDMA1',
                         'GPDMA2', 'LPDMA1', 'LPDMA2', 'HPDMA1')})

    def test_known_routes(self):
        """Some of the requests, checked by hand in the manuals"""
        chips = {chip.name: chip for chip in self.chips}
        for name, request, expected in (
                ('STM32F407', 'USART1_TX', [('DMA2', 7, 4)]),
                ('STM32F407', 'SPI1_RX', [('DMA2', 0, 3), ('DMA2', 2, 3)]),
                ('STM32L476', 'USART2_TX', [('DMA1', 7, 2)]),
                ('STM32F303xC', 'USART1_TX', [('DMA1', 4, None)]),
                ('STM32L152xE', 'USART2_RX', [('DMA1', 6, None)]),
                # RM0438 table 101
                ('STM32L552', 'DFSDM1_FLT3', [
                    *(('DMA1', channel, 89) for channel in range(1, 9)),
                    *(('DMA2', channel, 89) for channel in range(1, 9))]),
                # RM0481 table 142
                ('STM32H563', 'USART1_TX', [
                    (dma, channel, 22) for dma in ('GPDMA1', 'GPDMA2')
                    for channel in range(8)]),
                # RM0533 tables 84 and 95
                ('STM32H7P5', 'USART1_TX', [
                    (dma, channel, 108) for dma in ('GPDMA1', 'HPDMA1')
                    for channel in range(16)]),
                # RM0514 tables 151 and 163
                ('STM32G564', 'USART1_TX', [
                    (dma, channel, 22) for dma in ('GPDMA1', 'GPDMA2')
                    for channel in range(8)]),
                # RM0486 tables 86 and 98
                ('STM32N657', 'USART1_TX', [
                    (dma, channel, 108) for dma in ('GPDMA1', 'HPDMA1')
                    for channel in range(16)]),
                # RM0511 table 30 and RM0505 table 29
                ('STM32WL33', 'USART1_TX', [('DMA1', channel, 13) for channel in range(1, 9)]),
                ('STM32WB09', 'USART1_TX', [('DMA1', channel, 13) for channel in range(1, 9)]),
                # RM0522 table 90
                ('STM32C5A3', 'USART1_TX', [
                    (dma, channel, 13) for dma in ('LPDMA1', 'LPDMA2')
                    for channel in range(8)]),
                # RM0477 table 90, the LL driver has the ones of SAES exchanged
                ('STM32H7S7', 'USART1_TX', [
                    ('GPDMA1', channel, 74) for channel in range(16)]),
                ('STM32H7S7', 'SAES_OUT', [
                    ('GPDMA1', channel, 4) for channel in range(16)]),
                # RM0517 table 128
                ('STM32H5E5', 'USART1_TX', [
                    (dma, channel, 22) for dma in ('GPDMA1', 'GPDMA2')
                    for channel in range(12)]),
                # RM0493 table 127 and RM0521 table 132
                ('STM32WBA55', 'USART1_TX', [
                    ('GPDMA1', channel, 12) for channel in range(8)]),
                ('STM32WBA25', 'USART1_TX', [
                    ('LPDMA1', channel, 12) for channel in range(8)]),
                # RM0487 table 124
                ('STM32U385', 'USART1_TX', [
                    ('GPDMA1', channel, 25) for channel in range(12)]),
                # RM0456 table 137
                ('STM32U575', 'USART1_TX', [
                    ('GPDMA1', channel, 25) for channel in range(16)]),
                # RM0455 17.3.1, the DMA behind DMAMUX2 has another name than in H743
                ('STM32H7A3xx', 'LPUART1_TX', [
                    ('BDMA2', channel, 10) for channel in range(8)])):
            with self.subTest(name, request=request):
                self.assertEqual([
                    (route.dma, route.channel, route.value)
                    for route in chips[name].dma_routes(request)], expected)

    def test_remap_in_afio(self):
        """Requests of F1 are moved by AFIO, other series have it in SYSCFG"""
        chip = next(
            chip for chip in self.chips if chip.name == 'STM32F100xE')
        # RM0041 tables 54 and 55
        routes = {
            (route.dma, route.channel): [
                (item.peripheral, item.field, item.value)
                for item in route.settings]
            for route in chip.dma_routes('DAC_CH1')}
        self.assertEqual(routes, {
            ('DMA1', 3): [('AFIO', 'TIM67_DAC_DMA_REMAP', 1)],
            ('DMA2', 3): [('AFIO', 'TIM67_DAC_DMA_REMAP', 0)]})

    def test_print(self):
        """Command prints memories, vendor values and requests"""
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            _cli.main(['chip', 'STM32F303xC'])
        lines = output.getvalue().splitlines()
        self.assertIn('memories, FLASH code C:', lines)
        self.assertIn('  10000000 CCM              8192 rwx', lines)
        self.assertIn('  1ffff7ac UID                12', lines)
        channel, = (line for line in lines if line.startswith('  DMA1 6:'))
        self.assertIn(' USART2_RX ', channel)
        self.assertRegex(channel, r' TIM16_UP\[TIM16_\w+=1\]')

    def test_size(self):
        """Text form of sizes"""
        self.assertEqual(_memory._bytes('2M', ''), 0x200000)
        self.assertEqual(_memory._bytes(528, ''), 528)

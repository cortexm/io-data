"""Tests of the reader of packs of ST, which gives pins as STM32_open_pin_data has them"""

import json
import pathlib
import tempfile
import types
import unittest

from tools import importer
from tools import pack as _pack
from tools import pins as _pins

NAME = 'STM32C5(3-4)2C(B-C)Tx(J-_)'
PDSC = """\
<package><devices><family Dfamily="STM32C5 Series">
  <processor Dcore="Cortex-M33" Dclock="144000000"/>
  <subFamily DsubFamily="STM32C53x">
    <device Dname="STM32C532CB"><processor TZcfg="true"/></device>
  </subFamily>
  <subFamily DsubFamily="STM32C5J1">
    <processor Dclock="200000000"/>
    <device Dname="STM32C5J1C8"/>
  </subFamily>
</family></devices></package>
"""


def _signal(pad, name, number=None, kind='alternate'):
    function = {'type': kind} if number is None else {'type': kind, 'id': f'AF{number}'}
    return {
        'name': name, 'instance': name.partition('_')[0], 'die_pad': pad,
        'function': function}


PACKAGE = {
    'schema_version': '1.0.0',
    'characteristics': {'package_name': 'LQFP48', 'die_name': '44F'},
    'signals': [
        _signal('PA2', 'GPIO', kind='user_gpio'),
        _signal('PA2', 'USART2_TX', 7), _signal('PA2', 'USART2_DE', 8),
        _signal('PA2', 'ADC1_IN2', kind='analog'),
        _signal('PA2', 'ETH1_MDIO', 10),
        _signal('PA2', 'PWR_WKUP2', kind='additional'),
        _signal('PA13(JTMS/SWDIO)', 'DEBUG_SWDIO', 0),
        _signal('PC14-OSC32_IN(OSC32_IN)', 'RCC_OSC32_IN', kind='additional'),
        # the same signal at more numbers
        _signal('PC14-OSC32_IN(OSC32_IN)', 'TIM1_BKIN', 12),
        _signal('PC14-OSC32_IN(OSC32_IN)', 'TIM1_BKIN', 1)],
    'bonds': [
        {'die_pad': 'VDD', 'position': '1'}, {'die_pad': 'VDD', 'position': '24'},
        {'die_pad': 'PA2', 'position': '12'},
        {'die_pad': 'PA13(JTMS/SWDIO)', 'position': '34'},
        {'die_pad': 'PC14-OSC32_IN(OSC32_IN)', 'position': '3'}]}


class TestPack(unittest.TestCase):
    """A small pack with one package"""

    @classmethod
    def setUpClass(cls):
        directory = tempfile.TemporaryDirectory()
        cls.addClassCleanup(directory.cleanup)
        cls.directory = pathlib.Path(directory.name) / 'stm32c5xx-dfp'
        pinout = cls.directory / 'Descriptors' / 'pinout'
        pinout.mkdir(parents=True)
        cls.path = pinout / f'{NAME}_pinout.json'
        cls.path.write_text(json.dumps(PACKAGE), encoding='utf-8')
        (cls.directory / 'ST.stm32c5xx_dfp.pdsc').write_text(PDSC, encoding='utf-8')

    def _mcu(self):
        """What tools/pins.py needs from an MCU"""
        return types.SimpleNamespace(
            name='STM32C532', series='c5', core=None, pack=self.directory.name,
            pin_trees=[_pack.tree(self.path)])

    def test_is_pack(self):
        """Directories with only headers aren't packs"""
        self.assertTrue(_pack.is_pack(self.directory))
        self.assertFalse(_pack.is_pack(self.directory / 'Descriptors'))

    def test_names(self):
        """Groups of characters in names of files, _ is nothing"""
        for text, expected in (
                ('STM32C542', ['STM32C542']),
                ('A(B-C)x(J-_)', ['ABxJ', 'ABx', 'ACxJ', 'ACx']),
                ('(3-4)2', ['32', '42'])):
            with self.subTest(text):
                self.assertEqual(_pack.names(text), expected)

    def test_devices(self):
        """Line, pins, FLASH and version, a version is only behind the package"""
        for name, expected in (
                ('STM32C5A3CGTx', [('C5A3', 'C', 'G', '')]),
                ('STM32H7P(4-5)IIKxQ', [
                    ('H7P4', 'I', 'I', 'Q'), ('H7P5', 'I', 'I', 'Q')]),
                ('STM32C5', [])):
            with self.subTest(name):
                self.assertEqual(
                    _pack._devices(pathlib.Path(f'{name}_pinout.json')), expected)

    def test_pin_files(self):
        """Only packages of the line"""
        self.assertEqual(_pack.pin_files(self.directory, 'C542'), [
            ('C', ['B', 'C'], 'J', self.path), ('C', ['B', 'C'], '', self.path)])
        self.assertEqual(_pack.pin_files(self.directory, 'C531'), [])

    def test_frequencies(self):
        """The nearest processor with a frequency is valid"""
        self.assertEqual(
            _pack.frequencies(self.directory),
            {'STM32C532CB': 144, 'STM32C5J1C8': 200})

    def test_tree(self):
        """The importer reads it as a file of STM32_open_pin_data"""
        mcu = self._mcu()
        for name, expected in (
                ('ports', {'A', 'C'}), ('frequency', 144), ('dev_id', 0x44F),
                ('versions', {'GPIO': {('GPIO', 'DIE44F')}})):
            with self.subTest(name):
                self.assertEqual(getattr(importer.Mcu, name).func(mcu), expected)
        pins = [
            item.get('Name') for item in mcu.pin_trees[0].iter(f'{_pack._XMLNS}Pin')]
        self.assertEqual(
            pins, ['VDD', 'PA2', 'PA13(JTMS/SWDIO)', 'PC14-OSC32_IN(OSC32_IN)'])

    def test_numbers(self):
        """Only alternate functions have a number"""
        self.assertEqual(
            _pack.numbers(_pack.tree(self.path), _pins._PIN_NAME), {
                ('PA2', 'USART2_TX'): 7, ('PA2', 'USART2_DE'): 8, ('PA2', 'ETH_MDIO'): 10,
                ('PA13', 'DEBUG_SWDIO'): 0, ('PC14', 'TIM1_BKIN'): (1, 12)})

    def test_functions(self):
        """Table of pins has our names, EVENTOUT isn't in packs"""
        mcu = self._mcu()
        self.assertEqual(_pins.table_name(mcu), 'c53x')
        self.assertEqual(_pins.functions(mcu, {}), {
            'PA2': {
                'USART2_TX': 7, 'ADC1_IN2': None, 'ETH_MDIO': 10, 'PWR_WKUP2': None,
                'EVENTOUT': 15},
            'PA13': {'SWDIO': 0, 'EVENTOUT': 15},
            'PC14': {'RCC_OSC32_IN': None, 'TIM1_BKIN': (1, 12), 'EVENTOUT': 15}})

    def test_origin(self):
        """Header of a table says where it is from"""
        text = _pins.table_text('DIE44F', {'PA2': {}}, None, self.directory.name)
        self.assertIn('DIE44F in Descriptors/pinout of the pack stm32c5xx-dfp', text)
        self.assertNotIn('STM32_open_pin_data', text)
        self.assertIn('STM32_open_pin_data', _pins.table_text('X', {'PA2': {}}))


class TestSources(unittest.TestCase):
    """Packs which are next to this repository"""

    def test_all(self):
        """Names of all files are known and each package has pins with numbers"""
        for name in ('stm32c5xx-dfp', 'stm32g5xx-dfp', 'stm32h7pxx-dfp'):
            directory = importer._SOURCES / name
            if not _pack.is_pack(directory):
                self.skipTest(f"no {name}")
            for path in sorted((directory / _pack._PINOUT).glob('*.json')):
                with self.subTest(path.stem):
                    self.assertTrue(_pack._devices(path))
                    root = _pack.tree(path)
                    self.assertTrue(_pack.numbers(root, _pins._PIN_NAME))
                    self.assertEqual(
                        len(list(root.iter(f'{_pack._XMLNS}Frequency'))), 1)


if __name__ == '__main__':
    unittest.main()

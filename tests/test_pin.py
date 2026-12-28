"""Tests of pins and their functions, and of the tool which makes their tables"""

import collections
import contextlib
import fnmatch
import io
import pathlib
import tempfile
import types
import unittest

from io_data import cli as _cli
from io_data import pin as _pin
from io_data import reader as _reader
from io_data.common import Setting
from tools import pins as _pins

TABLE = {
    'PA0': {'TIM1_CH1': 1, 'USART1_TX': 7, 'ADC1_IN0': True},
    'PA8': {'I2S1_CK': 5, 'SPI1_SCK': 5, 'SWDIO': 0},
    'PB1': {'TIM1_CH1': 2, 'COMP3_OUT': 8, 'CEC': 4},
    'PC0': {'EVENTOUT': 0}}


def _peripheral(name, features=(), registers=('AFRL', 'AFRH')):
    """What reading of pins needs from a peripheral"""
    return types.SimpleNamespace(
        name=name, features=features,
        block=types.SimpleNamespace(features=('i2s',)),
        registers=[types.SimpleNamespace(name=item) for item in registers])


def _peripherals(*names, **changed):
    return {
        **{name: _peripheral(name) for name in names},
        **{name: _peripheral(name, *item) for name, item in changed.items()}}


def _parse(attributes, peripherals, incomplete=False, table=None):
    tables = {'t1': _pin.parse_table(table or TABLE, 't1')}
    return _pin.parse_pins(
        {'table': 't1'} | attributes, tables.__getitem__, peripherals,
        incomplete, 'X.pins')


class TestOwner(unittest.TestCase):
    """Peripheral of a function"""

    def test_owner(self):
        """The longest name, names shared by more units, and functions of the core"""
        peripherals = _peripherals(
            'OTG_FS', 'OTG', 'CEC', 'COMP', 'RCC', 'RI', 'SPI1',
            SPI2=(('i2s',),), I2S2EXT=())
        for function, expected in (
                ('OTG_FS_DM', 'OTG_FS'), ('OTG_HS_DM', 'OTG'), ('CEC', 'CEC'),
                ('COMP7_OUT', 'COMP'), ('SPI1_SCK', 'SPI1'), ('SPI3_SCK', None),
                # this SPI doesn't have I2S
                ('I2S1_CK', None), ('I2S2_CK', 'SPI2'),
                ('I2S2EXT_SD', 'I2S2EXT'), ('I2S_CKIN', 'RCC'),
                ('TIMX_IC1', 'RI'), ('TS_G1_IO2', 'RI'), ('VREF_OUT', 'COMP'),
                ('SWDIO', ''), ('TRACED3', ''), ('EVENTOUT', ''),
                ('TRACED4', None), ('ADC1_IN1', None)):
            with self.subTest(function):
                self.assertEqual(_pin.owner(function, peripherals), expected)


class TestParse(unittest.TestCase):
    """Pins of a chip"""

    def test_pins(self):
        """Only ports and peripherals which the chip has"""
        self.assertEqual(
            _parse({}, _peripherals('GPIOA', 'GPIOB', 'TIM1', 'SPI1', 'ADC1')), {
                'PA0': {'TIM1_CH1': 1, 'ADC1_IN0': None},
                'PA8': {'SPI1_SCK': 5, 'SWDIO': 0},
                'PB1': {'TIM1_CH1': 2}})

    def test_incomplete(self):
        """Peripherals which aren't described yet keep their functions"""
        self.assertIn(
            'USART1_TX', _parse({}, _peripherals('GPIOA'), True)['PA0'])

    def test_missing(self):
        """Pins, functions and functions of one pin"""
        pins = _parse(
            {'missing': ['PA8', 'COMP3_*', 'PB1.TIM1_CH1']},
            _peripherals('GPIOA', 'GPIOB', 'TIM1', 'COMP', 'CEC'))
        self.assertEqual(pins, {'PA0': {'TIM1_CH1': 1}, 'PB1': {'CEC': 4}})
        # also when one of them is enough
        self.assertEqual(
            list(_parse({'missing': ['PA*', 'SWDIO']}, _peripherals('GPIOA'))),
            [])

    def test_errors(self):
        """Wrong tables"""
        for attributes, message in (
                ({'missing': ['PA9']}, "PA9 in 'missing' is not in the table"),
                ({'missing': 'PA0'}, 'must be a list'),
                ({'missing': [5]}, 'must be a list'),
                ({'pins': 5}, 'not a known attribute'), ({'PA0': {}}, 'unexpected')):
            with self.subTest(attributes), self.assertRaisesRegex(
                    _reader.DataError, message):
                _parse(attributes, _peripherals('GPIOA'))
        for table, message in (
                ({'PA16': {}}, 'wrong name'), ({'PA01': {}}, 'wrong name'),
                ({'PA1': {'EVENTOUT': 16}}, 'number of alternate'),
                ({'PA1': {'EVENTOUT': False}}, 'number of alternate'),
                ({'PA1': {'EVENTOUT': '1'}}, 'number of alternate'),
                ({'PA1': {'EVENTOUT': []}}, 'number of alternate'),
                ({'PA1': {'EVENTOUT': ['A=B', 1]}}, 'number of alternate'),
                ({'PA1': {'EVENTOUT': [1]}}, 'number of alternate'),
                ({'PA1': {'EVENTOUT': [1, 16]}}, 'number of alternate'),
                ({'PA1': {'EVENTOUT': [12, 1]}}, 'must be sorted'),
                ({'PA1': {'EVENTOUT': [1, 1]}}, 'must be sorted'),
                ({'PA1': {'swdio': 1}}, 'not a known attribute'),
                ({'PA1': 5}, 'table expected')):
            with self.subTest(table), self.assertRaisesRegex(
                    _reader.DataError, message):
                _parse({}, {}, table=table)

    def test_more_numbers(self):
        """One function at two numbers of the same pin"""
        peripherals = _peripherals('GPIOA', 'TIM1')
        table = {'PA6': {'TIM1_BKIN': [1, 12]}}
        pins = _parse({}, peripherals, table=table)
        self.assertEqual(pins, {'PA6': {'TIM1_BKIN': (1, 12)}})
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            _cli._print_pins(types.SimpleNamespace(pins=pins))
        self.assertIn('PA6: TIM1_BKIN=1/12\n', output.getvalue())
        with self.assertRaisesRegex(_reader.DataError, 'GPIOA has no AFRL'):
            _parse({}, _peripherals('TIM1', GPIOA=((), ('AFRH',))), table=table)

    def test_remap(self):
        """Functions of F1 are moved by fields of AFIO, not by numbers"""
        values = [
            types.SimpleNamespace(name=name, value=value)
            for value, name in enumerate(('NONE', 'PARTIAL'))]
        afio = _peripheral('AFIO')
        afio.base = 0x40010000
        afio.registers = [types.SimpleNamespace(
            name='MAPR', address_offset=4, fields=[types.SimpleNamespace(
                name='TIM1_REMAP', lsb=6, width=2, values=values)])]
        none, partial = [
            Setting('AFIO', 'MAPR', 'TIM1_REMAP', 0x40010004, 6, 2, value)
            for value in (0, 1)]
        table = {'PA6': {
            'TIM1_BKIN': 'TIM1_REMAP=PARTIAL', 'ADC1_IN6': True,
            'TIM1_ETR': ['TIM1_REMAP=NONE', 'TIM1_REMAP=PARTIAL'],
            # not checked, the chip doesn't have it
            'TIM2_CH1': 'TIM2_REMAP=NONE'}}
        peripherals = _peripherals('TIM1', 'ADC1', GPIOA=((), ('CRL',)))
        pins = _parse({}, peripherals | {'AFIO': afio}, table=table)
        self.assertEqual(pins, {'PA6': {
            'TIM1_BKIN': ((partial,),), 'ADC1_IN6': None,
            'TIM1_ETR': ((none,), (partial,))}})
        with self.assertRaisesRegex(_reader.DataError, 'PA6.TIM1_BKIN: unknown'):
            _parse({}, peripherals, table=table)
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            _cli._print_pins(types.SimpleNamespace(pins=pins))
        self.assertIn(
            'PA6: TIM1_BKIN(TIM1_REMAP=1) ADC1_IN6'
            ' TIM1_ETR(TIM1_REMAP=0 or TIM1_REMAP=1)', output.getvalue())

    def test_register(self):
        """Number needs a register, only 0 is possible without it"""
        with self.assertRaisesRegex(_reader.DataError, 'GPIOA has no AFRH'):
            _parse({}, _peripherals('SPI1', GPIOA=((), ('AFRL',))))
        self.assertEqual(
            _parse({}, _peripherals(GPIOA=((), ('AFRL',))))['PA8'], {'SWDIO': 0})


class TestTool(unittest.TestCase):
    """Tables of pins from STM32_open_pin_data, without its files"""

    def test_missing(self):
        """The shortest patterns which say what a chip doesn't have"""
        table = _pin.parse_table({
            **{f'PA{number}': {'EVENTOUT': 15} for number in range(16)},
            'PB0': {'TIM1_CH1': 1, 'COMP3_OUT': 2, 'COMP3_INP': True},
            'PB1': {'TIM1_CH1': 1, 'TIM1_CH2': 1, 'CEC': 1, 'ADC1_IN1': True},
            'PC0': {}, 'PD1': {}}, 't1')
        ours = {
            'PA5': {'EVENTOUT': 15}, 'PB0': {'TIM1_CH1': 1}, 'PB1': {}}
        peripherals = _peripherals(
            'GPIOA', 'GPIOB', 'GPIOC', 'TIM1', 'COMP', 'CEC')
        patterns = _pins.missing(table, ours, peripherals)
        self.assertEqual(patterns, [
            'PA[012346789]', 'PA1[0-5]', 'PC*', 'CEC', 'COMP3_*', 'PB1.TIM1_CH1', 'TIM1_CH2'])
        self.assertEqual(
            _pin.parse_pins(
                {'table': 't1', 'missing': patterns}, lambda _: table,
                peripherals, False, 'X'), ours)

    def test_text(self):
        """Written table is read back the same"""
        table = _pin.parse_table(TABLE, 't1')
        text = _pins.table_text('STM32X1_gpio_v1_0', table, 'DS1')
        self.assertIn('compared with DS1', text)
        self.assertIn(
            'PA8 = { SWDIO = 0, I2S1_CK = 5, SPI1_SCK = 5 }\n\nPB1', text)
        self.assertEqual(
            _pin.parse_table(_reader.tomllib.loads(text), 't1'), table)

    def test_remaps(self):
        """Remaps of F1 are settings of fields in AFIO"""
        def signal(name, *blocks):
            items = ''.join(
                f'<RemapBlock Name="{block}">' + (
                    '<SpecificParameter Name="GPIO_AF"><PossibleValue>'
                    f'__HAL_AFIO_REMAP_{macro}</PossibleValue></SpecificParameter>'
                    if macro else '') + '</RemapBlock>'
                for block, macro in blocks)
            return f'<PinSignal Name="{name}">{items}</PinSignal>'
        text = (
            f'<IP xmlns="{_pins._XMLNS.strip("{}")}"><GPIO_Pin Name="PA15">'
            + signal(
                'TIM2_CH1', ('TIM2_REMAP1', 'TIM2_PARTIAL_1'),
                ('TIM2_REMAP3', 'TIM2_ENABLE'))
            + signal('SPI3_NSS', ('SPI3_REMAP0', None))
            + signal('I2S3_WS', ('I2S3_REMAP0', None))
            + '</GPIO_Pin><GPIO_Pin Name="PB8">'
            + signal('CAN_RX', ('CAN_REMAP1', 'CAN1_2'))
            + signal('I2C1_SCL', ('I2C1_REMAP1', 'I2C1_ENABLE'))
            + '</GPIO_Pin></IP>')
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory)
            (path / 'IP').mkdir()
            (path / 'IP' / 'GPIO-X_Modes.xml').write_text(text, encoding='utf-8')
            remaps = _pins._remaps(path, 'X')
        self.assertEqual(remaps, {
            ('PA15', 'TIM2_CH1'): ['TIM2_REMAP=PARTIAL1', 'TIM2_REMAP=FULL'],
            ('PA15', 'SPI3_NSS'): ['SPI3_REMAP=NONE'],
            ('PA15', 'I2S3_WS'): ['SPI3_REMAP=NONE'],
            ('PB8', 'CAN_RX'): ['CAN1_REMAP=PARTIAL'],
            ('PB8', 'I2C1_SCL'): ['I2C1_REMAP=FULL']})

    def test_remapped(self):
        """Function without its field is only at the pin after reset"""
        for settings, expected in (
                (['TIM2_REMAP=PARTIAL1', 'TIM2_REMAP=FULL'],
                 ('TIM2_REMAP=PARTIAL1', 'TIM2_REMAP=FULL')),
                (['SPI3_REMAP=NONE'], None), (['SPI3_REMAP=FULL'], False)):
            with self.subTest(settings):
                self.assertEqual(
                    _pins._remapped(settings, {'TIM2_REMAP'}), expected)

    def test_remapped_text(self):
        """More possibilities are a list, one of them is only a text"""
        text = _pins.table_text('X', {'PA15': {
            'TIM2_CH1': ('TIM2_REMAP=PARTIAL1', 'TIM2_REMAP=FULL'),
            'SPI1_NSS': ('SPI1_REMAP=FULL',), 'JTDI': None}})
        self.assertEqual(_reader.tomllib.loads(text)['PA15'], {
            'TIM2_CH1': ['TIM2_REMAP=PARTIAL1', 'TIM2_REMAP=FULL'],
            'SPI1_NSS': 'SPI1_REMAP=FULL', 'JTDI': True})

    def test_datasheet(self):
        """Words of a page are divided to pins and columns by their coordinates"""
        def word(x, y, text):
            return x - 5., y - 2., x + 5., y + 2., text
        cells = {}
        _pins._page([
            word(100, 10, 'AF0'), word(150, 10, 'AF1'),
            # a bit lower than others
            word(200, 25, 'AF7'),
            word(50, 40, 'PA0'), word(100, 40, '-'), word(150, 40, 'TIM1_'),
            word(150, 44, 'CH1'), word(200, 40, 'UART1_TX'),
            word(50, 60, 'PA1-WKUP'), word(100, 60, 'SWDIO')], cells)
        cells = {
            key: ''.join(item[2] for item in sorted(words))
            for key, words in cells.items()}
        self.assertEqual(cells, {
            ('PA0', 0): '-', ('PA0', 1): 'TIM1_CH1', ('PA0', 7): 'UART1_TX',
            ('PA1', 0): 'SWDIO', ('PA1', 1): '', ('PA1', 7): ''})
        pins = {
            'PA0': {'TIM1_CH1': 1, 'USART1_TX': 7, 'ADC1_IN0': None},
            'PA1': {'SWDIO': 0}}
        self.assertEqual(_pins.compare_datasheet(pins, cells), [])
        pins['PA0'] = {'TIM1_CH2': 1}
        self.assertEqual(_pins.compare_datasheet(pins, cells), [
            "PA0.TIM1_CH2 = 1: 'TIM1_CH1' in the datasheet",
            "PA0 = 7: only 'UART1_TX' in the datasheet"])


class TestData(unittest.TestCase):
    """Pins of all chips"""

    @classmethod
    def setUpClass(cls):
        cls.data = _reader.Data()
        cls.chips = {
            name: cls.data.chip(name) for name in cls.data.chip_names()}

    def test_all_chips(self):
        """Each chip has pins in all its ports, unless no package has the port"""
        for name, chip in self.chips.items():
            with self.subTest(name):
                self.assertTrue(chip.pins)
                self.assertLessEqual(
                    {f'GPIO{pin[1]}' for pin in chip.pins},
                    chip.peripherals.keys())
                debug = [pin for pin, items in chip.pins.items() if 'SWDIO' in items]
                if name.startswith(('STM32WB0', 'STM32WL3')):
                    # after reset it is at PA2 (RM0511 7.4.1), other pins can have it, too
                    self.assertIn('PA2', debug)
                    self.assertLessEqual(set(debug), {'PA2', 'PA12', 'PB1'})
                else:
                    self.assertEqual(debug, ['PA13'])

    def test_tables(self):
        """Each function of a table is used, so none has an unknown name"""
        used = collections.defaultdict(set)
        for name, chip in self.chips.items():
            table = self.data.chip_table(name)['pins']['table']
            used[table].update(
                (pin, function) for pin, items in chip.pins.items()
                for function in items)
        self.assertEqual(
            sorted(used), [name for _, name in self.data.pin_table_names()])
        for name, functions in used.items():
            with self.subTest(name):
                self.assertEqual({
                    (pin, function) for pin, items in self.data.pin_table(
                        'stm32', name).items() for function in items
                } - functions, set())

    def test_one_function(self):
        """Pin can't have two signals of one USART or SPI at one number"""
        for name, chip in self.chips.items():
            for pin, items in chip.pins.items():
                signals = collections.Counter(
                    (function.split('_')[0], number)
                    for function, number in items.items()
                    if fnmatch.fnmatchcase(function, '*ART?_[RT]X')
                    or fnmatch.fnmatchcase(function, 'SPI?_*'))
                with self.subTest(name, pin=pin):
                    self.assertLessEqual(max(signals.values(), default=0), 1)

    def test_known(self):
        """Some values from datasheets"""
        for name, pin, function, number in (
                # DS8626 table 9
                ('STM32F407', 'PA9', 'USART1_TX', 7),
                ('STM32F407', 'PG14', 'ETH_RMII_TXD1', 11),
                ('STM32F407', 'PA5', 'DAC_OUT2', None),
                # DS9118 tables 14 and 16, port C has other numbers
                ('STM32F303xC', 'PA11', 'USB_DM', 14),
                ('STM32F303xC', 'PC10', 'EVENTOUT', 1),
                # DS12110 table 10
                ('STM32H743', 'PC3', 'PWR_CSLEEP', 0),
                ('STM32H743', 'PG12', 'SPDIFRX_IN2', 8),
                # DS12923 table 10, only with two cores
                ('STM32H745_CM7', 'PC4', 'PWR_C2DSLEEP', 0),
                # DS13195 table 14, CubeMX counts these inputs in two ways
                ('STM32H7A3xx', 'PG12', 'SPDIFRX_IN2', 8),
                # DS13313 table 8, CubeMX has another name of the signal
                ('STM32H723', 'PC2', 'USB1_OTG_HS_ULPI_DIR', 10),
                # DS11929 table 18 and DS13293
                ('STM32WB55', 'PA6', 'TIM1_BKIN', (1, 12)),
                ('STM32WL55_CM4', 'PB12', 'TIM1_BKIN', (1, 3)),
                ('STM32WL55_CM0P', 'PB12', 'TIM1_BKIN', (1, 3)),
                # DS10198 table 18
                ('STM32L476', 'PB12', 'SWPMI1_IO', 12),
                # DS12737 tables 22 and 23, CubeMX doesn't have them
                ('STM32L552', 'PC2', 'TSC_G3_IO1', 9), ('STM32L552', 'PA6', 'TIM1_BKIN', 1),
                ('STM32L562', 'PB5', 'UART5_CTS', 8),
                # DS15168 and DS14830, CubeMX doesn't have them
                ('STM32H543', 'PC8', 'FMC_ALE', 11), ('STM32U385', 'PA13', 'USB_NOE', 10),
                # DS13737 tables 26 and 28, CubeMX doesn't have them
                ('STM32U575', 'PA1', 'LPGPIO1_P0', 11), ('STM32U575', 'PA11', 'OTG_FS_DM', None),
                # DS10002 table 9
                ('STM32L152xE', 'PF6', 'TIM5_ETR', 2),
                # DS9773 table 16
                ('STM32F030xC', 'PF0', 'I2C1_SDA', 1),
                ('STM32F030x8', 'PF6', 'I2C2_SCL', 0)):
            with self.subTest(name, function=function):
                self.assertEqual(self.chips[name].pins[pin][function], number)
        # RM0008 table 54, one bit of AFIO instead of the number
        places = self.chips['STM32F103xB'].function_pins('USART1_TX')
        self.assertEqual(
            {pin: [[(item.field, item.value) for item in items] for items in ways]
             for pin, ways in places.items()},
            {'PA9': [[('USART1_REMAP', 0)]], 'PB6': [[('USART1_REMAP', 1)]]})
        chip = self.chips['STM32F407']
        self.assertEqual(
            chip.function_pins('USART1_TX'), {'PA9': 7, 'PB6': 7})
        self.assertEqual(chip.function_pins('USART9_TX'), {})
        # neither PI8 nor what only F415 or F303 have
        self.assertNotIn('EVENTOUT', chip.pins['PI8'])
        self.assertEqual(self.chips['STM32F302xC'].function_pins('COMP3_OUT'), {})

    def test_print(self):
        """Command line prints pins"""
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            _cli.main(['chip', 'STM32F030x6'])
        self.assertIn('  PA13: SWDIO=0 IR_OUT=1\n', output.getvalue())


if __name__ == '__main__':
    unittest.main()

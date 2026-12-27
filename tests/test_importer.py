"""Tests of the import of chips, without files of ST"""

import fnmatch
import re
import tomllib
import types
import unittest
from unittest import mock

from io_data import reader as _reader
from tools import importer, series

BLOCK = '''
features = ["extra"]

[variants]
basic = []
full = ["extra"]

[CR]
address_offset = 0
EN = { bits = { lsb = 0 } }
SOURCE = { bits = { lsb = 4, width = 2 }, feature = "extra" }

[EXT]
address_offset = 4
feature = "extra"
MODE = { bits = { lsb = 0, width = 3 } }
'''

BASIC = {(0,), (0, 0, 1)}
FULL = BASIC | {(0, 4, 2), (4,), (4, 0, 3)}


def _sources(svd, header):
    return types.SimpleNamespace(svd=svd, header=header, siblings=[svd])


class TestToml(unittest.TestCase):
    """Written values can be read back"""

    def test_values(self):
        """Values of all used types"""
        for value in (
                True, 5, 'a "b"', [1, 'x'], {'A': 1, 'B': [2, 3]},
                {'6': 'X=Y', '7': True}, {}):
            with self.subTest(value=value):
                text = f'key = {importer._toml(value)}'
                self.assertEqual(tomllib.loads(text)['key'], value)

    def test_lists_of_clocks(self):
        """Wait states of FLASH, their keys have a dot"""
        clocks = {
            'ref': '1.2', 'max': {'SYSCLK': {'SCALE1': 400}},
            'scales': {'SCALE1': {'description': '105 °C'}},
            'flash': [
                {'scale': 'SCALE1', 'ACR.LATENCY': [70, 140]},
                {'vdd': 2700, 'ACR.LATENCY': [30]}]}
        text = '\n'.join(importer._table_lines('clocks', clocks))
        self.assertEqual(tomllib.loads(text), {'clocks': clocks})
        self.assertIn('°', text)

    def test_hexadecimal(self):
        """Addresses and reset values are hexadecimal"""
        self.assertEqual(importer._toml(0x4000ABCD, True), '0x4000ABCD')
        self.assertEqual(
            importer._toml({'CR': 0x83}, True), '{ CR = 0x00000083 }')
        self.assertEqual(
            importer._toml({'size': 5, 'secure': 0x30000000}),
            '{ size = 5, secure = 0x30000000 }')
        text = importer._table_text(
            [], {'secure_offset': 0x10000000, 'P1': {'secure': False}}, {})
        self.assertIn('secure_offset = 0x10000000\n', text)
        self.assertIn('secure = false\n', text)


class TestInclude(unittest.TestCase):
    """Chip written as a difference from another one"""

    BASE = {
        'core': {'block': 'cm4', 'interrupts': 80},
        'memory': {
            'ref': 'M 1',
            'FLASH': {
                'base': 0x08000000, 'size': {'E': '512K', 'G': '1M'},
                'banks': {'count': 2}, 'sectors': [{'count': 4, 'size': '2K'}]},
            'CCM': {'base': 0x10000000, 'size': '8K'}},
        'factory': {'UID': {'address': [0x100, 0x200], 'size': 12}},
        'P1': {
            'block': 'a_v1', 'base': 0x1000, 'features': ['x'],
            'irq': {'P1': 1, 'P1_ERR': 2}, 'reset_value': {'CR': 1},
            'values': {'CR.SEL': {'A': 0, 'B': 1}}},
        'P2': {'block': 'a_v1', 'base': 0x2000, 'values': 'P1'},
        'DMA1': {
            'block': 'dma_v1', 'base': 0x3000,
            'requests': {'P1': {'1': 1, '2': 1}, 'P2': {'3': True}}}}

    def _included(self, table):
        """Tuple (difference, table which the reader makes of it)"""
        difference = importer._difference(self.BASE, table)
        text = importer._table_text(['Comment'], difference, {'P1': ['note']})
        return difference, _reader._without_removed(
            _reader._merge(self.BASE, tomllib.loads(text)))

    def test_same(self):
        """Nothing is written when nothing differs"""
        self.assertEqual(importer._difference(self.BASE, self.BASE), {})

    def test_text(self):
        """Whole table can be read back"""
        text = importer._table_text(['Comment'], self.BASE, {'P1': ['note']})
        self.assertEqual(tomllib.loads(text), self.BASE)
        self.assertIn('\n# note\n[P1]\n', text)
        self.assertIn('base = 0x00001000\n', text)
        self.assertIn('\n[memory.FLASH]\nbase = 0x08000000\n', text)
        self.assertIn('address = [0x00000100, 0x00000200], size = 12', text)

    def test_difference(self):
        """Added, changed and removed items"""
        for name, item in (
                ('P3', {'block': 'b_v1', 'base': 0x4000}),
                ('P1', {**self.BASE['P1'], 'irq': {'P1': 1}}),
                ('P1', {**self.BASE['P1'], 'block': 'a_v2'}),
                ('P1', {**self.BASE['P1'], 'values': {
                    'CR.SEL': {'A': 0, 'C': 1}}}),
                ('P2', {**self.BASE['P2'], 'values': {'CR.SEL': {'D': 0}}}),
                ('DMA1', {**self.BASE['DMA1'], 'requests': {
                    'P1': {'1': 1}, 'P3': {'3': True}}}),
                ('memory', {**self.BASE['memory'], 'FLASH': {
                    **self.BASE['memory']['FLASH'], 'size': {'C': '256K'}}}),
                ('memory', {'ref': 'M 2', 'CCM': self.BASE['memory']['CCM']}),
                ('factory', {'UID': {'address': 0x300, 'size': 12}}),
                ('core', {'block': 'cm4', 'interrupts': 82})):
            with self.subTest(name=name, item=item):
                table = {**self.BASE, name: item}
                difference, result = self._included(table)
                self.assertEqual(result, table)
                self.assertEqual(difference.keys(), {name})

    def test_removed(self):
        """Peripheral, and lists which are then empty"""
        table = {key: item for key, item in self.BASE.items() if key != 'P2'}
        self.assertEqual(self._included(table), ({'P2': False}, table))
        table = {**self.BASE, 'P1': {
            key: item for key, item in self.BASE['P1'].items()
            if key not in ('features', 'irq')}}
        difference, result = self._included(table)
        self.assertEqual(difference, {'P1': {
            'features': [], 'irq': {'P1': False, 'P1_ERR': False}}})
        self.assertEqual(
            result['P1'], {**table['P1'], 'features': [], 'irq': {}})

    def test_own_attributes(self):
        """Who the chip is and who reviewed it is always written"""
        base = importer.Result('STM32X1', None, (), [], table={
            **self.BASE, 'devices': ['X1'], 'imported': 'changed',
            'incomplete': True, 'svd': 'STM32X'}, notes={'P1': ['a']})
        chip = importer.Result('STM32X2', None, (), [], table={
            **self.BASE, 'devices': ['X2'], 'imported': True},
            notes={
                'P1': ['as X.P1, differences: 1 in SVD'], 'P2': ['as X.P2'],
                'DMA1': ['as X.DMA1', 'not in the header: CR']})
        text = chip.text(base)
        self.assertEqual(tomllib.loads(text), {
            'include': ['STM32X1'], 'devices': ['X2'], 'imported': True,
            'incomplete': False, 'svd': 'STM32X2'})
        # notes aren't included, so the ones which differ are in the comment
        self.assertIn(
            '#     P1: as X.P1, differences: 1 in SVD\n#     DMA1: as X.DMA1\n'
            '#     not in the header: CR\n', text)


class TestFeatures(unittest.TestCase):
    """Features of the reference changed by the sources"""

    def setUp(self):
        # name must differ from blocks of other tests, facts are cached
        self._block = _reader.parse_block(
            'importer_test_v1', tomllib.loads(BLOCK))

    def _select(self, features, theirs, known, same=False):
        return importer._select_features(
            self._block, features, _sources(*theirs), _sources(*known),
            same, same)

    def test_facts(self):
        """Registers and fields of a block"""
        self.assertEqual(importer._block_facts(self._block, ()), BASIC)
        self.assertEqual(importer._block_facts(self._block, ['extra']), FULL)

    def test_same_sources(self):
        """Without a difference nothing changes, even when both are wrong"""
        for features in ((), ('extra',)):
            for facts in (BASIC, FULL):
                with self.subTest(features=features, facts=facts):
                    self.assertEqual(
                        self._select(
                            features, (facts, facts), (facts, facts)),
                        features)

    def test_changed(self):
        """Both sources say that the feature is new, or that it disappeared"""
        self.assertEqual(
            self._select((), (FULL, FULL), (BASIC, BASIC)), ('extra',))
        self.assertEqual(
            self._select(('extra',), (BASIC, BASIC), (FULL, FULL)), ())

    def test_shared_svd(self):
        """New only in SVD, which can be for more MCUs"""
        self.assertEqual(
            self._select((), (FULL, BASIC), (BASIC, BASIC)), ())

    def test_shared_type(self):
        """New only in the header, which has one type for all instances"""
        self.assertEqual(
            self._select((), (BASIC, FULL), (BASIC, BASIC)), ())

    def test_missing_source(self):
        """Source without the peripheral has no vote"""
        self.assertEqual(
            self._select(('extra',), (set(), FULL), (FULL, FULL)),
            ('extra',))

    def test_forgotten(self):
        """SVD of the same series doesn't have it in any instance"""
        theirs = _sources(BASIC, FULL)
        for siblings, expected in (
                ([BASIC, BASIC], ('extra',)), ([BASIC, FULL], ())):
            with self.subTest(siblings=siblings):
                theirs.siblings = siblings
                self.assertEqual(
                    importer._select_features(
                        self._block, ('extra',), theirs, _sources(FULL, FULL),
                        True, None),
                    expected)

    def test_other_width(self):
        """Field with another width didn't disappear"""
        other = BASIC | {(0, 4, 1), (4,), (4, 0, 2)}
        self.assertEqual(
            self._select(('extra',), (other, other), (FULL, FULL)),
            ('extra',))


class TestProposal(unittest.TestCase):
    """Which proposals are used"""

    @staticmethod
    def _proposal(**attributes):
        instance = importer.Instance('SPI1', 0, 0x400, 'SPI', ['SPI1'])
        return importer.Proposal(
            instance, model='SPI1', block=object(), size=100, **attributes)

    def test_usable(self):
        """One source is enough, but a header of the same series must agree"""
        for svd, header, same, expected in (
                (0, 0, False, True),
                (10, 80, False, True),
                (11, 80, False, False),
                (None, 5, False, True),
                (None, None, False, False),
                (0, 25, True, True),
                (0, 26, True, False)):
            with self.subTest(svd=svd, header=header, same=same):
                proposal = self._proposal(
                    svd=svd, header=header, is_same_series=same)
                self.assertEqual(proposal.is_usable, expected)

    def test_by_manual(self):
        """Block given by a manual is used although the header differs"""
        self.assertTrue(self._proposal(
            svd=90, header=90, is_same_series=True,
            is_by_manual=True).is_usable)

    def test_unconfirmed(self):
        """Other block which the header doesn't confirm isn't used"""
        attributes = {
            'svd': 0, 'header': 0, 'is_same_series': True,
            'is_unconfirmed': True}
        self.assertFalse(self._proposal(**attributes).is_usable)
        self.assertTrue(
            self._proposal(is_by_manual=True, **attributes).is_usable)

    def test_without_reference(self):
        """Peripherals given by a manual have existing blocks and features"""
        data = _reader.Data()
        # one variant is for all instances of the chip
        used = {}
        for (chip, _), (block, features) in (
                importer._BLOCKS_WITHOUT_REFERENCE.items()):
            used.setdefault((chip, block), set()).update(features)
        for (chip, block), features in used.items():
            with self.subTest(chip=chip, block=block):
                data.block('stm32', block).variant(features)
        for (chip, name), (block, features) in (
                importer._BLOCKS_WITHOUT_REFERENCE.items()):
            with self.subTest(chip=chip, name=name):
                proposal = importer._without_reference(
                    types.SimpleNamespace(name=chip),
                    importer.Instance(name, 0, 0x400, name, [name]))
                self.assertTrue(proposal.is_usable)
                self.assertEqual(proposal.features, features)
                self.assertEqual(
                    importer._peripheral_table(
                        chip, proposal, None, {}, {}, {}).get('block'), block)

    def test_features_by_manual(self):
        """Features given or removed by a manual are so in the imported chips"""
        data = _reader.Data()
        for rules, expected in (
                (importer._FEATURES_BY_MANUAL, True),
                (importer._NOT_FEATURES_BY_MANUAL, False)):
            for (chip, name), features in rules.items():
                peripheral = data.chip(chip).peripherals.get(name)
                for feature in features if peripheral else ():
                    with self.subTest(chip=chip, name=name, feature=feature):
                        self.assertEqual(
                            feature in peripheral.features, expected)

    def test_values_by_manual(self):
        """Constants given by a manual are in the imported chips"""
        data = _reader.Data()
        for (chip, name), values in importer._VALUES_BY_MANUAL.items():
            with self.subTest(chip=chip, name=name):
                chip_table = data.chip_table(chip)
                table = chip_table[name]['values']
                if isinstance(table, str):
                    # the same ones as at another peripheral
                    table = chip_table[table]['values']
                for field, constants in values.items():
                    self.assertEqual(table[field], constants)

    def test_ends(self):
        """Region is up to the next peripheral, or a known size"""
        for bases, extents, expected in (
                ((0, 0x1000), {}, 0x400),
                ((0, 0x200), {}, 0x200),
                ((0, 0x10000), {}, 0x4000),
                # ETH of F42x
                ((0, 0x3000), {0: 0x1058}, 0x1058),
                ((0, 0x1000), {0: 0x1058}, 0x1000),
                ((0, 0x3000), {0: 0x20}, 0x400)):
            with self.subTest(bases=bases, extents=extents):
                self.assertEqual(
                    importer._ends(bases, extents)[0], expected)

    def test_extra(self):
        """What the header of the reference has and the one of the MCU doesn't"""
        block = _reader.parse_block('importer_test_v2', tomllib.loads(BLOCK))
        instance = importer.Instance('P1', 0, 0x400, 'P', ['P1'])
        for facts, expected in (
                (FULL, ()), (BASIC, ('CR.SOURCE', 'EXT')),
                # another width isn't a missing field
                (FULL - {(0, 4, 2)} | {(0, 4, 1)}, ()), (set(), ())):
            with self.subTest(facts=facts):
                reference = types.SimpleNamespace(
                    sources=lambda name: _sources(FULL, FULL))
                proposal = importer.Proposal(
                    instance, reference, 'P1', block, ('extra',))
                self.assertEqual(
                    importer._extra(proposal, _sources(FULL, facts)), expected)

    def test_without_block(self):
        """Peripheral which no reference has"""
        instance = importer.Instance('AES', 0, 0x400, 'AES', ['AES'])
        self.assertFalse(importer.Proposal(instance).is_usable)

    def test_sure(self):
        """At least two sources agree and none is against it"""
        for svd, header, version, expected in (
                (0, 0, None, True),
                (0, None, True, True),
                (0, None, None, False),
                (0, 0, False, False),
                (1, 0, True, False)):
            with self.subTest(svd=svd, header=header, version=version):
                proposal = self._proposal(
                    svd=svd, header=header, version=version)
                self.assertEqual(proposal.is_sure, expected)


class TestResetValues(unittest.TestCase):
    """Reset values which are taken over from the reference"""

    @staticmethod
    def _register(value):
        element = types.SimpleNamespace(name='MODER', reset_value=value)
        return types.SimpleNamespace(elements=lambda: [element])

    def _values(self, name, model, ports):
        """Reset values of a port, default of the block is 0"""
        block = types.SimpleNamespace(
            name='gpio', select=lambda features: [self._register(0)])
        chip = types.SimpleNamespace(peripherals={
            port: types.SimpleNamespace(
                name=port, block=block, registers=[self._register(value)])
            for port, value in ports.items()})
        return importer._reset_values(
            types.SimpleNamespace(name='CHIP', dev_id=None), importer.Proposal(
                importer.Instance(name, 0, 0x400, 'GPIO', [name]),
                types.SimpleNamespace(chip=chip), model, block))

    def test_same_name(self):
        """The same port is better than the most similar one"""
        self.assertEqual(
            self._values('GPIOH', 'GPIOA', {'GPIOA': 0xA8, 'GPIOH': 0xF}),
            {'MODER': 0xF})

    def test_other_block(self):
        """Own values of another block aren't changed by the reference"""
        def _block(name, value):
            return types.SimpleNamespace(
                name=name, select=lambda features: [self._register(value)])

        # value of the reference, expected values
        for value, expected in ((0x40, {}), (0x80, {'MODER': 0x80})):
            with self.subTest(value=value):
                chip = types.SimpleNamespace(peripherals={
                    'PWR': types.SimpleNamespace(
                        name='PWR', block=_block('pwr', 0x40), features=(),
                        registers=[self._register(value)])})
                proposal = importer.Proposal(
                    importer.Instance('PWR', 0, 0x400, 'PWR', ['PWR']),
                    types.SimpleNamespace(chip=chip), 'PWR',
                    _block('pwr_new', 0xC0))
                self.assertEqual(
                    importer._reset_values(
                        types.SimpleNamespace(name='CHIP', dev_id=None),
                        proposal),
                    expected)

    def test_most_common(self):
        """Port which the reference doesn't have isn't as GPIOA"""
        for value, expected in ((0xFF, {'MODER': 0xFF}), (0, {})):
            with self.subTest(value=value):
                self.assertEqual(
                    self._values('GPIOI', 'GPIOA', {
                        'GPIOA': 0xA8, 'GPIOC': value, 'GPIOD': value}),
                    expected)


class TestOwnFeatures(unittest.TestCase):
    """Features which differ between instances of one MCU"""

    def test_own_features(self):
        """I2S only in SPI of the macro, AFR of ports is only added"""
        mcu = types.SimpleNamespace(with_i2s={'SPI1'}, with_afr={'GPIOC'})
        for name, features, expected in (
                ('SPI1', ('drds',), {'drds', 'i2s'}), ('SPI2', ('i2s',), set()),
                ('GPIOC', ('brr',), {'brr', 'afr'}), ('GPIOF', ('afr',), {'afr'}),
                ('I2C1', ('smbus',), {'smbus'})):
            with self.subTest(name):
                self.assertEqual(
                    importer.Mcu.own_features(mcu, name, features), expected)
        # the header doesn't say anything
        mcu.with_i2s = None
        self.assertEqual(
            importer.Mcu.own_features(mcu, 'SPI2', ('i2s',)), {'i2s'})

    def test_macro(self):
        """The macro is on more lines, the next one isn't a part of it"""
        text = (
            '#define IS_I2S_ALL_INSTANCE(INSTANCE) (((INSTANCE) == SPI1) || \\\r\n'
            '                                       ((INSTANCE) == SPI2))\r\n'
            '#define IS_SPI_ALL_INSTANCE(INSTANCE) ((INSTANCE) == SPI3)\r\n')
        mcu = types.SimpleNamespace(
            _path=types.SimpleNamespace(read_text=lambda **_: text))
        with_i2s = importer.Mcu.with_i2s.func
        self.assertEqual(with_i2s(mcu), {'SPI1', 'SPI2'})
        text = ''
        self.assertIsNone(with_i2s(mcu))


class TestNames(unittest.TestCase):
    """Names of peripherals in other names"""

    def test_owner(self):
        """The longest name of a peripheral is the right one"""
        names = ['TIM1', 'TIM15', 'USART1', 'ADC1', 'ADC1_COMMON']
        for name, expected in (
                ('TIM1_CH1', 'TIM1'), ('TIM15_UP', 'TIM15'), ('ADC1', 'ADC1'),
                ('ADC1_COMMON_X', 'ADC1_COMMON'), ('TIM16_UP', None),
                ('SOFTWARE', None)):
            with self.subTest(name):
                self.assertEqual(importer._owner(name, names), expected)

    def test_own_names(self):
        """Requests of peripherals which the chip doesn't have are left out"""
        reference = types.SimpleNamespace(
            chip=types.SimpleNamespace(peripherals=['TIM1', 'TIM8']))
        self.assertEqual(
            importer._own_names(
                {'TIM1_UP': 1, 'TIM8_UP': 2, 'EXTI11': 3}, reference, {'TIM1'}),
            {'TIM1_UP': 1, 'EXTI11': 3})

    def test_irq_owners(self):
        """Interrupt shared by more peripherals"""
        self.assertEqual(
            importer._irq_owners('USART3_6'),
            ['USART3', 'USART4', 'USART5', 'USART6'])

    def test_irq_name(self):
        """The same interrupt has one name in all series"""
        for name, expected in (
                ('DMA1_Stream0', 'DMA1_STR0'), ('DMA2_Channel3', 'DMA2_CH3'),
                ('DMA1_Channel2_3', 'DMA1_CH2_3'), ('LPUART', 'LPUART1'),
                ('TAMPER_STAMP', 'TAMP_STAMP'), ('TAMP_STAMP', 'TAMP_STAMP'),
                ('HRTIM1_Master', 'HRTIM1_MST'), ('DMAMUX1_OV', 'DMAMUX1_OVR'),
                ('USBWakeUp', 'USB_WKUP'), ('USB_FS_WKUP', 'USB_WKUP'),
                ('USB_FS', 'USB'), ('USB_DRD_FS', 'USB')):
            with self.subTest(name):
                self.assertEqual(importer._irq_name(name), expected)

    def test_irq_names_of_chips(self):
        """No chip has another name, also the ones described by hand"""
        data = _reader.Data()
        for name in data.chip_names():
            for key, table in data.chip_table(name).items():
                if isinstance(table, dict):
                    for irq in table.get('irq', ()):
                        with self.subTest(chip=name, peripheral=key):
                            self.assertEqual(importer._irq_name(irq), irq)

    def test_irq_of_missing_peripheral(self):
        """Name from SVD isn't used when its owner isn't in the MCU"""
        reference = types.SimpleNamespace(chip=types.SimpleNamespace(
            name='CHIP', all_peripherals={'I2C4': types.SimpleNamespace(
                name='I2C4', irq={'I2C4_EV': 83})}))
        mcu = types.SimpleNamespace(
            series='f4', header=types.SimpleNamespace(interrupts={95: 'FMPI2C1_EV'}),
            svd_interrupts={95: {'I2C4_EV'}})
        proposal = types.SimpleNamespace(irq={}, instance=types.SimpleNamespace(
            name='FMPI2C1', header_names=()))
        self.assertEqual(
            importer._assign_irq(mcu, [proposal], [reference]), [])
        self.assertEqual(proposal.irq, {'FMPI2C1_EV': 95})

    def test_shared_irq(self):
        """All peripherals in the name, although the reference has only one"""
        rng = types.SimpleNamespace(name='RNG', irq={'HASH_RNG': 80})
        reference = types.SimpleNamespace(chip=types.SimpleNamespace(
            name='CHIP', all_peripherals={'RNG': rng}))
        mcu = types.SimpleNamespace(
            series='f4', header=types.SimpleNamespace(interrupts={80: 'HASH_RNG'}),
            svd_interrupts={})
        for names in (('RNG',), ('HASH', 'RNG'), ('HASH',)):
            with self.subTest(names):
                proposals = [
                    types.SimpleNamespace(irq={}, instance=types.SimpleNamespace(
                        name=name, header_names=()))
                    for name in names]
                self.assertEqual(
                    importer._assign_irq(mcu, proposals, [reference]), [])
                for proposal in proposals:
                    self.assertEqual(proposal.irq, {'HASH_RNG': 80})

    def test_irq_with_more_owners_in_header(self):
        """SVD and the reference have only TIM16, the header TIM16_FDCAN_IT0"""
        reference = types.SimpleNamespace(chip=types.SimpleNamespace(
            name='CHIP', all_peripherals={
                'TIM16': types.SimpleNamespace(name='TIM16', irq={'TIM16': 21})}))
        mcu = types.SimpleNamespace(
            series='g0',
            header=types.SimpleNamespace(interrupts={21: 'TIM16_FDCAN_IT0'}),
            svd_interrupts={21: {'TIM16'}})
        proposals = [
            types.SimpleNamespace(irq={}, instance=types.SimpleNamespace(
                name=name, header_names=()))
            for name in ('TIM16', 'FDCAN1', 'FDCAN2')]
        self.assertEqual(importer._assign_irq(mcu, proposals, [reference]), [])
        for proposal in proposals:
            self.assertEqual(proposal.irq, {'TIM16_FDCAN_IT0': 21})

    def test_irq_owners_by_manual(self):
        """Name of the interrupt says only DAC, the manual which ones"""
        reference = types.SimpleNamespace(chip=types.SimpleNamespace(
            name='CHIP', all_peripherals={
                'TIM6': types.SimpleNamespace(name='TIM6', irq={'TIM6_DAC': 54})}))
        for series, expected in (('g4', {'TIM6_DAC': 54}), ('l4', {})):
            with self.subTest(series):
                mcu = types.SimpleNamespace(
                    series=series,
                    header=types.SimpleNamespace(interrupts={54: 'TIM6_DAC'}),
                    svd_interrupts={})
                timer, dac = [
                    types.SimpleNamespace(irq={}, instance=types.SimpleNamespace(
                        name=name, header_names=()))
                    for name in ('TIM6', 'DAC3')]
                self.assertEqual(
                    importer._assign_irq(mcu, [timer, dac], [reference]), [])
                self.assertEqual(timer.irq, {'TIM6_DAC': 54})
                self.assertEqual(dac.irq, expected)

    def test_shared_irq_by_header(self):
        """SVD and the reference have only CRS, the header HASH_CRS"""
        reference = types.SimpleNamespace(chip=types.SimpleNamespace(
            name='CHIP', all_peripherals={
                'CRS': types.SimpleNamespace(name='CRS', irq={'CRS': 82})}))
        mcu = types.SimpleNamespace(
            series='l4', header=types.SimpleNamespace(interrupts={82: 'HASH_CRS'}),
            svd_interrupts={82: {'CRS'}})
        for names, expected in (
                (('CRS', 'HASH'), {'HASH_CRS': 82}), (('CRS',), {'CRS': 82})):
            with self.subTest(names):
                proposals = [
                    types.SimpleNamespace(irq={}, instance=types.SimpleNamespace(
                        name=name, header_names=()))
                    for name in names]
                importer._assign_irq(mcu, proposals, [reference])
                for proposal in proposals:
                    self.assertEqual(proposal.irq, expected)


class TestSeries(unittest.TestCase):
    """Lines of MCUs, their sources and names of our files"""

    def test_series(self):
        for line, expected in (
                ('F303', 'f3'), ('L476', 'l4'), ('L4P5', 'l4plus'),
                ('L4S9', 'l4plus'), ('WBA52', 'wba'), ('WB55', 'wb'),
                ('H743', 'h7'), ('H7S3', 'h7rs')):
            with self.subTest(line):
                self.assertEqual(importer.series_of(line), expected)

    def test_path(self):
        """Only directories which ST has in names of MCUs"""
        for name, expected in (
                ('STM32L4P5', 'l4/P5'), ('STM32F303xC', 'f3/03xC'),
                ('STM32WB55', 'wb/55'), ('STM32WBA52', 'wba/52')):
            with self.subTest(name):
                self.assertEqual(
                    importer.chip_path(name),
                    _reader.DATA_DIR / 'stm32' / f'{expected}.toml')

    def test_without_pins(self):
        """MCU which isn't in STM32_open_pin_data, and F1 with remaps"""
        for mcu in (
                types.SimpleNamespace(pin_trees=[], series='c5'),
                types.SimpleNamespace(pin_trees=[None], series='f1')):
            with self.subTest(mcu.series):
                self.assertEqual(importer.Mcu.with_afr.func(mcu), set())


class TestDevices(unittest.TestCase):
    """Which header a device belongs to"""

    def test_any_size(self):
        """x is any code of FLASH size which doesn't have its own header"""
        paths = {('H745', 'xg'): None, ('H745', 'xx'): None}
        with mock.patch.object(importer, 'header_paths', lambda _: paths):
            for suffix, code, expected in (
                    ('xg', 'G', True), ('xx', 'G', False), ('xg', 'I', False),
                    ('xx', 'I', True)):
                with self.subTest(suffix=suffix, code=code):
                    mcu = types.SimpleNamespace(
                        series='h7', line='H745', _suffix=suffix)
                    self.assertEqual(
                        importer.Mcu._is_mine(mcu, 'Z', code, ''), expected)


class TestRules(unittest.TestCase):
    """Rules of series in their own modules, tools/series"""

    def test_tables(self):
        """Modules have only known tables, a misspelled one would be ignored"""
        for module in series.modules():
            names = [name for name in vars(module) if re.match('[A-Z]', name)]
            with self.subTest(module.__name__):
                self.assertLessEqual(set(names), set(series.TABLES))

    def test_added(self):
        """All tables are added to the ones of the importer"""
        for module in series.modules():
            for key, value in getattr(module, 'BLOCKS', {}).items():
                self.assertEqual(importer._BLOCKS_WITHOUT_REFERENCE[key], value)

    def test_twice(self):
        """The same key can't be at two places"""
        key = next(iter(series.modules()[0].BLOCKS))
        with self.assertRaisesRegex(ValueError, 'BLOCKS.*is already known'):
            series.add_rules('BLOCKS', {key: None})

    def test_irqs(self):
        """Interrupts which headers don't have are in the imported chips

        The ones with False aren't there, only headers have them.
        """
        data = _reader.Data()
        for (chip, name), irqs in importer._IRQS_BY_MANUAL.items():
            with self.subTest(chip=chip, name=name):
                ours = data.chip(chip).peripherals[name].irq
                self.assertEqual(
                    {irq: ours.get(irq, False) for irq in irqs}, irqs)


class TestRequests(unittest.TestCase):
    """DMA requests by manuals, docs/import/dma_requests.toml"""

    @classmethod
    def setUpClass(cls):
        cls.data = _reader.Data()
        cls.groups = importer._groups(importer._REQUESTS)

    def test_group(self):
        """Group is found by a pattern, the chip which it is based on has none"""
        for chip, base in (
                ('STM32F401xC', 'STM32F407'), ('STM32L162xD', 'STM32L152xE'),
                ('STM32L152xE', None), ('STM32F407', None),
                ('STM32F072', None)):
            with self.subTest(chip):
                group = importer._request_group(chip)
                self.assertEqual(group and group['base'], base)

    def test_patterns(self):
        """Each pattern is for some chip, and each chip is in one group"""
        names = self.data.chip_names()
        for name in names:
            importer._request_group(name)
        for group in self.groups:
            for pattern in group['chips']:
                with self.subTest(pattern):
                    self.assertTrue(fnmatch.filter(names, pattern))

    def test_only_differences(self):
        """Requests which are the same as in the base are not repeated"""
        for group in self.groups:
            base = self.data.chip_table(group['base'])
            for dma in group.keys() - {'chips', 'base', 'ref'}:
                requests = base.get(dma, {}).get('requests', {})
                for name, item in group[dma].items():
                    with self.subTest(chips=group['chips'], name=name):
                        # number 0 is equal to False
                        self.assertNotEqual(repr(requests.get(name, False)), repr(item))

    def test_used(self):
        """Each request is in some chip of its group"""
        for group in self.groups:
            tables = [
                self.data.chip_table(name) for name in self.data.chip_names()
                if importer._request_group(name) is group]
            for dma in group.keys() - {'chips', 'base', 'ref'}:
                known = {
                    name for table in tables
                    for name in table.get(dma, {}).get('requests', {})}
                for name, item in group[dma].items():
                    with self.subTest(chips=group['chips'], name=name):
                        self.assertEqual(name in known, item is not False)

    def test_by_manual(self):
        """Changed, removed and added requests, only of existing peripherals"""
        group = {
            'base': 'STM32F407', 'DMA1': {
                'SPI2_RX': {'3': 1}, 'SPI2_TX': False, 'UART7_RX': {'3': 5},
                'UART8_RX': {'6': 5}}}
        self.assertEqual(
            importer._requests_by_manual(
                group, 'DMA1', {'SPI2', 'UART7', 'I2C2'}),
            {
                'SPI2_RX': {'3': 1}, 'I2C2_RX': {'2': 7, '3': 7},
                'I2C2_TX': {'7': 7}, 'UART7_RX': {'3': 5}})


class TestMemories(unittest.TestCase):
    """Memories by manuals, docs/import/memories.toml"""

    @classmethod
    def setUpClass(cls):
        cls.data = _reader.Data()
        cls.groups = importer._groups(importer._MEMORIES)

    def _chips(self, group):
        """Names of imported chips of the group"""
        return [
            name for name in self.data.chip_names()
            if importer._group(importer._MEMORIES, name) is group]

    def test_groups(self):
        """Each imported chip is in one group, and each pattern is for some"""
        names = [
            name for name in self.data.chip_names()
            if self.data.chip_table(name).get('imported')]
        for name in names:
            with self.subTest(name):
                self.assertIsNotNone(
                    importer._group(importer._MEMORIES, name))
        for group in self.groups:
            for pattern in group['chips']:
                with self.subTest(pattern):
                    self.assertTrue(fnmatch.filter(names, pattern))

    def test_only_differences(self):
        """Attributes which are the same as in the base are not repeated"""
        for group in self.groups:
            table = self.data.chip_table(group['base'])
            base = {**table['memory'], **table['factory']}
            changes = {
                **{name: item for name, item in group.items()
                   if name.isupper()}, **group.get('factory', {})}
            for name, item in changes.items():
                with self.subTest(chips=group['chips'], name=name):
                    if item is False:
                        self.assertIn(name, base)
                        continue
                    old = base.get(name, {})
                    for key, value in item.items():
                        # address 0 is equal to False
                        self.assertFalse(
                            key not in old and value is False
                            or key in old and old[key] == value, key)

    def test_used(self):
        """Each memory is in some chip of its group"""
        for group in self.groups:
            known = set()
            for name in self._chips(group):
                known.update(self.data.chip_table(name)['memory'])
            for name, item in group.items():
                if name.isupper():
                    with self.subTest(chips=group['chips'], name=name):
                        self.assertEqual(name in known, item is not False)

    def test_by_manual(self):
        """Changed, removed and added memories, only what the MCU has"""
        group = {
            'chips': ['X'], 'base': 'STM32F407', 'ref': 'RM 1',
            'calibration': 'DS 2', 'SRAM1': {'size': {'E': '8K', 'G': '8K'}},
            'SRAM2': False, 'CCM': {'description': False},
            'USBRAM': {
                'base': 0x40006000, 'size': 512, 'dma': [],
                'peripheral': ['USB', 'CAN']},
            'factory': {'TS_CAL1': False, 'TS_CAL2': {'temperature': 130}}}
        memory, factory = importer._memories_by_manual(
            group, ['E'], {'DMA2', 'CAN'})
        self.assertEqual(memory['ref'], 'RM 1')
        self.assertEqual(memory['FLASH']['size'], '512K')
        self.assertEqual(memory['SRAM1']['size'], '8K')
        self.assertEqual(memory['SRAM1']['dma'], ['DMA2'])
        self.assertNotIn('description', memory['CCM'])
        # packets of USB are only with USB, CAN alone has own ones
        self.assertFalse({'SRAM2', 'USBRAM'} & memory.keys())
        self.assertNotIn('TS_CAL1', factory)
        self.assertEqual(
            (factory['TS_CAL2']['temperature'], factory['TS_CAL2']['ref']),
            (130, 'DS 2'))
        self.assertEqual(factory['UID']['ref'], 'RM0090 39.1')
        memory, _ = importer._memories_by_manual(
            group, ['E', 'G'], {'USB', 'DMA1'})
        self.assertEqual(memory['FLASH']['size'], {'E': '512K', 'G': '1M'})
        self.assertEqual(memory['USBRAM']['peripheral'], 'USB')
        with self.assertRaisesRegex(ValueError, 'no size for I'):
            importer._memories_by_manual(group, ['I'], {'DMA1'})


if __name__ == '__main__':
    unittest.main()

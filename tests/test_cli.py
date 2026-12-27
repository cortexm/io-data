"""Tests of the command line"""

import os
import subprocess
import sys
import unittest


class TestClosedPipe(unittest.TestCase):
    """Reader of the output ends before all of it is written (io-data | head)"""

    def _run_closed(self, *arguments):
        """Run the command with a pipe which nobody reads"""
        reader, writer = os.pipe()
        os.close(reader)
        try:
            return subprocess.run(
                [
                    sys.executable, '-c',
                    'from io_data import cli; cli.main()', *arguments],
                stdout=writer, stderr=subprocess.PIPE, text=True, check=False)
        finally:
            os.close(writer)

    def test_no_traceback(self):
        """Both for output shorter than the buffer and for a long one"""
        for arguments in (
                ('list',), ('chip', 'STM32F030x6'), ('svd', 'STM32F030x6')):
            with self.subTest(arguments=arguments):
                result = self._run_closed(*arguments)
                self.assertEqual(result.stderr, '')
                self.assertEqual(result.returncode, 1)


if __name__ == '__main__':
    unittest.main()

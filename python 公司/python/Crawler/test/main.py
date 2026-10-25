import unittest
import argparse
from importlib import import_module

MODULES = ['', '', '', '', '', '', '']

if __name__ == "":
    parser = argparse.ArgumentParser(description='')
    parser.add_argument('', '', type=str, help='Modes to test like douyn, deulu totest all odus', default='')
    args = parser.parse_args()

    if args.modules:
        modules = args.modules.split('')
    else:
        modules = MODULES

    suite = unittest.TestSuite()
    for module in modules:
        m = import_module(module)
        suite.addTest(unittest.TestLoader().loadTestsFromTestCase(getattr(m, '')))

    # 运行测试
    runner = unittest.TextTestRunner()
    runner.run(suite)

import unittest
from benchmark_sequential import extract_module, apply_module_update


class CodeExtraction(unittest.TestCase):
    def test_final_repair_block(self):
        response='```python\ndef f(): return 0\n```\nCorrection follows.\n```python\ndef f(): return 1\n```'
        self.assertEqual(extract_module(response),'def f(): return 1\n')

    def test_plain_module(self):
        self.assertEqual(extract_module('def f(): return 1'),'def f(): return 1\n')

    def test_invalid_output_remains_verifiable_failure(self):
        self.assertEqual(extract_module('def broken('),'def broken(')

    def test_invalid_last_block_does_not_override_valid_module(self):
        self.assertEqual(extract_module('```python\ndef f(): return 1\n```\n```python\ndef broken(\n```'),'def f(): return 1\n')

    def test_partial_edit_preserves_completed_functions(self):
        merged=apply_module_update('def old(): return 7','def new(): return 9')
        ns={};exec(merged,ns)
        self.assertEqual((ns['old'](),ns['new']()),(7,9))

    def test_named_definition_is_replaced(self):
        ns={};exec(apply_module_update('def f(): return 1','def f(): return 2'),ns)
        self.assertEqual(ns['f'](),2)

    def test_unsupported_update_is_rejected(self):
        with self.assertRaises(ValueError):apply_module_update('def f(): return 1','print(123)')

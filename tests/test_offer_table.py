"""No service access beyond a public read and its returned rows."""
import unittest

from wirevm.tools.offer_table import Table, digest
from wirevm.tools.ask_required import single_value


class OfferTableTests(unittest.TestCase):
    def setUp(self):
        self.operation = ('service','search')
        self.row = dict(a='x',b='y',fare='30')
        self.other = self.row | dict(fare='35')
        spec = dict(name='search',required_slots=['a'],optional_slots=dict(b='y'),
                    is_transactional=False)
        service = dict(service_name='service',intents=[spec,spec | dict(name='buy',is_transactional=True)])
        self.table = Table(service, [(self.operation,'source',[self.row,self.row,self.other])])

    def test_only_public_read(self):
        for operation in (('service','buy'), ('other','search')):
            self.assertIsNone(self.table.read(operation,{'a':'x'}))
        for arguments in ({}, {'a':'dontcare'}, {'a':''}, {'a':'x','fare':'30'}):
            self.assertIsNone(self.table.read(self.operation,arguments))

    def test_equivalent_results_and_provenance(self):
        result = self.table.read(self.operation,dict(a='x'))
        self.assertEqual(len(result.rows),2)
        self.assertIn(digest((self.operation,self.row)),result.rows)
        ref, text = self.table.present(result,'fare {fare}')
        self.assertIn('source',self.table.sources[ref])
        self.assertIn(text,('fare 30','fare 35'))

    def test_conflicting_constraint_has_no_offer(self):
        result = self.table.read(self.operation,dict(a='x',b='z'))
        self.assertFalse(result.rows)
        self.assertEqual(self.table.present(result,'{fare}'),(None,''))

    def test_no_text_recovery_without_circuit(self):
        self.assertIsNone(single_value('Boston.',None,2019))

    def test_session_isolation_checks_the_whole_id_even_for_shared_rows(self):
        from wirevm.tools.offer_table import session_read
        spec = self.table.spec[self.operation]
        table = Table(dict(service_name='service',intents=[spec]),
                      [(self.operation,'d@1',[self.row]),
                       (self.operation,'dx@3',[self.row,self.other])])
        def run(uid):
            return session_read(table,uid,self.operation,dict(a='x')).rows
        self.assertEqual(run('d'),(digest((self.operation,self.row)),))
        self.assertEqual(len(run('dx')),2)
        self.assertEqual(run('other'),())
        for invalid in ('','d@1'):
            with self.assertRaises(ValueError):
                run(invalid)

    def test_session_reads_retain_contract_and_defaults(self):
        from wirevm.tools.offer_table import session_read
        self.assertIsNone(session_read(self.table,'source',('service','buy'),dict(a='x')))
        self.assertIsNone(session_read(self.table,'source',self.operation,{}))
        self.assertEqual(session_read(self.table,'source',self.operation,dict(a='x',b='z')).rows,())

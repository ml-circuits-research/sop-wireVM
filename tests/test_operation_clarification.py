import unittest
from types import SimpleNamespace
from wirevm.tools.operation_clarification import Offers,OneChoice,gap
from wirevm.tools.revisable_state import Alternative


class TestOneChoice(unittest.TestCase):
    def setUp(self):
        self.field = dict(name='size',description='Size',possible_values=['small','large'],is_categorical=True)
        self.catalog = Offers([dict(service_name='s',slots=[self.field])])
        self.session = OneChoice(self.catalog)
        self.prefix = [('opening',None,None)]
        c = SimpleNamespace(name=('s','op'),required=('size','key'),optional=('other',))
        self.item = SimpleNamespace(values={'key':'fixed'},projection=SimpleNamespace(contract=c,grid={}))

    def test_same_prefix_different_replies_change_only_the_missing_role(self):
        for v in self.field['possible_values']:
            s = OneChoice(self.catalog)
            token,menu = s.ask(self.prefix,self.item)
            self.assertEqual({o.value for o in menu.options},{'small','large'})
            self.assertEqual(s.reply(self.prefix,token,v),(('s','op'),{'key':'fixed','size':v}))
            self.assertIsNone(s.reply(self.prefix,token,v))
            self.assertIsNone(s.ask(self.prefix,self.item))
        self.assertEqual(self.item.values,{'key':'fixed'})

    def test_no_offer_for_complete_or_multiple_holes(self):
        self.assertIsNone(gap(None))
        for values in ({'key':'fixed','size':'small'}, {}, {'key':'fixed','undeclared':'x'}):
            self.item.values = values
            self.assertIsNone(self.session.ask(self.prefix,self.item))
        self.assertFalse(self.session.used)

    def test_stale_and_invalid_replies_cannot_close_an_operation(self):
        for prefix,choice in [(self.prefix,None),(self.prefix,'other'),([('new',None,None)],'small')]:
            s = OneChoice(self.catalog)
            token,_ = s.ask(self.prefix,self.item)
            self.assertIsNone(s.reply(self.prefix,'foreign','small'))
            self.assertIsNone(s.reply(prefix,token,choice))
            self.assertIsNone(s.reply(self.prefix,token,'small'))

    def test_no_arbitrary_result_row_or_unread_span(self):
        self.field['is_categorical'] = False
        result = SimpleNamespace(act='@result',step=1)
        self.item.projection.grid['size'] = (Alternative('opening',(result,),((0.,0,0,7),),()),)
        self.assertIsNone(self.session.ask(self.prefix,self.item))
        self.field.update(is_categorical=True,possible_values=[str(j) for j in range(9)])
        self.assertIsNone(self.session.ask(self.prefix,self.item))

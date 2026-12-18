from unittest import TestCase


class WeakTest(TestCase):
    def setUp(self):
        try:
            from wirevm.tools.labyrinth.weak_labels import BooleanTeacher
        except ModuleNotFoundError as err:
            if err.name!='wirevm.tools.effects':
                raise
            self.skipTest('requires the optional effects study')
        self.teacher=BooleanTeacher({'svc':{'has_wifi':'Wifi in the room','has_parking':'Parking in the room',
                                             'price':'Cost of room'}})
        self.obs=dict(service='svc',rows=[dict(has_wifi='True',has_parking='False',price='12')],
                      visible=[],utterance='Does the room have wifi and parking?')

    def test_anchor_is_not_a_value(self):
        got=self.teacher.propose(self.obs,'Parking is unavailable.')
        self.assertEqual(got['base'],set())
        self.assertEqual(got['echo'],{'has_parking'})
        self.assertEqual(got['question'],{'has_wifi','has_parking'})
        self.assertEqual(self.teacher.propose(self.obs,'The room is nice.')['echo'],set())

    def test_no_disputed_or_visible_positive(self):
        data=dict(self.obs,rows=self.obs['rows']+[dict(has_wifi='False',has_parking='False')],
                  visible=[('has_parking',('False',))])
        self.assertEqual(self.teacher.propose(data,'Wifi and parking.')['echo'],set())

    def test_question_and_reply_must_refer_to_the_same_field(self):
        data=dict(self.obs,utterance='Does the room have parking?')
        self.assertEqual(self.teacher.propose(data,'There is wifi.')['echo'],set())

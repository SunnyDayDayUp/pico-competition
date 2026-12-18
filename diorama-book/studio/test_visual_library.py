import unittest
import tempfile
from pathlib import Path

import server
import visual_library as lib


class VisualLibrary(unittest.TestCase):
    def test_shared_settings_and_stale_editor(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            def save(key,light,previous):
                data=dict(key=key,value=dict(light=light,tint='#765043',strength=0))
                return lib.save(root,data,server.digest(previous),server.digest)
            first=save('person-li',130,{})
            self.assertIsNone(save('place-road',80,{}))
            second=save('place-road',80,first)
            self.assertEqual(lib.read(root),second)
            self.assertEqual(len(second),2)
            reset=save('person-li',100,second)
            self.assertEqual(list(reset),['place-road'])
            with self.assertRaises(ValueError):
                save('person-li',500,reset)
            self.assertEqual(lib.read(root),reset)

    def test_catalog(self):
        scenes=lib.catalog(server.STORIES,server.IDENT)
        long=[s for s in scenes if s['story']=='sangetsuki-long']
        self.assertEqual(len(long),13)
        self.assertEqual(sum(bool(s['model']) for s in long),12)
        self.assertTrue(any(s['story']=='sangetsuki-demo' for s in scenes))

    def test_cast_reuse(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            key='cast-sangetsuki-long-golden-years-wife-wife'
            choice=dict(id='wife',member=0,action='bow',start=41.5)
            def save(value,base):
                return lib.save(root,dict(key=key,value=value),server.digest(base),server.digest)
            saved=save(choice,{})
            self.assertEqual(lib.read(root),{key:choice})
            self.assertIsNone(save(None,{}))
            for bad in [dict(member=1),dict(start=-1),dict(action='bogus'),dict(id='unknown')]:
                with self.assertRaises(ValueError):
                    save({**choice,**bad},saved)
            self.assertEqual(save(None,saved),{})

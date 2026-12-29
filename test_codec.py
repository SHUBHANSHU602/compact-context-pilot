import unittest, json
from codec import dump, pack, unpack, size
from benchmark import generate, FAMILIES, SIZES, SEEDS
class TestCodec(unittest.TestCase):
    def test_missing_null_nested(self):
        rows=[{"x":None,"weird,\n":"café", "a":[False,{"b":1}]},{},{"x":0},{"x":False}]
        for m in ["sparse","adaptive"]:
            self.assertEqual(json.dumps(unpack(json.loads(dump(pack(rows,m)))),sort_keys=True),json.dumps(rows,sort_keys=True))
    def test_all_cases(self):
        for f in FAMILIES:
            for n in SIZES:
                for seed in SEEDS:
                    r=generate(f,n,seed)
                    self.assertEqual(unpack(pack(r)),r)
                    self.assertLessEqual(size(pack(r)),size(r))
    def test_empty(self):
        self.assertEqual(unpack(pack([])),[])
    def test_bad_mask(self):
        with self.assertRaises(ValueError):
            unpack({"format":"mask-v1","keys":["a"],"rows":[["2",[1]]]})
if __name__=="__main__": unittest.main()

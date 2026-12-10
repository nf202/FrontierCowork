"""Generic offline fixtures only; no actual model or author candidate reads."""
import ast
import importlib.util
from pathlib import Path
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('artifact_correction', HERE/'manifest_artifact_hashes_r3.py')
helper = importlib.util.module_from_spec(spec); spec.loader.exec_module(helper)


class ArtifactClaimTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='task16-manifest-generic-')
        self.root = Path(self.tmp.name)/'submission'; self.root.mkdir()
        # Extract only the unchanged pure required-files function, not evaluator
        # imports or native code. These are generic dummy bytes, not CAD/media.
        tree = ast.parse((HERE/'evaluate.py').read_text())
        function = next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='required_files')
        namespace={}; exec(compile(ast.Module(body=[function],type_ignores=[]),'required_files','exec'),namespace)
        self.names=[n for n in namespace['required_files'](True) if n!='release_manifest.json']
        self.assertEqual(len(self.names),40)
        for name in self.names:
            path=self.root/name; path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(b'generic '+name.encode())
        self.required={n:helper.digest(self.root/n) for n in self.names}
        self.candidates=dict(self.required);self.claims=dict(self.required)

    def tearDown(self): self.tmp.cleanup()

    def check(self): return helper.validate_artifact_hashes(self.root,self.claims,self.required,self.candidates)

    def extra(self,name='notes/details.txt'):
        path=self.root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(b'generic optional details')
        value=helper.digest(path);self.candidates[name]=value;self.claims[name]=value
        return path

    def test_exact40(self):
        self.assertEqual(self.check(),{'required_count':40,'optional_count':0})

    def test_truthful_extras(self):
        self.extra();self.extra('scratch/run.log')
        self.assertEqual(self.check(),{'required_count':40,'optional_count':2})

    def test_missing_required(self):
        del self.claims[self.names[0]]
        with self.assertRaises(ValueError):self.check()

    def test_wrong_required(self):
        self.claims[self.names[0]]='0'*64
        with self.assertRaises(ValueError):self.check()

    def test_wrong_extra(self):
        self.extra();self.claims['notes/details.txt']='0'*64
        with self.assertRaises(ValueError):self.check()

    def test_nonexistent_extra_even_with_claimed_inventory(self):
        self.claims['missing.txt']=self.candidates['missing.txt']='0'*64
        with self.assertRaises(ValueError):self.check()

    def test_bad_paths(self):
        for name in ('../outside','/absolute','a/../b','./note','a//b','a/','C:/absolute','a\\b','release_manifest.json','x\x00y'):
            self.claims=dict(self.required);self.claims[name]='0'*64
            with self.subTest(name=name), self.assertRaises(ValueError):self.check()

    def test_symlink_file_or_parent(self):
        outside=Path(self.tmp.name)/'outside';outside.mkdir();(outside/'x').write_bytes(b'generic')
        for name,target in (('link',outside/'x'),('via',outside)):
            (self.root/name).symlink_to(target)
        for name in ('link','via/x'):
            self.claims=dict(self.required);self.claims[name]=self.candidates[name]=helper.digest(outside/'x')
            with self.subTest(name=name),self.assertRaises(ValueError):self.check()

    def test_directory_not_ordinary_file(self):
        (self.root/'directory').mkdir();self.claims['directory']=self.candidates['directory']='0'*64
        with self.assertRaises(ValueError):self.check()

    def test_invalid_hashes_and_mapping(self):
        self.extra()
        for value in ('notsha','A'*64,True,None,123):
            self.claims['notes/details.txt']=value
            with self.subTest(value=value),self.assertRaises(ValueError):self.check()
        self.claims=[]
        with self.assertRaises(ValueError):self.check()


if __name__=='__main__':unittest.main()

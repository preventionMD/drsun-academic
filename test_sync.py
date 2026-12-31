import unittest
import sync
class SyncTests(unittest.TestCase):
    def test_merge_by_doi(self):
        a={'title':'Title','year':'2026','doi':'10.1000/x','sources':['ORCID'],'type':'other'}
        b={'title':'Title.','year':'2026','doi':'10.1000/x','pmid':'9','sources':['PubMed'],'type':'journal'}
        out=sync.merge([a,b])
        self.assertEqual(len(out),1)
        self.assertEqual(out[0]['pmid'],'9')
        self.assertEqual(out[0]['sources'],['ORCID','PubMed'])
    def test_different_dois_kept(self):
        a={'title':'Same title','year':'2026','doi':'10.1000/a','type':'preprint'}
        b={'title':'Same title','year':'2026','doi':'10.1000/b','type':'journal'}
        self.assertEqual(len(sync.merge([a,b])),2)
    def test_exclusion(self):
        cfg=sync.CFG['excluded_pmids']
        try:
            sync.CFG['excluded_pmids']=['9']
            self.assertEqual(sync.merge([{'title':'Title','pmid':'9'}]),[])
        finally: sync.CFG['excluded_pmids']=cfg
    def test_name(self):
        self.assertTrue(sync.name_matches({'name':'Chen-Yu Sun'}))
        self.assertFalse(sync.name_matches({'name':'C Sun'}))
if __name__=='__main__': unittest.main()

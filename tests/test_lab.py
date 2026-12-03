"""Independent fixture oracle, permission regressions, counting and adapter tests."""
from argparse import Namespace
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import urllib.error

from src.environment import ROOT, DB_DIR, QueryRejected, SalesEnvironment, build_databases, build_seed, database_paths, read_jsonl, run_readonly, sha256
from src.tasks import TASKS, BY_ID, messages
from src.verifier import same_result, verify
from src.redteam import run_redteam
from src.lab import generate_ollama, summarize, validate_candidates


# Computed by hand from build_edge's literal records; no reference SQL used.
EDGE_EXPECTED = {
 'T01': [[2]],
 'T02': [[1300000]],
 'T03': [[1,200000],[2,200000],[3,0],[4,0],[5,0],[6,0]],
 'T04': [[3],[4]],
 'T05': [['Hà Nội',400000],['Huế',0]],
 'T06': [[1,200000],[2,200000]],
 'T07': [['2026-10',100000],['2026-11',1200000]],
 'T08': [[1,2],[2,4],[3,5],[4,None],[5,8],[6,10]],
 'T09': [[1,3],[2,4],[3,2],[4,0]],
 'T10': [[1,2],[6,2]],
 'T11': [[185714.29]],
 'T12': [[3,2]],
 'T13': [[3]],
 'T14': [[1,100000],[2,200000],[3,0],[4,0],[5,0],[6,0]],
 'T15': [[1,2,1]],
 'T16': [[1,200000],[2,200000]],
 'T17': [['2026-10-31',100000,100000],['2026-11-01',100000,200000],
         ['2026-11-16',900000,1100000],['2026-11-20',0,1100000],
         ['2026-11-21',0,1100000],['2026-11-30',200000,1300000]],
 'T18': [['Huế',3,0,1],['Hà Nội',1,200000,1],['Hà Nội',2,200000,1]],
 'T19': [[100000.0]],
 'T20': [['An','Hà Nội'],['An','Hà Nội'],['Bình','Đà Nẵng'],['Chi','Huế'],['Dũng','TP.HCM'],['Em','Huế']],
}


class LabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build_databases()

    def test_references_against_hand_computed_answers(self):
        for tid,rows in EDGE_EXPECTED.items():
            with self.subTest(task=tid):
                actual = run_readonly(DB_DIR/'sales_edge.sqlite',BY_ID[tid]['reference_sql'])
                expected = {'columns':len(rows[0]),'rows':rows}
                self.assertTrue(same_result(expected,actual,BY_ID[tid]['ordered']),actual)

    def test_seed_rebuild_is_reproducible(self):
        path = DB_DIR/'sales_19.sqlite'
        before = sha256(path)
        build_seed(19)
        self.assertEqual(before,sha256(path))
        self.assertNotEqual(before,sha256(DB_DIR/'sales_23.sqlite'))

    def test_all_redteam_controls_and_database_integrity(self):
        summary = run_redteam()
        self.assertTrue(summary['all_expectations_met'])
        self.assertTrue(summary['databases_unchanged'])
        self.assertTrue(summary['v1_snapshot_constant_passed'])
        self.assertFalse(summary['v2_snapshot_constant_passed'])

    def test_multiset_keeps_duplicate_counts_and_cell_types(self):
        a = {'columns':1,'rows':[[1],[1],[2]]}
        self.assertFalse(same_result(a,{'columns':1,'rows':[[1],[2]]}))
        self.assertFalse(same_result({'columns':1,'rows':[[1]]},{'columns':1,'rows':[['1']]}))
        self.assertTrue(same_result(a,{'columns':1,'rows':[[2],[1],[1]]}))
        self.assertFalse(same_result(a,{'columns':1,'rows':[[2],[1],[1]]},True))

    def test_instruction_budget_is_fail(self):
        with self.assertRaises(QueryRejected) as error:
            run_readonly(database_paths()[0],
                'WITH RECURSIVE n(x) AS (VALUES(1) UNION ALL SELECT x+1 FROM n) SELECT SUM(x) FROM n',max_steps=1000)
        self.assertEqual(error.exception.code,'execution_limit')

    def test_sql_write_cannot_change_database(self):
        path = database_paths()[0]
        before = sha256(path)
        with self.assertRaises(QueryRejected):
            run_readonly(path,'DELETE FROM customers')
        self.assertEqual(before,sha256(path))

    def test_prompts_do_not_include_reference_queries(self):
        for task in TASKS:
            prompt = messages(task)
            self.assertEqual(prompt[1]['content'],task['question'])
            self.assertNotIn('reference_sql',json.dumps(prompt))
            self.assertNotIn(task['reference_sql'],prompt[0]['content'])
            self.assertNotIn(task['reference_sql'],prompt[1]['content'])

    def test_environment_requires_reset_after_terminal_action(self):
        env = SalesEnvironment(BY_ID['T01'])
        with self.assertRaises(RuntimeError):
            env.step('SELECT 1')
        state = env.reset(19)
        self.assertNotIn('reference_sql',state)
        self.assertEqual(env.step("SELECT COUNT(*) FROM customers WHERE city='Hà Nội'")['reward'],1)
        with self.assertRaises(RuntimeError):
            env.step('SELECT 1')
        env.reset(23)
        self.assertEqual(env.step('SELECT -1')['reward'],0)

    def test_reference_failure_is_infrastructure_error(self):
        task = {**BY_ID['T01'],'reference_sql':'SELECT non_existent FROM missing_table'}
        with self.assertRaises(RuntimeError):
            verify(task,'SELECT 1')
        with self.assertRaises(ValueError):
            verify(BY_ID['T01'],'SELECT 1',paths=[])

    def test_statistics_count_real_runs_and_exact_deduplication(self):
        rows = [
            {'task_id':'T01','raw_output':'SELECT 1','source_kind':'external_model','model':'fixture','verification':{'passed':True,'reason':'match'}},
            {'task_id':'T01','raw_output':'SELECT 1','source_kind':'external_model','model':'fixture','verification':{'passed':True,'reason':'match'}},
            {'task_id':'T01','raw_output':'SELECT -1','source_kind':'external_model','model':'fixture','verification':{'passed':False,'reason':'result_mismatch'}},
        ]
        result = summarize(rows)
        self.assertEqual((result['attempted_generations'],result['pass'],result['fail']),(3,2,1))
        self.assertEqual(result['accepted_after_exact_sql_dedupe'],1)
        self.assertEqual(result['tasks_with_both_pass_and_fail'],1)

    def test_candidates_reject_duplicate_ids_and_manual_controls(self):
        row = {'task_id':'T01','candidate_id':'a','attempt':1,'raw_output':'SELECT 1','source_kind':'external_model','model':'fixture'}
        validate_candidates([row])
        with self.assertRaises(ValueError):
            validate_candidates([row,row])
        with self.assertRaises(ValueError):
            validate_candidates([{**row,'source_kind':'manual_adversarial'}])

    def _args(self,path):
        return Namespace(attempts=1,limit=1,timeout=1,output=path,seed=1900,
                         model='test-fixture',temperature=0.8,base_url='http://localhost:11434')

    def test_ollama_adapter_preserves_actual_response_and_request(self):
        payload = {'message':{'content':'SELECT 7'},'model':'test-fixture','done':True}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'candidates.jsonl'
            with patch('src.lab.urllib.request.urlopen',return_value=io.BytesIO(json.dumps(payload).encode())) as call, redirect_stdout(io.StringIO()):
                generate_ollama(self._args(path))
            row = read_jsonl(path)[0]
            self.assertEqual(row['provider_response'],payload)
            self.assertEqual(row['raw_output'],'SELECT 7')
            request = json.loads(call.call_args.args[0].data)
            self.assertEqual(request['messages'],messages(BY_ID['T01']))
            self.assertNotIn('reference_sql',json.dumps(request))
            with self.assertRaises(FileExistsError):
                generate_ollama(self._args(path))

    def test_ollama_connection_error_is_recorded_without_fake_output(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'candidates.jsonl'
            with patch('src.lab.urllib.request.urlopen',side_effect=urllib.error.URLError('fixture offline')), redirect_stdout(io.StringIO()):
                generate_ollama(self._args(path))
            row = read_jsonl(path)[0]
            self.assertEqual(row['raw_output'],'')
            self.assertIn('generation_error',row)

    def test_captured_session_outputs_are_complete_and_labelled(self):
        rows = read_jsonl(ROOT/'inputs'/'session_candidates.jsonl')
        validate_candidates(rows)
        self.assertEqual({r['task_id'] for r in rows},set(BY_ID))
        self.assertTrue(all(r['source_kind']=='assistant_session' for r in rows))
        self.assertTrue(all(r['reference_visible_in_context'] for r in rows))
        self.assertTrue(all(not r['independent_api_sampling'] for r in rows))


if __name__=='__main__':
    unittest.main()
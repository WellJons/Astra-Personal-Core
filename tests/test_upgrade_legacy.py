"""Upgrade from representative pre-diagnostic-case and pre-refusal-audit DB schema."""
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from contextlib import closing
from personal_core.checkpoints import Checkpoints
from personal_core.store import Store
from personal_core.diagnostic_cases import manage_case
from personal_core.research_journal import ResearchJournal
from personal_core.work_context import work_context

class LegacyUpgradeTest(unittest.TestCase):
    def test_old_checkpoint_data_survives(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"checkpoints.sqlite3"
            with closing(sqlite3.connect(path)) as db:
                db.executescript("""
                    CREATE TABLE checkpoint_projects(alias TEXT PRIMARY KEY,title TEXT NOT NULL,enabled INTEGER NOT NULL DEFAULT 0,revision INTEGER NOT NULL DEFAULT 0);
                    CREATE TABLE checkpoint_history(alias TEXT NOT NULL,revision INTEGER NOT NULL,state TEXT NOT NULL,summary TEXT NOT NULL,next_step TEXT NOT NULL,blockers TEXT NOT NULL,created_at TEXT DEFAULT CURRENT_TIMESTAMP,PRIMARY KEY(alias,revision));
                    CREATE TABLE research_queries(alias TEXT NOT NULL,query_key TEXT NOT NULL,request_id TEXT NOT NULL,query TEXT NOT NULL,state TEXT NOT NULL,results_json TEXT NOT NULL DEFAULT '[]',revision INTEGER NOT NULL,created_at TEXT DEFAULT CURRENT_TIMESTAMP,PRIMARY KEY(alias,query_key));
                    INSERT INTO checkpoint_projects VALUES('legacy','Legacy project',1,1);
                    INSERT INTO checkpoint_history(alias,revision,state,summary,next_step,blockers) VALUES('legacy',1,'active','Saved finding','Next','');
                    INSERT INTO checkpoint_projects VALUES('research-old','Old research',1,1);
                """)
                progress={"kind":"research_v1","goal":"Compare","findings":"Saved","sources":[],"pending":"Next","stop_reason":"in_progress"}
                db.execute("INSERT INTO checkpoint_history(alias,revision,state,summary,next_step,blockers) VALUES('research-old',1,'active',?,'Next','')",(json.dumps(progress),))
                from personal_core.research_journal import query_key
                db.execute("INSERT INTO research_queries(alias,query_key,request_id,query,state,results_json,revision) VALUES('research-old',?,'old-id','docs','complete',?,1)",(query_key("docs"),json.dumps([{"title":"Docs","url":"https://example.org","snippet":"Saved"}])))
                db.commit()
            cp=Checkpoints(Store(path))
            self.assertEqual(work_context(cp,"legacy")["checkpoint"]["summary"],"Saved finding")
            self.assertEqual(ResearchJournal(cp).lookup("research-old","docs")["record"]["state"],"complete")
            result=manage_case(cp,"legacy","incident","save","dns",'{"resolver":"pass"}',0,True)
            self.assertEqual(result["status"],"saved")
            self.assertEqual(Checkpoints(Store(path)).read("legacy")["checkpoint"]["revision"],1)
            self.assertEqual(ResearchJournal(cp).lookup("research-old","docs")["prior_refusals"],[])

"""Run with: python -m unittest backend.test_auth_isolation"""
import importlib
from contextlib import closing
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest

from fastapi.testclient import TestClient


class AccountIsolationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        os.environ["LIGHTWEIGHT_DB_PATH"] = os.path.join(cls.temp.name, "test.db")
        cls.app = importlib.import_module("backend.main").app

    @classmethod
    def tearDownClass(cls):
        import backend.database
        backend.database.engine.dispose()
        cls.temp.cleanup()

    def test_accounts_cannot_read_or_change_each_others_data(self):
        headers = {"X-Lightweight-Request": "1"}
        with TestClient(self.app) as first, TestClient(self.app) as second:
            self.assertEqual(first.get("/api/exercises").status_code, 401)
            self.assertEqual(first.post("/api/auth/register", json={"email": "a@example.com", "password": "long-password-a"}, headers=headers).status_code, 201)
            self.assertEqual(second.post("/api/auth/register", json={"email": "b@example.com", "password": "long-password-b"}, headers=headers).status_code, 201)
            for path in ("/api/exercises", "/api/pb-groups"):
                first_ids = {row["id"] for row in first.get(path).json()}
                second_ids = {row["id"] for row in second.get(path).json()}
                self.assertTrue(first_ids)
                self.assertTrue(second_ids)
                self.assertFalse(first_ids & second_ids)
            exercise = first.post("/api/exercises", json={"name": "Private lift", "muscle_group": "Back"}, headers=headers)
            self.assertEqual(exercise.status_code, 201, exercise.text)
            exercise_id = exercise.json()["id"]
            self.assertNotIn(exercise_id, [item["id"] for item in second.get("/api/exercises").json()])
            self.assertEqual(second.patch(f"/api/exercises/{exercise_id}", json={"name": "Stolen"}, headers=headers).status_code, 404)
            self.assertEqual(second.delete(f"/api/exercises/{exercise_id}", headers=headers).status_code, 404)
            same_name = second.post("/api/exercises", json={"name": "Private lift", "muscle_group": "Back"}, headers=headers)
            self.assertEqual(same_name.status_code, 201, same_name.text)
            routine = first.post("/api/routines", json={"name": "Private plan", "description": ""}, headers=headers)
            self.assertEqual(routine.status_code, 201, routine.text)
            routine_id = routine.json()["id"]
            self.assertEqual(second.get(f"/api/routines/{routine_id}").status_code, 404)
            self.assertEqual(second.post("/api/sessions", json={"routine_id": routine_id}, headers=headers).status_code, 404)
            own_routine = second.post("/api/routines", json={"name": "Own plan", "description": ""}, headers=headers)
            self.assertEqual(own_routine.status_code, 201, own_routine.text)
            self.assertEqual(second.post(f"/api/routines/{own_routine.json()['id']}/exercises", json={"exercise_id": exercise_id}, headers=headers).status_code, 404)
            session = first.post("/api/sessions", json={"name": "Private workout"}, headers=headers)
            self.assertEqual(session.status_code, 201, session.text)
            session_id = session.json()["id"]
            self.assertEqual(second.get(f"/api/sessions/{session_id}").status_code, 404)
            self.assertEqual(second.post(f"/api/sessions/{session_id}/exercises", json={"exercise_id": exercise_id}, headers=headers).status_code, 404)
            self.assertEqual(second.get(f"/api/progress/{exercise_id}").status_code, 404)
            self.assertEqual(first.post("/api/auth/logout", headers=headers).status_code, 204)
            self.assertEqual(first.get("/api/exercises").status_code, 401)

    def test_existing_rows_remain_unassigned_until_claimed(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "legacy.db")
            with closing(sqlite3.connect(path)) as conn:
                conn.execute("CREATE TABLE exercises (id INTEGER PRIMARY KEY, name VARCHAR(100) NOT NULL, muscle_group VARCHAR(50) NOT NULL, notes TEXT NOT NULL, current_weight FLOAT NOT NULL, current_reps INTEGER NOT NULL)")
                conn.execute("CREATE UNIQUE INDEX ix_exercises_name ON exercises(name)")
                conn.execute("INSERT INTO exercises VALUES (1, 'Bench', 'Chest', '', 0, 0)")
                conn.execute("CREATE TABLE pb_groups (id INTEGER PRIMARY KEY, name VARCHAR(50) NOT NULL UNIQUE, emoji VARCHAR(10) NOT NULL, display_order INTEGER NOT NULL)")
                conn.execute("INSERT INTO pb_groups VALUES (1, 'Chest', 'X', 0)")
                conn.commit()
            env = dict(os.environ, LIGHTWEIGHT_DB_PATH=path)
            result = subprocess.run([sys.executable, "-c", "import backend.main"], env=env, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            with closing(sqlite3.connect(path)) as conn:
                self.assertEqual(conn.execute("SELECT name, user_id FROM exercises").fetchall(), [("Bench", None)])
                conn.execute("INSERT INTO exercises (id, name, muscle_group, notes, current_weight, current_reps) VALUES (2, 'Bench', 'Chest', '', 0, 0)")
                conn.execute("INSERT INTO pb_groups (id, name, emoji, display_order) VALUES (2, 'Chest', 'X', 0)")
            register_code = (
                "from fastapi.testclient import TestClient; from backend.main import app; "
                "c=TestClient(app); "
                "r=c.post('/api/auth/register', json={'email':'owner@example.com','password':'long-password-owner'}, headers={'X-Lightweight-Request':'1'}); "
                "assert r.status_code == 201, r.text; "
                "assert all(x['name'] != 'Bench' for x in c.get('/api/exercises').json())"
            )
            result = subprocess.run([sys.executable, "-c", register_code], env=env, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            result = subprocess.run([sys.executable, "-m", "backend.claim_legacy", "owner@example.com"], env=env, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            with closing(sqlite3.connect(path)) as conn:
                owner = conn.execute("SELECT id FROM users WHERE email='owner@example.com'").fetchone()[0]
                self.assertEqual(conn.execute("SELECT user_id FROM exercises WHERE id=1").fetchone()[0], owner)


if __name__ == "__main__":
    unittest.main()

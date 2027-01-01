import json
import os
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx

from app.engine import mentioned
from app.main import CUSTOM, DEMO, app

AZURE = dict(MATCH_PROVIDER="azure", AZURE_OPENAI_ENDPOINT="https://sample.openai.azure.com",
             AZURE_OPENAI_API_KEY="test-only", AZURE_OPENAI_EMBEDDING_DEPLOYMENT="embedding-demo")


class ApiTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.enterContext(patch.dict(os.environ, MATCH_PROVIDER="local"))
        self.post = self.enterContext(patch("app.azure.httpx.post"))
        self.client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
        self.addAsyncCleanup(self.client.aclose)

    async def submit(self, body=DEMO):
        return await self.client.post("/v1/match", json=body)

    def simulate(self, status, data):
        self.post.return_value = httpx.Response(
            status, json=data, request=httpx.Request("POST", "https://sample.openai.azure.com")
        )

    async def test_health_and_catalog(self):
        self.assertEqual((await self.client.get("/health")).json()["provider"], "local")
        self.assertEqual(len((await self.client.get("/v1/jobs")).json()), 8)

    async def test_demo(self):
        result = await self.submit()
        self.assertEqual(result.json(), json.loads(Path("examples/result.json").read_text()))
        self.assertEqual(result.headers["cache-control"], "no-store")
        self.post.assert_not_called()

    async def test_skills_local_even_in_azure(self):
        with patch.dict(os.environ, **AZURE):
            response = await self.client.post("/v1/skills", json={"cv_text": "Used sklearn and k8s for projects."})
            self.assertEqual(response.json(), ["Kubernetes", "scikit-learn"])
            self.post.assert_not_called()

    async def test_boundaries(self):
        self.assertFalse(mentioned("NoSQL and MySQL", "SQL"))
        self.assertTrue(mentioned("Developed in C++.", "C++"))
        self.assertTrue(mentioned("Worked with TALN", "NLP"))

    async def test_custom(self):
        data = (await self.submit(CUSTOM)).json()
        self.assertEqual(data["jobs_compared"], 1)
        self.assertEqual(data["matches"][0]["unmentioned_skills"], ["Azure AI Search"])

    async def test_validation(self):
        for body in [{"cv_text": "secret"}, DEMO | {"top_k": 21}, DEMO | {"jobs": []},
                     CUSTOM | {"jobs": CUSTOM["jobs"] * 2}, DEMO | {"cv_text": "x"*6001},
                     DEMO | {"jobs": [CUSTOM["jobs"][0] | {"skills": ["SQL", "sql"]}]}]:
            result = await self.submit(body)
            self.assertEqual(result.status_code, 422)
            self.assertNotIn("secret", result.text)

    async def test_ties_and_recurring(self):
        job = CUSTOM["jobs"][0]
        body = CUSTOM | {"jobs": [job, job | {"id": "a"}]}
        response = (await self.submit(body)).json()
        self.assertEqual(response["matches"][0]["id"], "a")
        self.assertEqual(response["recurring_gaps"], {"Azure AI Search": 2})

    async def test_azure_batch_and_reordering(self):
        with patch.dict(os.environ, **AZURE):
            self.simulate(200, {"data": [{"index": 1, "embedding": [1, 0]},
                                         {"index": 2, "embedding": [0, 1]},
                                         {"index": 0, "embedding": [1, 0]}]})
            job = CUSTOM["jobs"][0]
            response = await self.submit(CUSTOM | {"jobs": [job, job | {"id": "a"}]})
            self.assertEqual(response.json()["provider"], "azure")
            self.assertEqual(response.json()["matches"][0]["score"], 78.33)
            self.assertEqual(response.json()["matches"][0]["id"], "role-1")
            self.post.assert_called_once()
            args, kw = self.post.call_args
            self.assertEqual(args[0], AZURE["AZURE_OPENAI_ENDPOINT"] + "/openai/v1/embeddings")
            self.assertEqual(kw["json"]["model"], "embedding-demo")
            self.assertEqual(kw["headers"]["api-key"], "test-only")
            self.assertEqual(len(kw["json"]["input"]), 3)

    async def test_azure_bad_configuration(self):
        for change in [{"AZURE_OPENAI_API_KEY": ""}, {"AZURE_OPENAI_ENDPOINT": "http://example.org"},
                       {"MATCH_PROVIDER": "unknown"}]:
            with patch.dict(os.environ, AZURE | change):
                self.assertEqual((await self.submit()).status_code, 503)
        self.post.assert_not_called()

    async def test_azure_error_redaction(self):
        with patch.dict(os.environ, **AZURE):
            for status, expected in [(401, 502), (429, 503), (200, 502)]:
                self.simulate(status, {"message": "test-only"})
                response = await self.submit(CUSTOM)
                self.assertEqual(response.status_code, expected)
                self.assertNotIn("test-only", response.text)

    async def test_azure_zero_vector(self):
        with patch.dict(os.environ, **AZURE):
            self.simulate(200, {"data": [{"index": i, "embedding": [0, 0]} for i in range(2)]})
            self.assertEqual((await self.submit(CUSTOM)).status_code, 502)

    async def test_azure_timeout(self):
        with patch.dict(os.environ, **AZURE):
            self.post.side_effect = httpx.ReadTimeout("timeout")
            self.assertEqual((await self.submit()).status_code, 504)

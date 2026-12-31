import contextlib
import io
import unittest

from langchain_core.messages import AIMessage

from agents.requirements_agent import JobRequirements, requirements_agent


class FakeLLM:
    def __init__(self, response):
        self.response = response
        self.calls = 0

    def with_structured_output(self, schema, include_raw):
        assert schema is JobRequirements and include_raw
        return self

    def invoke(self, messages):
        self.calls += 1
        return self.response


class RequirementsAgentTests(unittest.TestCase):
    def extract(self, response, job="Python required. Docker preferred."):
        model = FakeLLM(response)
        result = requirements_agent({"selected_job": job}, model)
        return result, model.calls

    def test_structured_path_removes_duplicates_and_blanks(self):
        result, calls = self.extract({"parsed": JobRequirements(
            required_skills=[" Python ", "python", " "], preferred_skills=["Docker", "docker"],
        )})
        self.assertIsNone(result["requirements_error"])
        self.assertEqual(result["job_requirements"]["required_skills"], ["Python"])
        self.assertEqual(result["job_requirements"]["preferred_skills"], ["Docker"])
        self.assertEqual(calls, 1)

    def test_json_fallback_filters_non_string_entries(self):
        result, calls = self.extract({"raw": AIMessage(content=
            ' ```json\n{"required_skills": ["Python", null, 42, {}, ["SQL"], "python"], "preferred_skills": "Docker"}\n```'
        )})
        self.assertIsNone(result["requirements_error"])
        self.assertEqual(result["job_requirements"]["required_skills"], ["Python"])
        self.assertEqual(result["job_requirements"]["preferred_skills"], ["Docker"])
        self.assertEqual(calls, 1)

    def test_no_description_does_not_call_model(self):
        result, calls = self.extract({}, {"title": "Engineer"})
        self.assertIsNotNone(result["requirements_error"])
        self.assertEqual(calls, 0)

    def test_non_string_description_rejected(self):
        result, calls = self.extract({}, {"description": {"unexpected": "Python"}})
        self.assertIsNotNone(result["requirements_error"])
        self.assertEqual(calls, 0)

    def test_invalid_json_returns_controlled_error(self):
        result, calls = self.extract({"raw": AIMessage(content="not JSON")})
        self.assertEqual(result["job_requirements"], {})
        self.assertIsNotNone(result["requirements_error"])
        self.assertEqual(calls, 1)

    def test_parsing_error_does_not_log_raw_provider_content(self):
        secret = "synthetic-secret-marker"
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            result, calls = self.extract({"raw": AIMessage(content="invalid"), "parsing_error": ValueError(secret)})
        self.assertNotIn(secret, stdout.getvalue())
        self.assertNotIn(secret, result["requirements_error"])
        self.assertEqual(calls, 1)

    def test_required_takes_precedence_over_preferred_alias(self):
        result, _ = self.extract({"parsed": JobRequirements(
            required_skills=["ML"], preferred_skills=["Machine Learning", "Docker"]
        )}, job="ML required. Docker preferred.")
        self.assertEqual(result["job_requirements"]["preferred_skills"], ["Docker"])

    def test_empty_extraction_returns_controlled_error(self):
        result, calls = self.extract({"parsed": JobRequirements()})
        self.assertIsNotNone(result["requirements_error"])
        self.assertEqual(result["job_requirements"], {})
        self.assertEqual(calls, 1)


if __name__ == "__main__":
    unittest.main()

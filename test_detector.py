import unittest
from ghost_detector import analyze_job


class TestGhostJobDetector(unittest.TestCase):
    def test_fresh_direct_ats_scores_low(self):
        res = analyze_job(
            url="https://jobs.ashbyhq.com/linear/abc-123",
            text="Salary $180,000 - $210,000. Reporting to VP of Engineering. Interview process: 3 steps.",
            age_days=5,
            live_check=False,
        )
        self.assertEqual(res["verdict"], "VERIFIED_FRESH")
        self.assertLessEqual(res["ghost_risk_score"], 25)

    def test_stale_aggregator_evergreen_scores_high(self):
        res = analyze_job(
            url="https://www.linkedin.com/jobs/view/123456",
            text="We are always looking for great talent to build a talent pool for future opportunities. Reposted 2 weeks ago.",
            age_days=75,
            live_check=False,
        )
        self.assertEqual(res["verdict"], "LIKELY_GHOST_JOB")
        self.assertGreaterEqual(res["ghost_risk_score"], 70)


if __name__ == "__main__":
    unittest.main()

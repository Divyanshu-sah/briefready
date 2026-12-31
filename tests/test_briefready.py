import unittest

from briefready import (
    analyze_request,
    evaluate_classifier,
    extract_entities,
    format_followup_message,
    grounded_quote,
    split_sentences,
    verify_claim,
)


class BriefReadyTests(unittest.TestCase):
    def test_request_returns_bounded_clarity_score(self):
        result = analyze_request(
            "Build a modern website with 5 pages. "
            "The client will provide copy and photos. "
            "Launch is due by 20 January 2027."
        )
        self.assertGreaterEqual(result.clarity_score, 0)
        self.assertLessEqual(result.clarity_score, 100)

    def test_empty_request_has_no_findings(self):
        result = analyze_request("")
        self.assertEqual(result.findings, [])
        self.assertEqual(result.clarity_score, 0)

    def test_vague_text_is_marked_unclear(self):
        result = analyze_request("Build a modern website ASAP.")
        statuses = {finding.status for finding in result.findings}
        self.assertIn("Unclear", statuses)
        self.assertGreater(result.vague_count, 0)

    def test_quote_is_grounded_in_source(self):
        source = "Build 5 pages and provide a contact form."
        quote = grounded_quote(source, "Build 5 pages and provide a contact form.")
        self.assertEqual(quote, source)

    def test_sentence_segmentation_skips_empty_text(self):
        self.assertEqual(split_sentences("  "), [])

    def test_spacy_extracts_money_and_date_entities(self):
        result = analyze_request(
            "Build five pages by 20 January 2027. The budget is $2,000."
        )
        labels = {entity["label"] for entity in result.entities}
        self.assertTrue({"DATE", "MONEY"}.intersection(labels))

    def test_evaluation_metrics_are_returned(self):
        metrics = evaluate_classifier()
        self.assertGreaterEqual(metrics["rows"], 100)
        self.assertGreaterEqual(metrics["precision"], 0)
        self.assertLessEqual(metrics["f1"], 1)
        self.assertIn("per_class", metrics)
        self.assertIn("confusion_matrix", metrics)

    def test_anti_hallucination_guardrail_blocks_fabricated_claim(self):
        src = "Need a modern bakery website ASAP. Maybe a few pages."
        vr = verify_claim(src, "Our confirmed budget is $12,000 USD fixed fee", threshold=75.0)
        self.assertFalse(vr["verified"])
        self.assertEqual(vr["status"], "Missing")

    def test_regex_entities_capture_url_email_platform_and_qty(self):
        ents = extract_entities("Build a 5 pages Next.js app. Check https://example.com or email hi@example.com.")
        labels = {e["label"] for e in ents}
        self.assertIn("URL", labels)
        self.assertIn("EMAIL", labels)
        self.assertIn("PLATFORM", labels)
        self.assertIn("QUANTITY", labels)

    def test_very_short_request_emits_warning(self):
        res = analyze_request("Build website fast.")
        self.assertTrue(res.warnings)

    def test_followup_message_lists_open_questions(self):
        res = analyze_request("Need a modern website ASAP.")
        msg = format_followup_message(res)
        self.assertIn("1.", msg)

    def test_vague_scores_lower_than_complete(self):
        vague = analyze_request("Need a modern, clean website ASAP with a few pages and sort out budget soon.")
        complete = analyze_request(
            "Build a 6-page Shopify storefront with Stripe checkout. "
            "Our marketing team will provide all copy and photos by 10 January 2027. "
            "Hard budget cap is $4,500 USD including 2 revision rounds. "
            "Final launch deadline is 20 February 2027 with staging QA approval."
        )
        self.assertLess(vague.clarity_score, complete.clarity_score)
        self.assertGreaterEqual(complete.clarity_score, 80)

    def test_non_string_input_is_safe(self):
        result = analyze_request(None)  # type: ignore[arg-type]
        self.assertEqual(result.findings, [])
        self.assertEqual(result.clarity_score, 0)

    def test_threshold_is_bounded(self):
        low = verify_claim("Build 5 pages", "Build 5 pages", threshold=-10)
        high = verify_claim("Build 5 pages", "Build 5 pages", threshold=150)
        self.assertTrue(low["verified"])
        self.assertEqual(low["threshold"], 0)
        self.assertTrue(high["verified"])
        self.assertEqual(high["threshold"], 100)


if __name__ == "__main__":
    unittest.main(verbosity=2)

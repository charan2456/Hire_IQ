"""
Test Suite: Ranker Agent
"""

import pytest

from src.agents.ranker_agent import RankerAgent, DEFAULT_WEIGHTS


class TestRankerAgent:
    """Tests for the RankerAgent composite score computation."""

    def setup_method(self):
        self.agent = RankerAgent()

    def test_compute_composite_default_weights(self):
        """Test composite score computation with default weights."""
        dimensions = {
            "technical_depth": 8.0,
            "project_complexity": 7.0,
            "stack_alignment": 9.0,
            "production_experience": 6.0,
            "learning_velocity": 7.0,
            "documentation_quality": 5.0,
            "domain_relevance": 8.0,
            "communication_clarity": 6.0,
        }

        score = self.agent._compute_composite(dimensions, DEFAULT_WEIGHTS)

        assert 0 <= score <= 10
        assert isinstance(score, float)
        # Weighted average should be between min and max
        assert score >= 5.0
        assert score <= 9.0

    def test_compute_composite_custom_weights(self):
        """Test that custom weights shift the composite score."""
        dimensions = {
            "technical_depth": 9.0,
            "project_complexity": 3.0,
            "stack_alignment": 5.0,
            "production_experience": 5.0,
            "learning_velocity": 5.0,
            "documentation_quality": 5.0,
            "domain_relevance": 5.0,
            "communication_clarity": 5.0,
        }

        # Heavy weight on technical_depth
        heavy_tech = {"technical_depth": 10.0, **{k: 0.1 for k in dimensions if k != "technical_depth"}}
        score_heavy = self.agent._compute_composite(dimensions, heavy_tech)

        # Even weights
        even_weights = {k: 1.0 for k in dimensions}
        score_even = self.agent._compute_composite(dimensions, even_weights)

        # Heavy tech weight should pull score toward 9.0
        assert score_heavy > score_even

    def test_compute_composite_empty(self):
        """Test with empty dimensions."""
        score = self.agent._compute_composite({}, DEFAULT_WEIGHTS)
        assert score == 0.0

    def test_compute_composite_zero_weights(self):
        """Test with zero weights."""
        dimensions = {"technical_depth": 8.0}
        score = self.agent._compute_composite(dimensions, {"technical_depth": 0})
        assert score == 0.0

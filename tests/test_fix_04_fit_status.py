from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

import forecast


def test_fit_failure_visible():
    params = np.array([1.0])
    mu = np.array([3.0, 3.0])
    good = SimpleNamespace(params=params, fittedvalues=mu, converged=True)
    bad = SimpleNamespace(params=params, fittedvalues=mu, converged=False)
    for outcome in [ValueError(), bad]:
        with patch.object(forecast.sm, "GLM") as glm:
            glm.return_value.fit.side_effect = [good, outcome]
            result = forecast.fit_count_models(np.ones((2, 1)), np.array([0.0, 6.0]))
        assert len(result) == 4 and result[3] == "poisson_fallback"

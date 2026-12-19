import unittest
from unittest.mock import patch
import numpy as np
from scipy.special import logit,expit
import phase_model as model

class ReliabilityTests(unittest.TestCase):
    def test_decisions_and_rank(self):
        cut=logit(model.bundle()[-1])
        z=np.linspace(-30,30,10001)
        mapped=model.calibrated_logit(z)
        self.assertTrue(np.all(np.diff(mapped)>0))
        np.testing.assert_array_equal(z>=cut,mapped>=model.calibrated_logit(cut))
        self.assertTrue(np.isfinite(expit(model.calibrated_logit(np.array([-1000,1000])))).all())

    def test_exact_shap_across_knots(self):
        with patch.object(model,'reliability',return_value=([-1,0,1],[.2,.7,.8,1.,1.3])):
            x=np.array([3.,3.,-2.,1.,0.,0.,0.,0.,0.,0.])
            terms=model.contributions(-2.,x)
            self.assertAlmostEqual(terms[0],terms[1])
            self.assertAlmostEqual(terms[-1],0.)
            self.assertAlmostEqual(sum(terms)+model.calibrated_logit(-2.),model.calibrated_logit(x.sum()-2.))

    def test_runtime_matches_fitting_transform(self):
        from tools.fit_calibration import design
        knots,params=model.reliability()
        z=np.linspace(-10,10,201)
        np.testing.assert_allclose(model.calibrated_logit(z),design(z,knots)@params,atol=1e-12)
